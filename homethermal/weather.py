"""Outside temperature profiles used as simulation inputs."""

from __future__ import annotations

import numpy as np


def constant_profile(value: float, n_steps: int) -> np.ndarray:
    """An outside temperature that never changes."""
    return np.full(n_steps, float(value))


def step_profile(
    initial_temperature: float,
    final_temperature: float,
    n_steps: int,
    step_time: float,
    time_step: float,
) -> np.ndarray:
    """A single step change in outside temperature.

    The temperature holds at ``initial_temperature`` until ``step_time``
    (in seconds since the start), then jumps to ``final_temperature`` for
    the remainder of the series.
    """
    step_index = int(round(step_time / time_step))
    profile = np.full(n_steps, float(initial_temperature))
    profile[step_index:] = float(final_temperature)
    return profile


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
