"""Data models describing the house, its rooms, and the walls between them."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

AIR_DENSITY = 1.2          # kg/m^3 at ~20 degC
AIR_SPECIFIC_HEAT = 1005.0  # J/(kg*K)
FURNITURE_HEAT_CAPACITY_FACTOR = 5.0  # multiplier on air heat capacity


@dataclass
class Room:
    """A single room of the house.

    The room is modeled as one lumped thermal mass (air + furniture) with
    heat exchange to the outside through its envelope and to neighboring
    rooms through interior walls.
    """

    name: str
    floor_area: float            # m^2
    ceiling_height: float        # m
    u_value: float               # W/(m^2*K), envelope U-value
    external_wall_area: float    # m^2 of opaque exterior wall
    initial_temperature: float = 20.0  # degC
    window_area: float = 0.0     # m^2
    window_u_value: float = 1.3  # W/(m^2*K)
    air_change_rate: float = 0.5  # 1/h, ventilation/infiltration
    _neighbors: list = field(default_factory=list, repr=False)

    @property
    def volume(self) -> float:
        return self.floor_area * self.ceiling_height

    @property
    def heat_capacity(self) -> float:
        """Effective thermal capacity of the room air plus furniture, J/K."""
        air_capacity = self.volume * AIR_DENSITY * AIR_SPECIFIC_HEAT
        return FURNITURE_HEAT_CAPACITY_FACTOR * air_capacity

    @property
    def ventilation_conductance(self) -> float:
        """UA contribution of air changes per hour, W/K."""
        return self.air_change_rate / 3600.0 * self.volume * AIR_DENSITY * AIR_SPECIFIC_HEAT

    @property
    def external_conductance(self) -> float:
        """Total UA value to the outside, W/K."""
        return (
            self.u_value * self.external_wall_area
            + self.window_u_value * self.window_area
            + self.ventilation_conductance
        )

    def connect(self, wall: "InteriorWall") -> None:
        """Register an interior wall connecting this room to another room."""
        self._neighbors.append(wall)

    @property
    def interior_walls(self) -> list:
        return list(self._neighbors)

    def temperature_derivative(
        self,
        temperature: float,
        outside_temperature: float,
        heating_power: float = 0.0,
    ) -> float:
        """Net dT/dt in K/s for this room in isolation (no interior coupling)."""
        net_power = (
            heating_power
            - self.external_conductance * (temperature - outside_temperature)
        )
        return net_power / self.heat_capacity


@dataclass
class InteriorWall:
    """A wall (or door/opening) exchanging heat between two rooms."""

    room_a: Room
    room_b: Room
    area: float                 # m^2
    u_value: float = 2.0        # W/(m^2*K)

    @property
    def conductance(self) -> float:
        return self.u_value * self.area


@dataclass
class House:
    """A collection of rooms and the interior walls connecting them."""

    name: str = "House"
    rooms: list = field(default_factory=list)
    interior_walls: list = field(default_factory=list)

    def add_room(self, room: Room) -> Room:
        self.rooms.append(room)
        return room

    def connect_rooms(self, room_a: Room, room_b: Room, area: float, u_value: float = 2.0) -> InteriorWall:
        wall = InteriorWall(room_a=room_a, room_b=room_b, area=area, u_value=u_value)
        self.interior_walls.append(wall)
        room_a.connect(wall)
        room_b.connect(wall)
        return wall

    def temperatures(self) -> np.ndarray:
        return np.array([room.initial_temperature for room in self.rooms], dtype=float)
