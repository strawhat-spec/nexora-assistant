import unittest

from nexora.voice.startup_greeting import (
    STARTUP_GREETING_LANGUAGE,
    STARTUP_GREETING_TEXT,
    play_voice_activation_greeting,
)


class FakeTTS:
    def __init__(self):
        self.calls = []

    def speak(self, text, language, *, friendly=False):
        self.calls.append((text, language, friendly))


class StartupGreetingTests(unittest.TestCase):
    def test_greeting_uses_exact_english_phrase_and_voice(self):
        self.assertEqual(STARTUP_GREETING_TEXT, "Nexora online!")
        self.assertEqual(STARTUP_GREETING_LANGUAGE, "en")

    def test_greeting_requests_friendly_delivery(self):
        tts = FakeTTS()
        play_voice_activation_greeting(tts)
        self.assertEqual(tts.calls, [("Nexora online!", "en", True)])


if __name__ == "__main__":
    unittest.main()
