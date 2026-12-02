"""Local Ollama chat provider with streaming and cancellation support."""
from __future__ import annotations

import asyncio
import json
import threading

import httpx


class GenerationCancelled(Exception):
    """Raised when the user explicitly stops an in-progress response."""


def parse_ollama_stream_line(line: str) -> tuple[str, bool]:
    """Return (content, done) for one newline-delimited Ollama response."""
    if not line or not line.strip():
        return "", False
    payload = json.loads(line)
    content = payload.get("message", {}).get("content", "")
    return content or "", bool(payload.get("done", False))


class OllamaProvider:
    def __init__(self, base_url: str, model: str, timeout: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    async def chat(
        self,
        messages: list[dict[str, str]],
        cancel_event: threading.Event | None = None,
    ) -> str:
        if cancel_event is not None and cancel_event.is_set():
            raise GenerationCancelled()

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": True,
        }
        parts: list[str] = []

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST", f"{self.base_url}/api/chat", json=payload
            ) as response:
                response.raise_for_status()

                async def close_stream_when_cancelled():
                    if cancel_event is None:
                        return
                    while not cancel_event.is_set():
                        await asyncio.sleep(0.05)
                    await response.aclose()

                watcher = (
                    asyncio.create_task(close_stream_when_cancelled())
                    if cancel_event is not None
                    else None
                )
                try:
                    async for line in response.aiter_lines():
                        if cancel_event is not None and cancel_event.is_set():
                            raise GenerationCancelled()
                        if not line:
                            continue
                        content, done = parse_ollama_stream_line(line)
                        if content:
                            parts.append(content)
                        if done:
                            break
                except GenerationCancelled:
                    raise
                except Exception:
                    if cancel_event is not None and cancel_event.is_set():
                        raise GenerationCancelled()
                    raise
                finally:
                    if watcher is not None:
                        watcher.cancel()
                        try:
                            await watcher
                        except asyncio.CancelledError:
                            pass

        if cancel_event is not None and cancel_event.is_set():
            raise GenerationCancelled()
        return "".join(parts).strip()

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.is_success
        except httpx.HTTPError:
            return False
