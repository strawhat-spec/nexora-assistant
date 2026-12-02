import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class StopOutputWiringTests(unittest.TestCase):
    def test_chat_composer_has_generation_and_tts_stop_paths(self):
        source = (ROOT / "nexora/desktop/chat_window.py").read_text(encoding="utf-8")
        self.assertIn("output_stop_requested = pyqtSignal()", source)
        self.assertIn("def stop_generation(self):", source)
        self.assertIn("self.worker.cancel()", source)
        self.assertIn('self._show_stop_button("Stop generating response")', source)
        self.assertIn('self._show_stop_button("Stop voice output")', source)

    def test_ollama_provider_uses_streaming_and_closes_on_cancel(self):
        source = (ROOT / "nexora/providers/ollama_provider.py").read_text(encoding="utf-8")
        self.assertIn('"stream": True', source)
        self.assertIn("await response.aclose()", source)
        self.assertIn("raise GenerationCancelled()", source)

    def test_worker_passes_cancellation_event_to_router(self):
        source = (ROOT / "nexora/desktop/chat_window.py").read_text(encoding="utf-8")
        self.assertIn("cancel_event=self.cancel_event", source)
        self.assertIn("self.cancel_event.set()", source)

    def test_app_connects_stop_tts_action(self):
        source = (ROOT / "nexora/desktop/app.py").read_text(encoding="utf-8")
        self.assertIn("window.output_stop_requested.connect(stop_voice_output)", source)
        self.assertIn("female_tts.stop()", source)


if __name__ == "__main__":
    unittest.main()
