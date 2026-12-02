"""On-device female text-to-speech using Piper voice models."""
from __future__ import annotations

import gc
import os
import tempfile
import threading
import wave

from PyQt6.QtCore import QObject, pyqtSignal
from nexora.voice.profiles import female_voice_for_language, voice_model_path


class LocalFemaleTTS(QObject):
    playback_finished = pyqtSignal()
    status_changed = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._voice = None
        self._voice_id: str | None = None
        self._lock = threading.Lock()

    def speak(
        self, text: str, language: str | None = None, *, friendly: bool = False
    ) -> None:
        clean_text = (text or "").strip()
        if not clean_text:
            self.playback_finished.emit()
            return

        self.stop()
        self._cancel_event = threading.Event()
        profile = female_voice_for_language(language)
        self.status_changed.emit(f"Preparing female voice · {profile['label']}")
        self._thread = threading.Thread(
            target=self._synthesize_and_play,
            args=(clean_text, language, self._cancel_event, friendly),
            name="NexoraFemaleTTS",
            daemon=True,
        )
        self._thread.start()

    def _synthesize_and_play(
        self, text, language, cancel_event, friendly: bool = False
    ) -> None:
        audio_path = None
        try:
            import numpy as np
            import sounddevice as sd
            from piper import PiperVoice

            model_path = voice_model_path(language)
            if not model_path.exists():
                raise FileNotFoundError(
                    f"Female voice model is missing: {model_path.name}. "
                    "Run scripts/setup_voice.sh to download all three female voices."
                )

            voice_id = model_path.stem
            with self._lock:
                if self._voice is None or self._voice_id != voice_id:
                    # Keep only one language model in RAM at a time.
                    self._voice = None
                    self._voice_id = None
                    gc.collect()
                    self.status_changed.emit(f"Loading local female voice · {voice_id}")
                    self._voice = PiperVoice.load(str(model_path), use_cuda=False)
                    self._voice_id = voice_id
                voice = self._voice

            if cancel_event.is_set():
                return

            fd, audio_path = tempfile.mkstemp(prefix="nexora_voice_", suffix=".wav")
            os.close(fd)
            with wave.open(audio_path, "wb") as wav_file:
                if friendly:
                    try:
                        # A slightly quicker, warm delivery for the short
                        # activation greeting. Fall back to model defaults
                        # on older Piper builds without SynthesisConfig.
                        from piper import SynthesisConfig
                        preset = SynthesisConfig(
                            length_scale=0.96,
                            noise_scale=0.667,
                            noise_w_scale=0.8,
                        )
                        voice.synthesize_wav(text, wav_file, syn_config=preset)
                    except (ImportError, TypeError):
                        voice.synthesize_wav(text, wav_file)
                else:
                    voice.synthesize_wav(text, wav_file)

            if cancel_event.is_set():
                return

            with wave.open(audio_path, "rb") as wav_file:
                sample_rate = wav_file.getframerate()
                channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
                frames = wav_file.readframes(wav_file.getnframes())

            if sample_width != 2:
                raise RuntimeError(f"Unsupported audio sample width: {sample_width}")

            audio = np.frombuffer(frames, dtype=np.int16)
            if channels > 1:
                audio = audio.reshape(-1, channels)

            self.status_changed.emit(
                f"Speaking · {female_voice_for_language(language)['label']}"
            )
            sd.play(audio, samplerate=sample_rate)
            sd.wait()

            if not cancel_event.is_set():
                self.playback_finished.emit()

        except Exception as exc:
            if not cancel_event.is_set():
                self.error.emit(str(exc))
        finally:
            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass

    def stop(self) -> None:
        self._cancel_event.set()
        try:
            import sounddevice as sd
            sd.stop()
        except Exception:
            pass
