"""Time-dependent simulation of room temperatures.

The house is modeled as a network of lumped thermal masses (one per room).
For each room ``i`` the energy balance is::

    C_i * dT_i/dt = P_i - UA_ext,i * (T_i - T_out) - sum_j UA_int,ij * (T_i - T_j)

where ``C_i`` is the effective heat capacity of the room, ``UA_ext,i`` the
conductance to the outside (walls, windows, ventilation) and ``UA_int,ij``
the conductance of interior walls to adjacent rooms. The system is
integrated with an explicit forward Euler scheme, which is adequate for the
small time steps typical of building thermal dynamics.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .models import House


@dataclass
class SimulationResult:
    """Time series of the simulation state."""

    times: np.ndarray                 # s since start
    temperatures: np.ndarray          # shape (n_rooms, n_steps), degC
    outside_temperatures: np.ndarray  # shape (n_steps,), degC
    heating_powers: np.ndarray        # shape (n_rooms, n_steps), W
    room_names: list = field(default_factory=list)

    def temperatures_of(self, room_name: str) -> np.ndarray:
        index = self.room_names.index(room_name)
        return self.temperatures[index]


def simulate(
    house: House,
    outside_temperatures,
    heating_powers=None,
    heating_controllers=None,
    time_step: float = 60.0,
    record_interval: float | None = None,
) -> SimulationResult:
    """Integrate room temperatures over the supplied outside-temperature series.

    Parameters
    ----------
    house:
        The house (rooms and interior walls) to simulate.
    outside_temperatures:
        Sequence of outside temperatures in degC, one value per time step.
    heating_powers:
        Optional heating power in W. Either a scalar applied to every room at
        every step, a sequence with one constant value per room, or a 2D
        array of shape ``(n_rooms, n_steps)`` for time-varying power.
    heating_controllers:
        Optional list with one callable per room, ``f(temperature, time) ->
        power_w``, evaluated every step with the room's current temperature.
        Takes precedence over ``heating_powers`` for those rooms.
    time_step:
        Integration step in seconds (also the spacing of
        ``outside_temperatures``).
    record_interval:
        Interval in seconds at which the state is recorded. Defaults to
        ``time_step`` (record every step).
    """
    n_rooms = len(house.rooms)
    outside = np.asarray(outside_temperatures, dtype=float)
    n_steps = outside.size

    if heating_controllers is not None:
        if len(heating_controllers) != n_rooms:
            raise ValueError(
                "heating_controllers needs one callable per room "
                f"({n_rooms}); got {len(heating_controllers)}"
            )
    if heating_powers is None:
        powers = np.zeros((n_rooms, n_steps))
    else:
        powers = np.asarray(heating_powers, dtype=float)
        if powers.ndim == 0:
            powers = np.full((n_rooms, n_steps), float(powers))
        elif powers.ndim == 1:
            powers = np.broadcast_to(powers[:, None], (n_rooms, n_steps)).astype(float)
        elif powers.shape != (n_rooms, n_steps):
            raise ValueError(
                "heating_powers must be a scalar, one value per room, or an "
                f"array of shape ({n_rooms}, {n_steps}); got {powers.shape}"
            )

    if record_interval is None:
        record_interval = time_step
    record_every = max(1, int(round(record_interval / time_step)))

    capacity = np.array([room.heat_capacity for room in house.rooms])
    conductance_ext = np.array([room.external_conductance for room in house.rooms])

    interior_pairs = [
        (house.rooms.index(wall.room_a), house.rooms.index(wall.room_b), wall.conductance)
        for wall in house.interior_walls
    ]

    temperatures = house.temperatures()
    n_records = (n_steps + record_every - 1) // record_every
    times = np.empty(n_records)
    temps_rec = np.empty((n_rooms, n_records))
    out_rec = np.empty(n_records)
    power_rec = np.empty((n_rooms, n_records))

    record_index = 0
    for step in range(n_steps):
        t_out = outside[step]
        if heating_controllers is not None:
            step_powers = np.array(
                [
                    heating_controllers[room_index](temperatures[room_index], step * time_step)
                    for room_index in range(n_rooms)
                ]
            )
        else:
            step_powers = powers[:, step]
        # Record before applying the step so record 0 is the initial state.
        if step % record_every == 0 and record_index < n_records:
            times[record_index] = step * time_step
            temps_rec[:, record_index] = temperatures
            out_rec[record_index] = t_out
            power_rec[:, record_index] = step_powers
            record_index += 1

        heat_flow_interior = np.zeros(n_rooms)
        for i, j, conductance in interior_pairs:
            flow = conductance * (temperatures[j] - temperatures[i])
            heat_flow_interior[i] += flow
            heat_flow_interior[j] -= flow

        derivatives = (
            step_powers
            + heat_flow_interior
            - conductance_ext * (temperatures - t_out)
        ) / capacity
        temperatures = temperatures + derivatives * time_step

    return SimulationResult(
        times=times,
        temperatures=temps_rec,
        outside_temperatures=out_rec,
        heating_powers=power_rec,
        room_names=[room.name for room in house.rooms],
    )
