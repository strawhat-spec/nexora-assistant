import unittest
from nexora.core.personality import NEXORA_SYSTEM_PROMPT

class PersonalityPromptTests(unittest.TestCase):
    def test_privacy_boundaries_are_present(self):
        self.assertIn("not an autonomous system-control agent", NEXORA_SYSTEM_PROMPT)
        self.assertIn("Do not access cameras", NEXORA_SYSTEM_PROMPT)

if __name__ == "__main__":
    unittest.main()
