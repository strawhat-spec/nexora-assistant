# Nexora v2.0 — Local Voice Intelligence

## Added
- Local microphone capture, gated by explicit Voice Mode activation.
- Local faster-whisper tiny multilingual speech recognition on CPU/int8.
- Automatic primary language detection for English, Urdu and Hindi.
- Local Piper female TTS voices for English, Hindi and Pakistani Urdu.
- Automatic female voice selection based on detected language.
- Real orb Pause/Resume microphone control and End Voice shutdown.
- Microphone closes during AI generation and TTS playback to avoid echo.
- Temporary TTS WAV files are deleted after playback.
- Voice model directory and setup script.

## Preserved
- Conversation UI and composer engine selector.
- Simple floating orb; premium orb animations remain deferred.
- Local Ollama Spark engine and existing project-local chat memory.
- Website integration remains excluded.

## Remaining refinements
- Streaming partial transcripts, barge-in interruption and mixed-language voice segmentation.
- Roman Urdu/Hindi script normalization.
- More voice styles and user-controlled speed.
