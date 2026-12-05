"""Tests for the time-dependent simulation."""

import numpy as np
import pytest

from homethermal.heating import hysteresis_controller
from homethermal.models import House, Room
from homethermal.simulation import simulate
from homethermal.weather import constant_profile, sinusoidal_daily_profile


def build_house():
    house = House()
    living = Room(
        name="living room",
        floor_area=25.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=30.0,
        initial_temperature=20.0,
    )
    bedroom = Room(
        name="bedroom",
        floor_area=15.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=25.0,
        initial_temperature=18.0,
    )
    house.add_room(living)
    house.add_room(bedroom)
    house.connect_rooms(living, bedroom, area=8.0)
    return house


def test_temperatures_decay_towards_constant_outside_temperature():
    house = build_house()
    result = simulate(house, constant_profile(0.0, 500), heating_powers=0.0, time_step=60.0)
    assert result.temperatures.shape[1] == 500
    assert np.all(np.diff(result.temperatures[0]) <= 0.0)
    final = result.temperatures[0, -1]
    assert 0.0 < final < 20.0


def test_interior_coupling_pulls_rooms_together():
    house = build_house()
    result = simulate(house, constant_profile(20.0, 2000), heating_powers=0.0, time_step=60.0)
    gap_start = abs(result.temperatures[0, 0] - result.temperatures[1, 0])
    gap_end = abs(result.temperatures[0, -1] - result.temperatures[1, -1])
    assert gap_end < gap_start / 2.0
    assert result.temperatures[0, -1] == pytest.approx(20.0, abs=0.1)
    assert result.temperatures[1, -1] == pytest.approx(20.0, abs=0.1)


def test_heating_balances_losses_at_steady_state():
    house = build_house()
    living = house.rooms[0]
    bedroom = house.rooms[1]
    delta = 20.0
    power = living.external_conductance * delta
    result = simulate(
        house, constant_profile(0.0, 1440), heating_powers=[power, 0.0], time_step=60.0
    )
    # Analytic steady state: heat delivered balances external losses and the
    # flow through the interior wall into the unheated bedroom.
    conductance_int = house.interior_walls[0].conductance
    denominator = (
        living.external_conductance
        + conductance_int
        - conductance_int**2
        / (bedroom.external_conductance + conductance_int)
    )
    expected = power / denominator
    assert result.temperatures[0, -1] == pytest.approx(expected, abs=0.5)
    assert result.temperatures[1, -1] < result.temperatures[0, -1]


def test_hysteresis_controller_cycles_around_setpoint():
    house = build_house()
    controllers = [hysteresis_controller(setpoint=21.0, power=3000.0) for _ in house.rooms]
    result = simulate(
        house,
        constant_profile(5.0, 1440),
        heating_controllers=controllers,
        time_step=60.0,
    )
    for room_index in range(len(house.rooms)):
        series = result.temperatures[room_index]
        assert series.max() <= 21.0 + 1.0
        # Skip the warm-up from the initial temperature; afterwards the
        # hysteresis band must hold the room near the setpoint.
        assert series[200:].min() >= 21.0 - 2.0
        assert result.heating_powers[room_index].max() == 3000.0
        assert result.heating_powers[room_index].min() == 0.0


def test_record_interval_downsamples_output():
    house = build_house()
    result = simulate(
        house,
        constant_profile(0.0, 240),
        heating_powers=0.0,
        time_step=60.0,
        record_interval=600.0,
    )
    assert result.temperatures.shape[1] == 24
    assert result.times[0] == 0.0
    assert result.times[1] == 600.0


def test_daily_outside_profile_bounds():
    profile = sinusoidal_daily_profile(mean_temperature=10.0, amplitude=6.0, n_steps=1440, time_step=60.0)
    assert profile.min() == pytest.approx(4.0, abs=0.1)
    assert profile.max() == pytest.approx(16.0, abs=0.1)
