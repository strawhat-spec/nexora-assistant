from __future__ import annotations

import threading

from nexora.core.config import settings
from nexora.core.personality import NEXORA_SYSTEM_PROMPT
from nexora.providers.ollama_provider import OllamaProvider, GenerationCancelled


class BrainRouter:
    # Phase 1: local Ollama only. Cloud adapters are a later development phase.
    def __init__(self):
        self.local = OllamaProvider(
            settings.ollama_base_url, settings.ollama_model
        )

    async def chat(
        self,
        conversation: list[dict[str, str]],
        cancel_event: threading.Event | None = None,
    ) -> str:
        messages = [{"role": "system", "content": NEXORA_SYSTEM_PROMPT}]
        messages.extend(conversation)
        try:
            return await self.local.chat(messages, cancel_event=cancel_event)
        except GenerationCancelled:
            raise
        except Exception as exc:
            raise RuntimeError(
                f"Local AI is unavailable. Check that Ollama is running and "
                f"'{settings.ollama_model}' is installed. Details: {exc}"
            ) from exc
