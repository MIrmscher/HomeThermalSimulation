"""Outside temperature profiles used as simulation inputs."""

from __future__ import annotations

import numpy as np


def constant_profile(value: float, n_steps: int) -> np.ndarray:
    """An outside temperature that never changes."""
    return np.full(n_steps, float(value))


def sinusoidal_daily_profile(
    mean_temperature: float,
    amplitude: float,
    n_steps: int,
    time_step: float,
    minimum_hour: float = 4.0,
) -> np.ndarray:
    """A daily temperature cycle.

    The temperature oscillates around ``mean_temperature`` with the given
    amplitude and reaches its minimum at ``minimum_hour`` each day.
    """
    hours = np.arange(n_steps) * time_step / 3600.0
    phase = 2.0 * np.pi * (hours - minimum_hour) / 24.0
    return mean_temperature - amplitude * np.cos(phase)
