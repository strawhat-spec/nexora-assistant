import unittest

from nexora.voice.language_policy import (
    asr_prompt_for_language,
    select_supported_language,
    voice_reply_instruction,
)


class LanguagePolicyTests(unittest.TestCase):
    def test_accepts_only_supported_primary_codes(self):
        self.assertEqual(select_supported_language("en", 0.9, []), "en")
        self.assertEqual(select_supported_language("ur", 0.8, []), "ur")
        self.assertEqual(select_supported_language("hi", 0.7, []), "hi")

    def test_recovers_allowed_language_when_global_guess_is_close_but_unsupported(self):
        probs = [("el", 0.40), ("en", 0.34), ("ur", 0.15), ("hi", 0.04)]
        self.assertEqual(
            select_supported_language("el", 0.40, probs),
            "en",
        )

    def test_rejects_audio_that_is_confidently_outside_supported_languages(self):
        probs = [("es", 0.88), ("en", 0.04), ("ur", 0.02), ("hi", 0.01)]
        self.assertIsNone(select_supported_language("es", 0.88, probs))

    def test_rejects_missing_language_probabilities_for_unsupported_guess(self):
        self.assertIsNone(select_supported_language("el", 0.65, None))

    def test_asr_prompts_cover_roman_urdu_and_hindi(self):
        self.assertIn("Roman Urdu", asr_prompt_for_language("ur"))
        self.assertIn("Roman Hindi", asr_prompt_for_language("hi"))

    def test_voice_reply_rules_never_allow_greek_or_spanish(self):
        for code in ("en", "ur", "hi"):
            instruction = voice_reply_instruction(code, "hello")
            self.assertIn("Never reply in Greek, Spanish", instruction)
            self.assertIn("natural mixture", instruction)

    def test_latin_transcript_uses_roman_urdu_reply_style(self):
        instruction = voice_reply_instruction("ur", "aap kaisay hain")
        self.assertIn("Roman Urdu", instruction)

    def test_devanagari_transcript_uses_devanagari_hindi(self):
        instruction = voice_reply_instruction("hi", "आप कैसे हैं")
        self.assertIn("Devanagari", instruction)

    def test_urdu_script_transcript_uses_urdu_script(self):
        instruction = voice_reply_instruction("ur", "آپ کیسے ہیں")
        self.assertIn("Urdu script", instruction)


if __name__ == "__main__":
    unittest.main()
