# Nexora — Personal Desktop AI Assistant

Nexora is an offline-first personal desktop AI assistant designed to provide local AI conversations, multilingual voice interaction and a dedicated floating voice interface.

## Completed Features

- Desktop conversational workspace
- Local Ollama AI integration
- Spark engine connected to the local LLM
- Multiple branded engine options in the engine catalog
- Floating, draggable, always-on-top voice orb
- Voice Mode activation and pause/resume controls
- Automatic spoken-language detection
- English, Urdu and Hindi voice interaction
- Roman Urdu, Roman Hindi and mixed-language support on a best-effort basis
- Local Whisper speech recognition
- Silero Voice Activity Detection
- Three local female Piper voices
- Voice activation greeting: "Nexora online!"
- Stop Generation and Stop Voice Output controls
- Local SQLite conversation history
- Automated tests for core features

## Technology Stack

- Python
- PyQt6
- Ollama
- Whisper / faster-whisper
- Silero VAD
- Piper TTS
- SQLite
- NumPy
- SoundDevice

## Engine Availability

Spark is the currently connected engine.

Core, Insight, Forge, Council and Apex are catalog entries planned for future provider integration.

Subscription and payment functionality is not implemented in this desktop project.

## Installation

### 1. Install prerequisites

On Ubuntu/Debian-based Linux:

```bash
sudo apt-get update
sudo apt-get install -y python3 python3-venv python3-pip
```

### 2. Create the Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Configure Nexora

```bash
cp -n .env.example .env
```

### 4. Install voice dependencies and models

```bash
bash scripts/setup_voice.sh
```

This installs the required Linux audio dependencies and Python packages and downloads the English, Hindi and Urdu Piper voice models.

Whisper Tiny is downloaded automatically on first Voice Mode activation.

### 5. Install and configure Ollama

Install Ollama separately, then download the recommended lightweight model:

```bash
ollama pull qwen2.5:1.5b
```

The model can be changed through the local `.env` configuration.

### 6. Launch Nexora

```bash
python main.py
```

## Run Tests

```bash
python -m compileall -q .
python -m unittest discover -s tests -v
```

## Project Structure

```text
nexora/
    core/
    desktop/
    providers/
    voice/

models/
    voices/
    whisper/

scripts/
tests/

main.py
requirements.txt
.env.example
.gitignore
README.md
ROADMAP.md
VOICE_SETUP.md
```

Downloaded model weights, local databases, credentials and virtual environments are intentionally excluded from the repository.

## Platform

Linux desktop is the current development target. Windows compatibility is planned.

Website integration is outside the scope of this standalone desktop project.

## Development Roadmap

See ROADMAP.md for planned development phases and future improvements.

## Licensing

The Piper runtime and individual voice models have separate licensing terms. Review their respective licenses before redistribution or commercial distribution of Nexora.
