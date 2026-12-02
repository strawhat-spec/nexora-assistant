# Nexora Phase 2 — Local Voice Intelligence

## Added
- Real microphone capture only after Voice Mode is activated.
- Local multilingual speech recognition using faster-whisper `tiny` on CPU/int8.
- Automatic primary-language detection for English, Urdu and Hindi.
- Local Piper female speech output for English, Hindi and Pakistani Urdu.
- The orb's Pause closes the microphone input stream; End Voice stops capture.
- Microphone input closes while Nexora is generating and speaking, preventing speaker echo.
- Only one Piper voice model is held in memory at a time.
- Temporary speech WAV files are deleted after playback.

## Install on Ubuntu
From the Nexora project directory, run:

```bash
bash scripts/setup_voice.sh
```

The setup script installs PortAudio system libraries, Python packages and three female voice models in `models/voices/`.

The first Voice Mode activation downloads the multilingual Whisper `tiny` model into `models/whisper/`. Internet is required for this first model download; after that, speech recognition and synthesis are local.

## Female voice profiles
- English: `en_US-hfc_female-medium`
- Hindi: `hi_IN-priyamvada-medium`
- Urdu (Pakistan): `ur_PK-aegis_female-medium`

Whisper's detected primary language chooses the female voice. Mixed-language speech uses the dominant detected language. Roman Urdu is not a separate spoken language; speech recognition may display spoken Roman Urdu as Urdu script. Roman-script normalization and more detailed code-switch voice segmentation are future refinements.

## Privacy
- No microphone capture before explicit Voice Mode activation.
- Pause closes the input stream; End Voice stops the capture worker.
- STT and TTS are local; speech audio and assistant replies are not sent to a cloud speech provider.
- No permanent voice recordings are saved.

## Hardware
- Whisper `tiny`, CPU/int8; no CUDA/GPU required.
- Piper loads only one language voice model at a time.
- Designed for the i5-1235U / 8GB RAM baseline. Actual latency depends on CPU load, mic quality and background noise.

## Troubleshooting
- Check Ubuntu Settings → Sound → Input if the microphone cannot open.
- If PortAudio is missing, rerun the setup script.
- If a voice model is missing, rerun the setup script.
- Close other applications using the microphone and restart Voice Mode if the input device is busy.

## Licensing note
The Piper Python runtime is GPL-3.0 in current releases, while individual voice models have their own model-card licenses. This is a local development build. Before redistributing Nexora as an installer or commercial product, review the runtime and each voice model's license and attribution requirements.

## Phase 2.1 — Speech detection calibration
- Fixed RMS gating has been replaced by faster-whisper's bundled Silero VAD.
- Speech is evaluated locally from 0.8-second rolling windows; a two-of-three confirmation is required before an utterance starts.
- A 0.6-second pre-roll helps preserve the beginning of a spoken phrase.
- The microphone input is pre-amplified by a bounded default gain of 4.0 for the measured quiet laptop input. The app clamps this value to 1.0–8.0.
- To adjust later, set `NEXORA_MIC_GAIN` in `.env`; change it gradually and retest in a quiet room. This is digital gain, not a replacement for OS input gain.
- Pause/End discards any pending utterance so speech captured before the privacy boundary is not submitted afterward.
- The mic remains closed during AI response generation and TTS playback. True hands-free barge-in is a later phase because it requires echo control.

## Voice activation greeting and Stop Output
- The app does not speak a greeting on desktop launch.
- When the user explicitly activates Voice Mode, Nexora says `Nexora online!` using the installed English female voice profile.
- The microphone opens only after the greeting finishes. If the user pauses, ends Voice Mode or presses Stop during the greeting, playback is cancelled safely.
- While the local Ollama model is generating, the composer arrow changes to a square Stop button. It closes the active streaming request so generation can stop.
- The same button stops active Piper speech output and returns Voice Mode to listening.
