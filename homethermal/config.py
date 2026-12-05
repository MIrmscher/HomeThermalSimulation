"""Load house configurations from JSON files.

A configuration file describes the rooms of a house, the interior walls
between them, per-room heating controllers, the outside-temperature
profile, and the simulation settings::

    {
        "house": {
            "name": "Family house",
            "rooms": [
                {
                    "name": "Living room",
                    "floor_area": 35.0,
                    "ceiling_height": 2.6,
                    "u_value": 0.4,
                    "external_wall_area": 45.0,
                    "window_area": 8.0,
                    "initial_temperature": 20.0
                }
            ],
            "interior_walls": [
                {"between": ["Living room", "Bedroom"], "area": 16.0,
                 "u_value": 1.5}
            ]
        },
        "heating": {
            "Living room": {"type": "hysteresis", "setpoint": 21.0,
                            "power": 2500.0},
            "Office": {"type": "schedule_thermostat", "setpoint": 20.0,
                       "power": 1000.0, "on_hours": 7, "off_hours": 19},
            "Attic room": {"type": "none"}
        },
        "weather": {
            "type": "sinusoidal_daily", "mean_temperature": 4.0,
            "amplitude": 5.0
        },
        "simulation": {"time_step": 60.0, "duration": 259200.0}
    }

An interior wall without an explicit ``area`` uses the floor area of the
second room in ``between``, which matches a floor/ceiling slab between
storeys. Weather types are ``constant``, ``step`` and
``sinusoidal_daily``; heating types are ``constant``, ``hysteresis``,
``schedule_power``, ``schedule_thermostat`` and ``none``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np

from . import heating, weather
from .models import House, Room

SIMULATION_DEFAULTS = {
    "time_step": 60.0,
    "duration": 3 * 24 * 3600.0,
    "record_interval": None,
}

ROOM_FIELDS = (
    "floor_area",
    "ceiling_height",
    "u_value",
    "external_wall_area",
)
ROOM_OPTIONAL_FIELDS = (
    "initial_temperature",
    "window_area",
    "window_u_value",
    "air_change_rate",
)

CONTROLLER_BUILDERS = {
    "constant": heating.constant_power,
    "hysteresis": heating.hysteresis_controller,
    "schedule_power": heating.schedule_power,
    "schedule_thermostat": heating.schedule_thermostat,
}


@dataclass
class Configuration:
    """A fully parsed simulation configuration."""

    house: House
    controllers: list
    outside_temperatures: np.ndarray
    time_step: float
    duration: float
    record_interval: float | None

    def run(self):
        """Run the simulation described by this configuration."""
        from .simulation import simulate

        return simulate(
            self.house,
            self.outside_temperatures,
            heating_controllers=self.controllers,
            time_step=self.time_step,
            record_interval=self.record_interval,
        )


def load_configuration(path: str) -> Configuration:
    """Parse a JSON configuration file into a :class:`Configuration`."""
    with open(path, encoding="utf-8") as stream:
        data = json.load(stream)
    return configuration_from_dict(data)


def configuration_from_dict(data: dict) -> Configuration:
    house_data = data.get("house")
    if not isinstance(house_data, dict):
        raise ValueError("configuration requires a 'house' object")

    house = _build_house(house_data)
    controllers = _build_controllers(data.get("heating", {}), house)
    outside = _build_weather(data.get("weather", {}), data.get("simulation", {}))
    simulation = _build_simulation(data.get("simulation", {}), outside.size)

    return Configuration(
        house=house,
        controllers=controllers,
        outside_temperatures=outside,
        time_step=simulation["time_step"],
        duration=simulation["duration"],
        record_interval=simulation["record_interval"],
    )


def _build_house(house_data: dict) -> House:
    house = House(name=house_data.get("name", "House"))
    for room_data in house_data.get("rooms", []):
        try:
            name = room_data["name"]
            fields = {key: room_data[key] for key in ROOM_FIELDS}
        except KeyError as error:
            raise ValueError(f"room entry missing required field {error}") from error
        unknown = set(room_data) - set(ROOM_FIELDS) - set(ROOM_OPTIONAL_FIELDS) - {"name"}
        if unknown:
            raise ValueError(f"room '{name}' has unknown fields: {sorted(unknown)}")
        optional = {key: room_data[key] for key in ROOM_OPTIONAL_FIELDS if key in room_data}
        house.add_room(Room(name=name, **fields, **optional))

    for wall_data in house_data.get("interior_walls", []):
        between = wall_data.get("between")
        if not isinstance(between, list) or len(between) != 2:
            raise ValueError("interior wall needs 'between' with exactly two room names")
        room_a = _find_room(house, between[0])
        room_b = _find_room(house, between[1])
        if "area" in wall_data:
            area = float(wall_data["area"])
        else:
            area = room_b.floor_area
        house.connect_rooms(room_a, room_b, area=area, u_value=wall_data.get("u_value", 2.0))
    return house


def _find_room(house: House, name: str) -> Room:
    for room in house.rooms:
        if room.name == name:
            return room
    raise ValueError(f"unknown room name: '{name}'")


def _build_controllers(heating_data: dict, house: House) -> list:
    controllers = []
    for room in house.rooms:
        spec = heating_data.get(room.name)
        if spec is None or spec.get("type") == "none":
            controllers.append(lambda temperature, time: 0.0)
            continue
        controller_type = spec.get("type")
        builder = CONTROLLER_BUILDERS.get(controller_type)
        if builder is None:
            raise ValueError(
                f"unknown heating type '{controller_type}' for room '{room.name}'"
            )
        kwargs = {key: value for key, value in spec.items() if key != "type"}
        controllers.append(builder(**kwargs))
    return controllers


def _build_weather(weather_data: dict, simulation_data: dict) -> np.ndarray:
    time_step = simulation_data.get("time_step", SIMULATION_DEFAULTS["time_step"])
    duration = simulation_data.get("duration", SIMULATION_DEFAULTS["duration"])
    n_steps = max(1, int(round(duration / time_step)))
    weather_type = weather_data.get("type", "constant")

    if weather_type == "constant":
        return weather.constant_profile(weather_data.get("temperature", 0.0), n_steps)
    if weather_type == "step":
        return weather.step_profile(
            initial_temperature=weather_data["initial_temperature"],
            final_temperature=weather_data["final_temperature"],
            n_steps=n_steps,
            step_time=weather_data["step_time"],
            time_step=time_step,
        )
    if weather_type == "sinusoidal_daily":
        return weather.sinusoidal_daily_profile(
            mean_temperature=weather_data.get("mean_temperature", 10.0),
            amplitude=weather_data.get("amplitude", 5.0),
            n_steps=n_steps,
            time_step=time_step,
            minimum_hour=weather_data.get("minimum_hour", 4.0),
        )
    raise ValueError(f"unknown weather type '{weather_type}'")


def _build_simulation(simulation_data: dict, n_steps: int) -> dict:
    merged = dict(SIMULATION_DEFAULTS)
    merged.update(simulation_data)
    time_step = float(merged["time_step"])
    if time_step <= 0.0:
        raise ValueError("simulation time_step must be positive")
    if merged["record_interval"] is not None:
        merged["record_interval"] = float(merged["record_interval"])
    return merged
