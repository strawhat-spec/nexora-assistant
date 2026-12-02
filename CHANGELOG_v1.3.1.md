# Nexora v1.3.1 — Qt Painter Stability & Composer Layout Fix

## Fixed
- Removed nested opacity graphics effects that could trigger Qt painter warnings.
- Kept lightweight motion through smooth chat auto-scroll and animated thinking dots.
- Reduced composer vertical footprint so the engine selector, Voice and Send controls remain visible.
- Kept multi-line input, Enter-to-send, Shift+Enter newline behavior and all engine menu entries.

## Preserved
- Existing project-local SQLite database and configuration.
- Local Ollama Spark backend.
- Dual-interface separation and simple floating orb.
- No website integration or subscription/payment implementation.
