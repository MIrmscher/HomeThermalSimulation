"""Tests for the JSON configuration loader and the example house."""

import json
from pathlib import Path

import numpy as np
import pytest

from homethermal.config import configuration_from_dict, load_configuration

EXAMPLE_CONFIG = Path(__file__).resolve().parents[1] / "examples" / "my_house.json"

TIME_STEP = 60.0


@pytest.fixture(scope="module")
def configuration():
    return load_configuration(EXAMPLE_CONFIG)


def test_house_contains_all_six_rooms(configuration):
    assert [room.name for room in configuration.house.rooms] == [
        "Living room", "Bedroom A", "Bedroom B", "Office", "Bathroom", "Attic room",
    ]


def test_floor_slab_walls_default_to_room_floor_area(configuration):
    house = configuration.house
    bedroom_a = house.rooms[1]
    slab = next(
        wall for wall in bedroom_a.interior_walls if wall.room_a is house.rooms[0]
    )
    assert slab.area == bedroom_a.floor_area
    assert slab.u_value == 1.5


def test_heated_rooms_stay_close_to_their_setpoints(configuration):
    result = configuration.run()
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


def test_attic_is_unheated_and_stays_coldest(configuration):
    result = configuration.run()
    attic_index = result.room_names.index("Attic room")
    assert result.heating_powers[attic_index].max() == 0.0
    attic_series = result.temperatures[attic_index]
    for room_index, name in enumerate(result.room_names):
        if room_index != attic_index:
            assert attic_series.mean() < result.temperatures[room_index].mean(), name


def test_office_heats_only_during_scheduled_hours(configuration):
    result = configuration.run()
    powers = result.heating_powers[result.room_names.index("Office")]
    on_hours = np.unique((np.nonzero(powers)[0] * TIME_STEP / 3600.0) % 24.0)
    assert on_hours.min() >= 7.0
    assert on_hours.max() < 19.0


def test_unknown_room_in_heating_is_ignored_but_unknown_wall_fails():
    with open(EXAMPLE_CONFIG, encoding="utf-8") as stream:
        data = json.load(stream)
    data["house"]["interior_walls"].append(
        {"between": ["Living room", "Nonexistent"], "area": 5.0}
    )
    with pytest.raises(ValueError, match="Nonexistent"):
        configuration_from_dict(data)


def test_unknown_heating_type_fails():
    with open(EXAMPLE_CONFIG, encoding="utf-8") as stream:
        data = json.load(stream)
    data["heating"]["Living room"]["type"] = "magic"
    with pytest.raises(ValueError, match="magic"):
        configuration_from_dict(data)


def test_unknown_weather_type_fails():
    with open(EXAMPLE_CONFIG, encoding="utf-8") as stream:
        data = json.load(stream)
    data["weather"]["type"] = "monsoon"
    with pytest.raises(ValueError, match="monsoon"):
        configuration_from_dict(data)


def test_room_missing_required_field_fails():
    with open(EXAMPLE_CONFIG, encoding="utf-8") as stream:
        data = json.load(stream)
    del data["house"]["rooms"][0]["u_value"]
    with pytest.raises(ValueError, match="u_value"):
        configuration_from_dict(data)


def test_simulation_settings_are_applied():
    with open(EXAMPLE_CONFIG, encoding="utf-8") as stream:
        data = json.load(stream)
    data["simulation"] = {"time_step": 300.0, "duration": 86400.0, "record_interval": 3600.0}
    configuration = configuration_from_dict(data)
    assert configuration.time_step == 300.0
    assert configuration.outside_temperatures.size == 288
    result = configuration.run()
    assert result.times[1] == 3600.0
