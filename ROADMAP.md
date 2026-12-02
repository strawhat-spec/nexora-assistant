# Nexora Approved Roadmap

## Implemented in Phase 1.3.1
- Removed nested opacity effects to prevent QPainter lifecycle warnings.
- Kept lightweight thinking-dot animation and smooth animated chat scrolling.
- Fixed composer sizing so its engine selector, Voice and Send controls remain visible.

## Implemented in Phase 1.3
- Rounded two-row conversation composer with the engine selector inside it.
- Composer engine menu displays Spark, Core, Insight, Forge, Council and Apex.
- Spark is the only connected/selectable backend; other entries show honest planned/locked status.
- Multi-line composer with Enter-to-send and Shift+Enter newline behavior.
- Lightweight UI motion: workspace fade-in, message-area fade transition, thinking dots and button hover feedback.
- Functional composer plus menu for confirmed new conversation, Voice Mode entry and shortcuts.

## Implemented in Phase 1.2
- Separate conversation workspace and floating voice-mode orb.
- Orb hidden by default in normal conversation mode.
- Orb appears only when the user activates Voice Mode.
- Always-on-top and draggable simple orb.
- Single-click pause/resume UI control.
- Right-click menu to open conversation, pause/resume, or end Voice Mode.
- Local Ollama Spark engine connection.
- Project-local SQLite conversation history.
- Nexora branded engine catalog metadata.

## Implemented in Phase 2.0 — Voice Intelligence Foundation
- Real microphone capture only after explicit Voice Mode activation.
- Local faster-whisper tiny multilingual recognition using CPU/int8.
- Automatic English, Urdu and Hindi primary-language detection.
- Local Piper female TTS voices for English, Hindi and Pakistani Urdu.
- Orb Pause closes the microphone input stream; End Voice Mode stops it.
- Microphone closes during AI response generation and TTS playback to prevent echo.
- Only one TTS voice model is held in memory at a time.

## Implemented in Phase 2.1 — Intelligent Voice Detection
- Replaced fixed RMS speech gating with local Silero VAD from faster-whisper.
- Added a short pre-roll buffer so the first syllable is less likely to be clipped.
- Added two-of-three VAD confirmation to reduce single transient/noise triggers.
- Added bounded configurable microphone pre-amplification for the quiet laptop input.
- Added VAD-based utterance end detection and a 15-second segment safety limit.
- Enabled Silero VAD again during Whisper transcription as a final silence filter.
- Pause/End now discards an in-flight transcript that has not yet been submitted.

### Remaining voice refinements
- Streaming partial transcripts and lower-latency turn-taking.
- True barge-in while Nexora is speaking (microphone currently closes during TTS to prevent echo).
- Roman Urdu/Hindi script normalization and better code-switch voice segmentation.
- User-selectable female voice variants and speech-speed controls.

### Orb visual system
- Keep the current simple orb during early development.
- Later implement the approved premium double-ring / inner-vortex design.
- Add the selected visual states: Idle, Listening, Thinking, Speaking, Focus Lock,
  Sleeping, Privacy Paused and Security Challenge.
- Add smooth motion, glow, particles and voice-reactive visuals after voice I/O works.
- Add switchable orb appearance variants after the first stable visual implementation.

### Orb usability additions
- Smart Screen Position: optional edge snapping / screen-aware placement.
- Focus Protection: keep the orb from obstructing active typing areas and important controls.
- Mini Voice Panel and visual-state preference memory can be added in a later UI pass.

### AI engines
- Spark: current local engine, connected through the configured Ollama model.
- Core: second free engine, provider/model selection pending.
- Insight: Plus advanced reasoning engine.
- Forge: Plus developer engine.
- Council: Plus special multi-model synthesis engine.
- Apex: Pro premium routing engine.
- Add cloud adapters only after the local desktop foundation is stable.
- Subscription enforcement/payment logic is not part of the current standalone desktop scope.

### Conversation UI refinements
- Rich Markdown/code rendering and per-message bubble animation can be improved in a later UI pass.
- Attachment/file/image ingestion is not active yet; add only when the backend can process those inputs.
- Engine switching becomes operational as provider adapters and routing are implemented.

### Workspace capabilities
- Functional Projects, Favorites, Documents and Code Sessions.
- Better conversation organization and session separation.
- Rich code/document/research result panels.
- Contextual panel with real project and memory context.

## Scope exclusions
- No website, website backend, website chatbot or website integration in this project.
- No autonomous terminal execution, file deletion, browser control, webcam monitoring,
  background surveillance, or unapproved system changes.


## Implemented in Phase 2.1.1 — Voice Language Guard
- Restrict Voice Mode recognition to English (`en`), Urdu (`ur`) and Hindi (`hi`).
- If unrestricted detection chooses another language, retry only when one supported language has a sufficiently close probability; otherwise reject the unclear/out-of-scope utterance.
- Add ASR hints for English/Urdu/Hindi code-switching and Roman Urdu/Roman Hindi.
- Pass the detected supported language into the voice reply as a request-scoped system instruction.
- Keep the assistant's spoken reply within English, Urdu, Hindi or a natural mixture; match Roman/native script where the transcript makes it clear.
- Keep this instruction out of persistent conversation memory.


## Implemented in Phase 2.1.2 — Voice Activation Greeting & Stop Output
- Moved the greeting from application launch to explicit Voice Mode activation.
- Added the exact English greeting `Nexora online!` using the installed English female voice.
- Added a friendly synthesis preset with a safe fallback to Piper defaults.
- Delayed microphone opening until the greeting ends to prevent speaker echo.
- Added a composer Stop control that cancels the streaming Ollama generation request.
- Reused the Stop control to stop active female TTS playback and resume listening.
