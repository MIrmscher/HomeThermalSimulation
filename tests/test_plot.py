"""Tests for the step-change outside temperature profile and plotting."""

import matplotlib
import matplotlib.pyplot as plt

matplotlib.use("Agg")

import numpy as np
import pytest

from homethermal.models import House, Room
from homethermal.plot import plot_heating_powers, plot_temperatures
from homethermal.simulation import simulate
from homethermal.weather import step_profile


def test_step_profile_holds_then_jumps():
    profile = step_profile(10.0, -5.0, n_steps=120, step_time=3600.0, time_step=60.0)
    assert profile.size == 120
    assert np.all(profile[:60] == 10.0)
    assert np.all(profile[60:] == -5.0)


def test_step_profile_before_step_time_is_flat():
    profile = step_profile(5.0, 0.0, n_steps=60, step_time=7200.0, time_step=60.0)
    assert np.all(profile == 5.0)


def test_rooms_relax_to_new_outside_temperature_after_step():
    house = House()
    house.add_room(Room(
        name="living room",
        floor_area=25.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=30.0,
        initial_temperature=20.0,
    ))
    outside = step_profile(10.0, -5.0, n_steps=2880, step_time=0.0, time_step=60.0)
    result = simulate(house, outside, heating_powers=0.0, time_step=60.0)
    assert result.temperatures[0, 0] == pytest.approx(20.0)
    assert result.temperatures[0, -1] == pytest.approx(-5.0, abs=0.1)
    assert np.all(np.diff(result.temperatures[0]) <= 0.0)


def test_plot_temperatures_draws_rooms_and_outside():
    house = House()
    house.add_room(Room(
        name="living room",
        floor_area=25.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=30.0,
        initial_temperature=20.0,
    ))
    house.add_room(Room(
        name="bedroom",
        floor_area=15.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=20.0,
        initial_temperature=20.0,
    ))
    outside = step_profile(10.0, -5.0, n_steps=240, step_time=3600.0, time_step=60.0)
    result = simulate(house, outside, heating_powers=0.0, time_step=60.0)

    fig, axes = plt.subplots()
    returned = plot_temperatures(result, axes=axes)
    assert returned is axes
    assert len(axes.lines) == 3  # two rooms plus the outside series
    labels = [line.get_label() for line in axes.lines]
    assert labels == ["living room", "bedroom", "Outside"]

    power_axes = plot_heating_powers(result)
    assert len(power_axes.lines) == 2
    matplotlib.pyplot.close("all")
