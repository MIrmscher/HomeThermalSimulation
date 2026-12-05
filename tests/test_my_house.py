"""Tests for the full-house example configuration."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest

from homethermal.simulation import simulate
from homethermal.weather import sinusoidal_daily_profile

EXAMPLE_PATH = Path(__file__).resolve().parents[1] / "examples" / "my_house.py"
spec = importlib.util.spec_from_file_location("my_house_example", EXAMPLE_PATH)
my_house = importlib.util.module_from_spec(spec)
spec.loader.exec_module(my_house)

TIME_STEP = 60.0


def build_result(n_steps=1440):
    house = my_house.build_house()
    controllers = my_house.build_controllers(house)
    outside = sinusoidal_daily_profile(
        mean_temperature=4.0, amplitude=5.0, n_steps=n_steps, time_step=TIME_STEP
    )
    return house, simulate(house, outside, heating_controllers=controllers, time_step=TIME_STEP)


def test_house_contains_all_six_rooms():
    house = my_house.build_house()
    assert [room.name for room in house.rooms] == [
        "Living room", "Bedroom A", "Bedroom B", "Office", "Bathroom", "Attic room",
    ]


def test_every_room_is_thermally_connected():
    house = my_house.build_house()
    for room in house.rooms:
        assert room.interior_walls, f"{room.name} has no interior coupling"
        assert room.external_conductance > 0.0


def test_attic_is_unheated_and_stays_coldest():
    house, result = build_result()
    attic_index = result.room_names.index("Attic room")
    assert result.heating_powers[attic_index].max() == 0.0
    attic_series = result.temperatures[attic_index]
    for room_index, name in enumerate(result.room_names):
        if room_index != attic_index:
            assert attic_series.mean() < result.temperatures[room_index].mean(), name


def test_heated_rooms_stay_close_to_their_setpoints():
    _, result = build_result()
    expected_means = {
        "Living room": 21.0,
        "Bedroom A": 19.0,
        "Bedroom B": 19.0,
        "Bathroom": 23.0,
    }
    for name, setpoint in expected_means.items():
        series = result.temperatures_of(name)
        assert series.mean() == pytest.approx(setpoint, abs=1.5), name
        assert series.max() <= setpoint + 1.0, name


def test_office_heats_only_during_scheduled_hours():
    _, result = build_result(n_steps=1440)
    office_index = result.room_names.index("Office")
    powers = result.heating_powers[office_index]
    on_hours = np.unique((np.nonzero(powers)[0] * TIME_STEP / 3600.0) % 24.0)
    assert on_hours.min() >= 7.0
    assert on_hours.max() < 19.0


def test_office_does_not_overheat_within_schedule():
    _, result = build_result(n_steps=1440)
    office_series = result.temperatures_of("Office")
    assert office_series.max() <= 21.0
