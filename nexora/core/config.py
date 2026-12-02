from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


def as_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("NEXORA_APP_NAME", "Nexora")
    ollama_base_url: str = os.getenv(
        "OLLAMA_BASE_URL", "http://127.0.0.1:11434"
    ).rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    memory_enabled: bool = as_bool(os.getenv("NEXORA_MEMORY_ENABLED"), True)
    voice_model: str = os.getenv("NEXORA_VOICE_MODEL", "tiny")
    mic_gain: float = float(os.getenv("NEXORA_MIC_GAIN", "4.0"))


settings = Settings()
