"""Example: step change in outside temperature.

The outside temperature jumps from +10 degC to -5 degC after six hours and
the room temperatures are plotted as they relax towards the new conditions.
Run with: python examples/step_change.py
Requires matplotlib (install with the ``plot`` extra).
"""

import sys

sys.path.insert(0, ".")

import matplotlib.pyplot as plt

from homethermal.models import House, Room
from homethermal.plot import plot_heating_powers, plot_temperatures
from homethermal.simulation import simulate
from homethermal.weather import step_profile

TIME_STEP = 60.0
N_STEPS = 48 * 60  # two days at one-minute resolution
STEP_TIME = 6 * 3600.0
STEP_MAGNITUDE = -15.0  # degC, from +10 to -5

house = House(name="Step-change house")

living_room = house.add_room(Room(
    name="Living room",
    floor_area=30.0,
    ceiling_height=2.5,
    u_value=0.4,
    external_wall_area=35.0,
    window_area=6.0,
    initial_temperature=20.0,
))
bedroom = house.add_room(Room(
    name="Bedroom",
    floor_area=18.0,
    ceiling_height=2.5,
    u_value=0.4,
    external_wall_area=25.0,
    window_area=3.0,
    initial_temperature=20.0,
))
house.connect_rooms(living_room, bedroom, area=10.0, u_value=1.5)

outside = step_profile(
    initial_temperature=10.0,
    final_temperature=10.0 + STEP_MAGNITUDE,
    n_steps=N_STEPS,
    step_time=STEP_TIME,
    time_step=TIME_STEP,
)

result = simulate(house, outside, heating_powers=0.0, time_step=TIME_STEP)

for room_index, name in enumerate(result.room_names):
    series = result.temperatures[room_index]
    print(f"{name}: {series[0]:.1f} degC before step, {series[-1]:.1f} degC at the end")

fig, (temp_axes, power_axes) = plt.subplots(2, 1, sharex=True, figsize=(10, 7))
plot_temperatures(result, axes=temp_axes)
temp_axes.axvline(STEP_TIME / 3600.0, color="tab:red", linestyle=":", label="Step")
temp_axes.legend()
plot_heating_powers(result, axes=power_axes)
fig.tight_layout()
fig.savefig("step_change.png", dpi=150)
print("Plot saved to step_change.png")
