# Nexora v2.1.2 — Voice Activation Greeting & Stop Output

## Voice activation greeting
- The greeting is spoken only when the user activates Voice Mode.
- Exact greeting: `Nexora online!`
- Uses the already-installed English female Piper model `en_US-hfc_female-medium`.
- Requests a slightly quicker, friendly synthesis preset where supported by the installed Piper version; safely falls back to the model's normal synthesis settings.
- The microphone starts only after the greeting finishes, preventing the laptop speakers from feeding back into the microphone.
- Pausing or ending Voice Mode during the greeting cancels the greeting safely.
- The previous automatic Urdu greeting at application launch has been removed.

## Stop Output control
- The composer send arrow changes to a square Stop button while Nexora is generating.
- Stop cancels the active Ollama streaming HTTP request, not only the thinking animation.
- The same Stop control appears while Nexora is speaking through TTS.
- Pressing Stop during TTS playback stops audio and returns Voice Mode to listening.
- Cancelled output is not added to assistant conversation memory.

## Preserved
- English, Urdu, Hindi, mixed-language, Roman Urdu and Roman Hindi Voice Mode policy.
- Local Silero VAD, Whisper Tiny, Piper female voice models and Ollama.
- Existing simple orb, privacy boundaries and offline-first architecture.
