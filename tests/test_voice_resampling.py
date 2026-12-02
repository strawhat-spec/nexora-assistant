import unittest
import numpy as np

from nexora.voice.audio_utils import resample_mono


class VoiceResamplingTests(unittest.TestCase):
    def test_same_rate_preserves_samples(self):
        source = np.linspace(-0.5, 0.5, 1600, dtype=np.float32)
        result = resample_mono(source, 16000, 16000)
        np.testing.assert_allclose(result, source)

    def test_44100_to_16000_has_expected_length(self):
        source = np.zeros(4410, dtype=np.float32)
        result = resample_mono(source, 44100, 16000)
        self.assertEqual(len(result), 1600)
        self.assertEqual(result.dtype, np.float32)


if __name__ == "__main__":
    unittest.main()
