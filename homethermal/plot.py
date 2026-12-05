"""Plotting helpers for simulation results.

Matplotlib is an optional dependency; import this module only when it is
installed (``pip install .[plot]``).
"""

from __future__ import annotations

import matplotlib.pyplot as plt

from .simulation import SimulationResult


def plot_temperatures(result: SimulationResult, axes=None):
    """Plot room temperatures and the outside temperature over time.

    Parameters
    ----------
    result:
        The simulation result to plot.
    axes:
        Optional matplotlib axes to draw on; a new figure is created when
        omitted.

    Returns
    -------
    The matplotlib axes holding the plot.
    """
    if axes is None:
        _, axes = plt.subplots(figsize=(10, 5))
    hours = result.times / 3600.0
    for room_index, name in enumerate(result.room_names):
        axes.plot(hours, result.temperatures[room_index], label=name)
    axes.plot(
        hours,
        result.outside_temperatures,
        label="Outside",
        linestyle="--",
        color="black",
        linewidth=1.0,
    )
    axes.set_xlabel("Time (h)")
    axes.set_ylabel("Temperature (degC)")
    axes.set_title("Room temperatures")
    axes.grid(True)
    axes.legend()
    return axes


def plot_heating_powers(result: SimulationResult, axes=None):
    """Plot the heating power applied to each room over time."""
    if axes is None:
        _, axes = plt.subplots(figsize=(10, 4))
    hours = result.times / 3600.0
    for room_index, name in enumerate(result.room_names):
        axes.plot(hours, result.heating_powers[room_index] / 1000.0, label=name)
    axes.set_xlabel("Time (h)")
    axes.set_ylabel("Heating power (kW)")
    axes.set_title("Heating power per room")
    axes.grid(True)
    axes.legend()
    return axes
