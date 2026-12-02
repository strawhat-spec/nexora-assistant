import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class VoiceActivationWiringTests(unittest.TestCase):
    def test_greeting_is_called_from_voice_activation(self):
        source = (ROOT / "nexora/desktop/app.py").read_text(encoding="utf-8")
        start = source.index("def start_voice_mode():")
        end = source.index("def toggle_voice_pause():", start)
        self.assertIn("play_voice_activation_greeting(female_tts)", source[start:end])

    def test_no_automatic_greeting_on_application_launch(self):
        source = (ROOT / "nexora/desktop/app.py").read_text(encoding="utf-8")
        self.assertNotIn("QTimer.singleShot(800, announce_nexora_online)", source)
        self.assertNotIn("play_startup_greeting", source)

    def test_voice_microphone_starts_after_greeting_finishes(self):
        source = (ROOT / "nexora/desktop/app.py").read_text(encoding="utf-8")
        start = source.index("def on_tts_finished():")
        end = source.index("def on_tts_error(", start)
        section = source[start:end]
        self.assertIn("voice.start()", section)
        self.assertIn("activation_greeting_active", section)


if __name__ == "__main__":
    unittest.main()
