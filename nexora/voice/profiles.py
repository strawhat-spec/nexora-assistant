"""Female-only local Piper voice profiles for Nexora."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
VOICE_DIR = PROJECT_ROOT / "models" / "voices"

FEMALE_VOICES = {
    "en": {"id": "en_US-hfc_female-medium", "label": "English · HFC Female"},
    "hi": {"id": "hi_IN-priyamvada-medium", "label": "Hindi · Priyamvada"},
    "ur": {"id": "ur_PK-aegis_female-medium", "label": "Urdu · Aegis Female"},
}

def normalize_language(language: str | None) -> str:
    code = (language or "").strip().lower().replace("_", "-")
    if code.startswith("ur"):
        return "ur"
    if code.startswith("hi"):
        return "hi"
    return "en"

def female_voice_for_language(language: str | None) -> dict[str, str]:
    return FEMALE_VOICES[normalize_language(language)]

def voice_model_path(language: str | None) -> Path:
    return VOICE_DIR / f"{female_voice_for_language(language)['id']}.onnx"
