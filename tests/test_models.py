"""Tests for the room thermal model."""

import pytest

from homethermal.models import Room, House


def make_room(**overrides):
    defaults = dict(
        name="living room",
        floor_area=25.0,
        ceiling_height=2.5,
        u_value=0.5,
        external_wall_area=30.0,
        initial_temperature=20.0,
    )
    defaults.update(overrides)
    return Room(**defaults)


def test_volume_from_floor_area_and_ceiling_height():
    room = make_room()
    assert room.volume == pytest.approx(62.5)


def test_heat_capacity_is_positive_and_scales_with_volume():
    small = make_room(floor_area=10.0)
    large = make_room(floor_area=40.0)
    assert small.heat_capacity > 0
    assert large.heat_capacity == pytest.approx(4.0 * small.heat_capacity)


def test_external_conductance_includes_walls_windows_and_ventilation():
    room = make_room(window_area=5.0, window_u_value=1.3, air_change_rate=0.5)
    ventilation = 0.5 / 3600.0 * room.volume * 1.2 * 1005.0
    expected = 0.5 * 30.0 + 1.3 * 5.0 + ventilation
    assert room.external_conductance == pytest.approx(expected)


def test_warm_room_cools_towards_cold_outside():
    room = make_room()
    derivative = room.temperature_derivative(
        temperature=20.0, outside_temperature=0.0, heating_power=0.0
    )
    assert derivative < 0


def test_steady_state_power_matches_conductance_times_difference():
    room = make_room()
    delta = 20.0
    power = room.external_conductance * delta
    derivative = room.temperature_derivative(
        temperature=room.initial_temperature, outside_temperature=0.0, heating_power=power
    )
    assert derivative == pytest.approx(0.0, abs=1e-12)


def test_house_connect_rooms_registers_wall_on_both_sides():
    house = House()
    living = make_room(name="living")
    kitchen = make_room(name="kitchen")
    house.add_room(living)
    house.add_room(kitchen)
    wall = house.connect_rooms(living, kitchen, area=10.0)
    assert wall in living.interior_walls
    assert wall in kitchen.interior_walls
    assert wall.conductance == pytest.approx(2.0 * 10.0)
