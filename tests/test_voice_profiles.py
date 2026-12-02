import unittest

from nexora.voice.profiles import FEMALE_VOICES, female_voice_for_language, normalize_language


class VoiceProfileTests(unittest.TestCase):
    def test_three_supported_female_voice_profiles(self):
        self.assertEqual(set(FEMALE_VOICES), {"en", "ur", "hi"})
        self.assertIn("hfc_female", FEMALE_VOICES["en"]["id"])
        self.assertIn("priyamvada", FEMALE_VOICES["hi"]["id"])
        self.assertIn("aegis_female", FEMALE_VOICES["ur"]["id"])

    def test_language_normalization(self):
        self.assertEqual(normalize_language("ur-PK"), "ur")
        self.assertEqual(normalize_language("hi"), "hi")
        self.assertEqual(normalize_language("en-US"), "en")
        self.assertEqual(normalize_language(None), "en")

    def test_urdu_and_hindi_voice_selection(self):
        self.assertEqual(female_voice_for_language("ur")["id"], "ur_PK-aegis_female-medium")
        self.assertEqual(female_voice_for_language("hi")["id"], "hi_IN-priyamvada-medium")


if __name__ == "__main__":
    unittest.main()
