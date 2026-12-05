"""Example: full house simulation.

Ground floor living room; first floor with bedroom A, bedroom B, office,
and bathroom; second floor attic room. Rooms couple to the outside through
their envelope and to each other through interior walls and floor slabs
between storeys. Each room has its own thermostat; the attic is unheated.
Run with: python examples/my_house.py
Requires matplotlib (install with the ``plot`` extra).
"""

import sys

sys.path.insert(0, ".")

from homethermal.heating import hysteresis_controller, schedule_thermostat
from homethermal.models import House, Room
from homethermal.plot import plot_heating_powers, plot_temperatures
from homethermal.simulation import simulate
from homethermal.weather import sinusoidal_daily_profile

TIME_STEP = 60.0
N_STEPS = 3 * 24 * 60  # three days at one-minute resolution


def build_house() -> House:
    house = House(name="Family house")

    ground_floor_height = 2.6
    first_floor_height = 2.6
    attic_height = 2.2

    living_room = house.add_room(Room(
        name="Living room",
        floor_area=35.0,
        ceiling_height=ground_floor_height,
        u_value=0.4,
        external_wall_area=45.0,
        window_area=8.0,
        initial_temperature=20.0,
    ))
    bedroom_a = house.add_room(Room(
        name="Bedroom A",
        floor_area=16.0,
        ceiling_height=first_floor_height,
        u_value=0.4,
        external_wall_area=20.0,
        window_area=3.0,
        initial_temperature=18.0,
    ))
    bedroom_b = house.add_room(Room(
        name="Bedroom B",
        floor_area=14.0,
        ceiling_height=first_floor_height,
        u_value=0.4,
        external_wall_area=16.0,
        window_area=2.0,
        initial_temperature=18.0,
    ))
    office = house.add_room(Room(
        name="Office",
        floor_area=12.0,
        ceiling_height=first_floor_height,
        u_value=0.4,
        external_wall_area=12.0,
        window_area=2.0,
        initial_temperature=19.0,
    ))
    bathroom = house.add_room(Room(
        name="Bathroom",
        floor_area=8.0,
        ceiling_height=first_floor_height,
        u_value=0.4,
        external_wall_area=6.0,
        window_area=1.0,
        initial_temperature=20.0,
    ))
    attic = house.add_room(Room(
        name="Attic room",
        floor_area=25.0,
        ceiling_height=attic_height,
        u_value=0.6,
        external_wall_area=45.0,
        window_area=2.0,
        initial_temperature=15.0,
    ))

    # Walls between rooms on the first floor.
    house.connect_rooms(bedroom_a, bedroom_b, area=6.0, u_value=2.0)
    house.connect_rooms(bedroom_a, office, area=5.0, u_value=2.0)
    house.connect_rooms(bedroom_b, bathroom, area=4.0, u_value=2.0)
    house.connect_rooms(office, bathroom, area=4.0, u_value=2.0)

    # Floor slabs between the ground floor and the first floor.
    house.connect_rooms(living_room, bedroom_a, area=bedroom_a.floor_area, u_value=1.5)
    house.connect_rooms(living_room, bedroom_b, area=bedroom_b.floor_area, u_value=1.5)
    house.connect_rooms(living_room, office, area=office.floor_area, u_value=1.5)
    house.connect_rooms(living_room, bathroom, area=bathroom.floor_area, u_value=1.5)

    # Insulated ceiling between the first floor and the attic.
    house.connect_rooms(bedroom_a, attic, area=10.0, u_value=0.4)
    house.connect_rooms(bedroom_b, attic, area=8.0, u_value=0.4)
    house.connect_rooms(office, attic, area=7.0, u_value=0.4)

    return house


def build_controllers(house: House) -> list:
    controllers = {
        "Living room": hysteresis_controller(setpoint=21.0, power=2500.0),
        "Bedroom A": hysteresis_controller(setpoint=19.0, power=1000.0),
        "Bedroom B": hysteresis_controller(setpoint=19.0, power=900.0),
        "Office": schedule_thermostat(setpoint=20.0, power=1000.0, on_hours=7, off_hours=19),
        "Bathroom": hysteresis_controller(setpoint=23.0, power=1500.0),
        "Attic room": lambda temperature, time: 0.0,
    }
    return [controllers[room.name] for room in house.rooms]


def main() -> None:
    house = build_house()
    controllers = build_controllers(house)

    outside = sinusoidal_daily_profile(
        mean_temperature=4.0, amplitude=5.0, n_steps=N_STEPS, time_step=TIME_STEP
    )
    result = simulate(house, outside, heating_controllers=controllers, time_step=TIME_STEP)

    print(f"{house.name}: {len(house.rooms)} rooms, {len(house.interior_walls)} interior couplings")
    for room_index, name in enumerate(result.room_names):
        series = result.temperatures[room_index]
        energy = result.heating_powers[room_index].sum() * TIME_STEP / 3.6e6  # kWh
        print(
            f"{name}: mean {series.mean():5.1f} degC, min {series.min():5.1f}, "
            f"max {series.max():5.1f}, heating {energy:6.1f} kWh over 3 days"
        )

    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; skipping plot (pip install .[plot])")
        return

    fig, (temp_axes, power_axes) = plt.subplots(2, 1, sharex=True, figsize=(11, 8))
    plot_temperatures(result, axes=temp_axes)
    plot_heating_powers(result, axes=power_axes)
    fig.tight_layout()
    fig.savefig("my_house.png", dpi=150)
    print("Plot saved to my_house.png")


if __name__ == "__main__":
    main()
