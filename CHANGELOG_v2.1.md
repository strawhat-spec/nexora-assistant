# Nexora v2.1 — Intelligent Voice Detection

## Added
- Replaced fixed RMS threshold gating with bundled Silero VAD.
- Added 0.8-second rolling VAD context and two-of-three start confirmation.
- Added 0.6-second pre-roll to preserve the beginning of speech.
- Added configurable, bounded microphone pre-amplification (default 4.0x).
- Added VAD-based end-of-utterance detection and a 15-second segment cap.
- Enabled VAD filtering in Whisper transcription.
- Pause/End discards any pending transcript that has not been submitted.
- Added unit tests for noise-spike rejection, pre-roll, segment end, max length and reset.

## Preserved
- Local CPU/int8 Whisper Tiny.
- Local Piper English, Urdu and Hindi female voices.
- Local Ollama Spark backend and existing conversation UI.
- Simple floating orb and always-on-top behaviour.
- No website integration and no autonomous system actions.

## Remaining
- Streaming partial transcripts and faster turn-taking.
- True barge-in during TTS (requires echo control).
- Better Roman Urdu and mixed-language output handling.
