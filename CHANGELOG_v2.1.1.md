# Nexora v2.1.1 — Limited Voice Languages

## Supported in Voice Mode
- English
- Urdu
- Hindi
- Natural English/Urdu/Hindi mixed speech
- Roman Urdu and Roman Hindi (best-effort ASR prompting and response script matching)

## Changes
- Added a strict supported-language allow-list: `en`, `ur`, `hi`.
- Prevented Greek, Spanish and other unsupported detections from being submitted to the chat assistant.
- Added a probability-based retry using the strongest supported language when Whisper's top guess is an unsupported language but an allowed language is sufficiently plausible.
- Added a clear retry message when speech does not confidently match a supported language.
- Added ASR prompts for code-switching and a preference for Roman/Latin script when transcribing Urdu/Hindi.
- Passed the selected language to the assistant as a per-turn system instruction.
- Constrained voice replies to English, Urdu, Hindi and natural combinations of them.
- Matched Roman/native script when the transcript makes the script apparent.
- Kept voice-language instructions request-scoped, not stored in SQLite conversation memory.

## Notes
- Roman Urdu and Roman Hindi recognition is best-effort: Whisper may still return native script on some utterances.
- Mixed-language turns use the strongest detected supported language as the primary TTS voice.
- No new language models or cloud services are added.
