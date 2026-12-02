import unittest
import numpy as np

from nexora.voice.vad_segmenter import VADSpeechSegmenter


class VADSpeechSegmenterTests(unittest.TestCase):
    def block(self, value, size=3200):
        return np.full(size, value, dtype=np.float32)

    def test_ignores_single_noise_spike(self):
        segmenter = VADSpeechSegmenter()
        self.assertIsNone(segmenter.push(self.block(0.1), True))
        self.assertIsNone(segmenter.push(self.block(0.0), False))
        self.assertIsNone(segmenter.push(self.block(0.0), False))
        self.assertFalse(segmenter.active)

    def test_starts_with_confirmed_speech_and_keeps_preroll(self):
        segmenter = VADSpeechSegmenter(pre_roll_blocks=3)
        blocks = [self.block(0.01), self.block(0.02), self.block(0.03)]
        segmenter.push(blocks[0], False)
        segmenter.push(blocks[1], True)
        segmenter.push(blocks[2], True)
        self.assertTrue(segmenter.active)
        # Three quiet blocks end the utterance.
        self.assertIsNone(segmenter.push(self.block(0.0), False))
        self.assertIsNone(segmenter.push(self.block(0.0), False))
        result = segmenter.push(self.block(0.0), False)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 6 * 3200)
        self.assertAlmostEqual(float(result[0]), 0.01, places=5)

    def test_max_segment_length_flushes(self):
        segmenter = VADSpeechSegmenter(
            pre_roll_blocks=1,
            start_votes_required=1,
            vote_window=1,
            end_silence_blocks=10,
            max_segment_blocks=3,
            min_speech_votes=1,
        )
        segmenter.push(self.block(0.1), True)
        segmenter.push(self.block(0.2), True)
        result = segmenter.push(self.block(0.3), True)
        self.assertIsNotNone(result)
        self.assertEqual(len(result), 3 * 3200)
        self.assertFalse(segmenter.active)

    def test_reset_discards_partial_utterance(self):
        segmenter = VADSpeechSegmenter()
        segmenter.push(self.block(0.1), True)
        segmenter.push(self.block(0.1), True)
        self.assertTrue(segmenter.active)
        segmenter.reset()
        self.assertFalse(segmenter.active)
        self.assertIsNone(segmenter.push(self.block(0.0), False))


if __name__ == "__main__":
    unittest.main()
