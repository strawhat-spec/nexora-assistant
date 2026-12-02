"""Local microphone capture and Silero-VAD speech segmentation."""
from __future__ import annotations

import os
import queue
import threading
import time
from collections import deque
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal

from nexora.core.config import settings
from nexora.voice.vad_segmenter import VADSpeechSegmenter
from nexora.voice.audio_utils import resample_mono
from nexora.voice.language_policy import (
    SUPPORTED_VOICE_LANGUAGES,
    asr_prompt_for_language,
    select_supported_language,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WHISPER_DIR = PROJECT_ROOT / "models" / "whisper"


class VoiceController(QObject):
    transcript_ready = pyqtSignal(str, str)  # transcript, detected language
    status_changed = pyqtSignal(str)
    error = pyqtSignal(str)

    WHISPER_SAMPLE_RATE = 16000
    BLOCK_SECONDS = 0.20
    VAD_WINDOW_BLOCKS = 4             # 0.8 seconds of context
    VAD_THRESHOLD = 0.35              # lower than Silero's conservative default
    VAD_NEG_THRESHOLD = 0.20
    END_SILENCE_BLOCKS = 3            # 0.6 seconds after VAD goes quiet
    MAX_SEGMENT_BLOCKS = 75           # 15 seconds

    def __init__(self, model_size: str | None = None, parent=None):
        super().__init__(parent)
        self.model_size = model_size or settings.voice_model
        try:
            self.mic_gain = float(settings.mic_gain)
        except (TypeError, ValueError):
            self.mic_gain = 4.0
        self.mic_gain = min(8.0, max(1.0, self.mic_gain))

        self._stop_event = threading.Event()
        self._user_paused = threading.Event()
        self._processing = threading.Event()
        self._discard_pending = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            if not self._stop_event.is_set():
                return
            self._thread.join(timeout=1.5)
            if self._thread.is_alive():
                self.error.emit(
                    "Voice system is still shutting down. Wait a moment, then activate Voice Mode again."
                )
                return

        self._stop_event.clear()
        self._user_paused.clear()
        self._processing.clear()
        self._discard_pending.clear()
        self._thread = threading.Thread(
            target=self._run, name="NexoraVoiceInput", daemon=True
        )
        self._thread.start()

    def pause(self) -> None:
        # A pause is a privacy boundary: close capture and discard any utterance
        # that has not yet been handed to the assistant.
        self._user_paused.set()
        self._discard_pending.set()
        self.status_changed.emit("Paused · microphone closed")

    def resume(self) -> None:
        self._user_paused.clear()
        self.status_changed.emit("Resuming microphone…")

    def set_processing(self, processing: bool) -> None:
        if processing:
            self._processing.set()
            self.status_changed.emit("Nexora is responding · microphone closed")
        else:
            self._processing.clear()
            if not self._user_paused.is_set() and not self._stop_event.is_set():
                self.status_changed.emit("Listening · local Silero VAD")

    def stop(self) -> None:
        self._stop_event.set()
        self._discard_pending.set()
        self._user_paused.clear()
        self._processing.clear()
        self.status_changed.emit("Voice Mode stopped · microphone closed")

    def _run(self) -> None:
        try:
            import numpy as np
            import sounddevice as sd
            from faster_whisper import WhisperModel
            from faster_whisper.vad import VadOptions, get_speech_timestamps
        except Exception as exc:
            self.error.emit(
                "Voice packages or Silero VAD are unavailable. "
                "Run the Nexora voice setup again. "
                f"Details: {exc}"
            )
            return

        vad_options = VadOptions(
            threshold=self.VAD_THRESHOLD,
            neg_threshold=self.VAD_NEG_THRESHOLD,
            min_speech_duration_ms=100,
            max_speech_duration_s=15.0,
            min_silence_duration_ms=180,
            speech_pad_ms=100,
        )
        whisper_vad_options = VadOptions(
            threshold=self.VAD_THRESHOLD,
            neg_threshold=self.VAD_NEG_THRESHOLD,
            min_speech_duration_ms=100,
            max_speech_duration_s=15.0,
            min_silence_duration_ms=250,
            speech_pad_ms=120,
        )

        try:
            WHISPER_DIR.mkdir(parents=True, exist_ok=True)
            self.status_changed.emit(
                f"Preparing local multilingual speech model ({self.model_size})…"
            )
            model = WhisperModel(
                self.model_size,
                device="cpu",
                compute_type="int8",
                download_root=str(WHISPER_DIR),
            )
            # Load Silero VAD once before opening the microphone. The ONNX
            # session is cached by faster-whisper and runs on CPU.
            self.status_changed.emit("Preparing local Silero voice detection…")
            get_speech_timestamps(
                np.zeros(16000, dtype=np.float32),
                vad_options=vad_options,
                sampling_rate=self.WHISPER_SAMPLE_RATE,
            )
        except Exception as exc:
            self.error.emit(f"Could not load Whisper/Silero VAD locally: {exc}")
            return

        while not self._stop_event.is_set():
            if self._user_paused.is_set():
                self.status_changed.emit("Paused · microphone closed")
                time.sleep(0.12)
                continue
            if self._processing.is_set():
                time.sleep(0.12)
                continue

            # A new listening cycle may accept a fresh utterance. Any pending
            # audio from a previous pause is deliberately discarded.
            self._discard_pending.clear()
            audio_queue: queue.Queue = queue.Queue(maxsize=20)

            try:
                input_device = sd.query_devices(kind="input")
                capture_rate = int(input_device.get("default_samplerate", 16000))
                block_size = max(1, int(capture_rate * self.BLOCK_SECONDS))
            except Exception as exc:
                self.error.emit(f"No usable microphone input device was found: {exc}")
                break

            def audio_callback(indata, frames, time_info, status):
                if (
                    self._stop_event.is_set()
                    or self._user_paused.is_set()
                    or self._processing.is_set()
                ):
                    return
                try:
                    audio_queue.put_nowait(indata[:, 0].copy())
                except queue.Full:
                    # Drop the oldest block rather than accumulating latency.
                    try:
                        audio_queue.get_nowait()
                    except queue.Empty:
                        pass
                    try:
                        audio_queue.put_nowait(indata[:, 0].copy())
                    except queue.Full:
                        pass

            segmenter = VADSpeechSegmenter(
                pre_roll_blocks=3,
                start_votes_required=2,
                vote_window=3,
                end_silence_blocks=self.END_SILENCE_BLOCKS,
                max_segment_blocks=self.MAX_SEGMENT_BLOCKS,
                min_speech_votes=2,
            )
            vad_window = deque(maxlen=self.VAD_WINDOW_BLOCKS)
            segment_audio = None
            block_counter = 0

            try:
                # InputStream is scoped to active listening only. Leaving this
                # context closes the microphone before transcription/response.
                with sd.InputStream(
                    samplerate=capture_rate,
                    channels=1,
                    dtype="float32",
                    blocksize=block_size,
                    callback=audio_callback,
                ):
                    self.status_changed.emit(
                        "Listening · English, Urdu, Hindi + natural mixed speech"
                    )
                    while (
                        not self._stop_event.is_set()
                        and not self._user_paused.is_set()
                        and not self._processing.is_set()
                    ):
                        try:
                            native_block = audio_queue.get(timeout=0.25)
                        except queue.Empty:
                            continue

                        block_16k = resample_mono(
                            native_block, capture_rate, self.WHISPER_SAMPLE_RATE
                        )
                        # The measured laptop input is quiet. A bounded local
                        # preamp raises speech for VAD/ASR; clipping is prevented.
                        if self.mic_gain != 1.0:
                            block_16k = np.clip(
                                block_16k * self.mic_gain, -1.0, 1.0
                            ).astype(np.float32)

                        vad_window.append(block_16k)
                        block_counter += 1
                        speech_detected = False

                        if len(vad_window) == self.VAD_WINDOW_BLOCKS:
                            window_audio = np.concatenate(tuple(vad_window))
                            speech_regions = get_speech_timestamps(
                                window_audio,
                                vad_options=vad_options,
                                sampling_rate=self.WHISPER_SAMPLE_RATE,
                            )
                            speech_detected = bool(speech_regions)

                        segment_audio = segmenter.push(
                            block_16k, speech_detected
                        )
                        if segment_audio is not None:
                            self._processing.set()
                            break

            except Exception as exc:
                if not self._stop_event.is_set() and not self._user_paused.is_set():
                    self.error.emit(
                        "Microphone or local Silero VAD failed. Check the input "
                        f"device and audio permissions. Details: {exc}"
                    )
                    break
                break

            if self._stop_event.is_set():
                break
            if self._user_paused.is_set() or self._discard_pending.is_set():
                segmenter.reset()
                self._processing.clear()
                continue
            if segment_audio is None:
                continue

            try:
                self.status_changed.emit("Transcribing · Whisper Tiny + Silero VAD")
                segments, info = model.transcribe(
                    segment_audio,
                    beam_size=1,
                    language=None,
                    initial_prompt=(
                        "The speaker uses English, Urdu, Hindi, or a natural mixture "
                        "of these. Urdu and Hindi may be spoken in Roman/Latin letters. "
                        "Prefer Roman/Latin script for Urdu and Hindi words, "
                        "preserve English words and code-switching, and do not translate."
                    ),
                    vad_filter=True,
                    vad_parameters=whisper_vad_options,
                    condition_on_previous_text=False,
                    language_detection_threshold=0.25,
                    language_detection_segments=2,
                )

                detected_language = getattr(info, "language", None)
                detected_probability = getattr(info, "language_probability", 0.0)
                supported_language = select_supported_language(
                    detected_language,
                    detected_probability,
                    getattr(info, "all_language_probs", None),
                )

                if supported_language is None:
                    self._processing.clear()
                    self.status_changed.emit(
                        "I can currently understand English, Urdu, Hindi and mixed speech. "
                        "Please repeat a little more clearly."
                    )
                    continue

                # If Whisper's unrestricted top guess was Greek, Spanish or
                # another language, discard that decode and retry using only
                # the strongest sufficiently plausible supported language.
                if detected_language != supported_language:
                    self.status_changed.emit(
                        f"Rechecking speech as {supported_language.upper()} · supported languages only"
                    )
                    segments, info = model.transcribe(
                        segment_audio,
                        beam_size=1,
                        language=supported_language,
                        initial_prompt=asr_prompt_for_language(supported_language),
                        vad_filter=True,
                        vad_parameters=whisper_vad_options,
                        condition_on_previous_text=False,
                    )

                transcript = " ".join(
                    part.text.strip() for part in segments if part.text.strip()
                ).strip()
                detected_language = supported_language

                # If the user paused/ended while Whisper was working, never
                # submit that pending transcript after the privacy boundary.
                if (
                    self._stop_event.is_set()
                    or self._user_paused.is_set()
                    or self._discard_pending.is_set()
                ):
                    self._processing.clear()
                    if self._stop_event.is_set():
                        break
                    continue

                if transcript and detected_language in SUPPORTED_VOICE_LANGUAGES:
                    self.transcript_ready.emit(transcript, detected_language)
                elif not transcript:
                    self._processing.clear()
            except Exception as exc:
                self._processing.clear()
                if not self._stop_event.is_set():
                    self.error.emit(f"Speech recognition failed: {exc}")

        self.status_changed.emit("Voice input stopped")
