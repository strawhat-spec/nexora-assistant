"""Speech segment state machine driven by Silero VAD decisions.

This module deliberately contains no microphone, Qt, or model-loading code so
its state transitions can be tested without audio hardware.
"""
from __future__ import annotations

from collections import deque
from typing import Iterable

import numpy as np


class VADSpeechSegmenter:
    """Build utterances from VAD decisions while retaining a short pre-roll."""

    def __init__(
        self,
        pre_roll_blocks: int = 3,
        start_votes_required: int = 2,
        vote_window: int = 3,
        end_silence_blocks: int = 3,
        max_segment_blocks: int = 75,
        min_speech_votes: int = 2,
    ):
        self.pre_roll_blocks = max(1, int(pre_roll_blocks))
        self.start_votes_required = max(1, int(start_votes_required))
        self.vote_window = max(self.start_votes_required, int(vote_window))
        self.end_silence_blocks = max(1, int(end_silence_blocks))
        self.max_segment_blocks = max(1, int(max_segment_blocks))
        self.min_speech_votes = max(1, int(min_speech_votes))
        self.reset()

    def reset(self) -> None:
        self._pre_roll = deque(maxlen=self.pre_roll_blocks)
        self._votes = deque(maxlen=self.vote_window)
        self._frames: list[np.ndarray] = []
        self._active = False
        self._silence_blocks = 0
        self._speech_votes = 0

    @property
    def active(self) -> bool:
        return self._active

    def push(self, audio_block: np.ndarray, speech_detected: bool):
        """Add one 200 ms block; return a complete float32 utterance or None."""
        block = np.asarray(audio_block, dtype=np.float32).reshape(-1)
        if block.size == 0:
            return None

        detected = bool(speech_detected)
        self._pre_roll.append(block)

        if not self._active:
            self._votes.append(detected)
            if sum(self._votes) >= self.start_votes_required:
                self._active = True
                self._frames = list(self._pre_roll)
                self._speech_votes = sum(self._votes)
                self._silence_blocks = 0
            return None

        self._frames.append(block)
        if detected:
            self._speech_votes += 1
            self._silence_blocks = 0
        else:
            self._silence_blocks += 1

        reached_end = self._silence_blocks >= self.end_silence_blocks
        reached_limit = len(self._frames) >= self.max_segment_blocks
        if reached_end or reached_limit:
            utterance = np.concatenate(self._frames).astype(np.float32, copy=False)
            valid = self._speech_votes >= self.min_speech_votes
            self.reset()
            return utterance if valid else None

        return None
