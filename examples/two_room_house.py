"""Example: two-room house over three winter days.

Run with: python examples/two_room_house.py
Requires matplotlib (install with the ``plot`` extra).
"""

import sys

sys.path.insert(0, ".")

from homethermal.heating import hysteresis_controller
from homethermal.models import House, Room
from homethermal.simulation import simulate
from homethermal.weather import sinusoidal_daily_profile
TIME_STEP = 60.0
N_STEPS = 3 * 24 * 60  # three days at one-minute resolution

house = House(name="Winter house")

living_room = Room(
    name="Living room",
    floor_area=30.0,
    ceiling_height=2.5,
    u_value=0.4,
    external_wall_area=35.0,
    window_area=6.0,
    initial_temperature=20.0,
)
bedroom = Room(
    name="Bedroom",
    floor_area=18.0,
    ceiling_height=2.5,
    u_value=0.4,
    external_wall_area=25.0,
    window_area=3.0,
    initial_temperature=18.0,
)
house.add_room(living_room)
house.add_room(bedroom)
house.connect_rooms(living_room, bedroom, area=10.0, u_value=1.5)

outside = sinusoidal_daily_profile(
    mean_temperature=3.0, amplitude=5.0, n_steps=N_STEPS, time_step=TIME_STEP
)

controllers = [
    hysteresis_controller(setpoint=21.0, power=2500.0),
    hysteresis_controller(setpoint=19.0, power=1200.0),
]

result = simulate(
    house, outside, heating_controllers=controllers, time_step=TIME_STEP
)

for room_index, name in enumerate(result.room_names):
    series = result.temperatures[room_index]
    print(f"{name}: start {series[0]:.1f} degC, end {series[-1]:.1f} degC, "
          f"min {series.min():.1f}, max {series.max():.1f}")

try:
    import matplotlib.pyplot as plt
except ImportError:
    print("matplotlib not installed; skipping plot (pip install .[plot])")
    sys.exit(0)

hours = result.times / 3600.0
fig, axes = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
for room_index, name in enumerate(result.room_names):
    axes[0].plot(hours, result.temperatures[room_index], label=name)
axes[0].plot(hours, result.outside_temperatures, label="Outside", linestyle="--")
axes[0].set_ylabel("Temperature (degC)")
axes[0].legend()
axes[0].grid(True)
for room_index, name in enumerate(result.room_names):
    axes[1].plot(hours, result.heating_powers[room_index] / 1000.0, label=name)
axes[1].set_ylabel("Heating power (kW)")
axes[1].set_xlabel("Time (h)")
axes[1].legend()
axes[1].grid(True)
fig.tight_layout()
fig.savefig("two_room_house.png", dpi=150)
print("Plot saved to two_room_house.png")
