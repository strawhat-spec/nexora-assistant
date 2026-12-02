"""Small NumPy-only audio helpers used by Nexora voice input."""
from __future__ import annotations


def resample_mono(audio, source_rate: int, target_rate: int = 16000):
    """Resample one short mono block with NumPy only."""
    import numpy as np

    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    if source_rate == target_rate:
        return audio
    target_length = max(1, int(round(len(audio) * target_rate / source_rate)))
    old_positions = np.arange(len(audio), dtype=np.float32)
    new_positions = np.linspace(
        0, max(0, len(audio) - 1), target_length, dtype=np.float32
    )
    return np.interp(new_positions, old_positions, audio).astype(np.float32)
