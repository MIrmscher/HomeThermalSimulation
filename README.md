# HomeThermalSimulation

Time-dependent temperature simulation of individual rooms in a house, driven by
basic parameters: floor area, ceiling height, insulation (U-values), outside
temperature, and heating power per room.

## Model

Each room is a single lumped thermal mass (air plus a furniture factor). The
energy balance of room *i* is:

```
C_i * dT_i/dt = P_i  -  UA_ext,i * (T_i - T_out)  -  sum_j UA_int,ij * (T_i - T_j)
```

- `C_i` — effective heat capacity, scaled from the room air volume
  (`floor_area * ceiling_height`) by a furniture factor.
- `UA_ext,i` — conductance to the outside: opaque wall area x U-value, window
  area x window U-value, plus a ventilation term from the air change rate.
- `UA_int,ij` — conductance of interior walls shared with adjacent rooms, so
  heat flows between rooms.
- `P_i` — heating power applied to the room, from a constant value, a
  thermostat with hysteresis, or a daily schedule.
- Outside temperature is a per-step input series (constant or sinusoidal daily
  profile).

The system is integrated with an explicit forward Euler scheme; with the
default one-minute time step it is stable for realistic room parameters.

## Layout

```
homethermal/
  models.py      Room, InteriorWall, House data models and derived physics
  simulation.py  forward-Euler solver and SimulationResult time series
  weather.py     outside temperature profiles (constant, step, daily sinusoid)
  heating.py     heating power controllers (constant, hysteresis, schedule,
                 scheduled thermostat)
  config.py      JSON configuration loader
  plot.py        matplotlib plotting of temperatures and heating power
examples/
  two_room_house.py  three-day simulation of a two-room house with plot
  step_change.py     step change in outside temperature with relaxation plot
  my_house.py        three-storey house driven by my_house.json
  my_house.json      house definition: rooms, walls, heating, weather
tests/          pytest suite
```

## Usage

```python
from homethermal import House, Room, simulate, constant_profile, hysteresis_controller
import numpy as np

house = House()
living_room = house.add_room(Room(
    name="Living room", floor_area=30.0, ceiling_height=2.5,
    u_value=0.4, external_wall_area=35.0, initial_temperature=20.0,
))
bedroom = house.add_room(Room(
    name="Bedroom", floor_area=18.0, ceiling_height=2.5,
    u_value=0.4, external_wall_area=25.0, initial_temperature=18.0,
))
house.connect_rooms(living_room, bedroom, area=10.0)

outside = constant_profile(3.0, n_steps=1440)  # one day at 60 s steps
controllers = [
    hysteresis_controller(setpoint=21.0, power=2500.0),
    hysteresis_controller(setpoint=19.0, power=1200.0),
]

result = simulate(house, outside, heating_controllers=controllers)
print(result.temperatures_of("Living room")[-1])
```

Outside-temperature profiles include a step change of a defined magnitude:

```python
from homethermal import step_profile

outside = step_profile(
    initial_temperature=10.0,
    final_temperature=-5.0,
    n_steps=2880,
    step_time=6 * 3600.0,
    time_step=60.0,
)
```

Results can be plotted per room (matplotlib is the optional `plot` extra):

```python
from homethermal.plot import plot_temperatures

plot_temperatures(result)
```

## Configuring a house in JSON

Whole houses can be described in a JSON file and loaded without writing
code — see `examples/my_house.json` for a complete three-storey house:

```python
from homethermal.config import load_configuration

configuration = load_configuration("examples/my_house.json")
result = configuration.run()
```

The file has four sections:

- `house` — room list (`name`, `floor_area`, `ceiling_height`, `u_value`,
  `external_wall_area`, optional `window_area`, `window_u_value`,
  `air_change_rate`, `initial_temperature`) and `interior_walls`
  (`between` two room names, `area`, `u_value`; a wall without `area`
  uses the floor area of the second room, which fits floor/ceiling slabs
  between storeys).
- `heating` — per-room controllers with a `type` of `constant`,
  `hysteresis`, `schedule_power`, `schedule_thermostat` or `none`, plus
  their parameters (`setpoint`, `power`, `on_hours`, `off_hours`, ...).
- `weather` — `constant`, `step` or `sinusoidal_daily` outside
  temperature with its parameters.
- `simulation` — `time_step` (s), `duration` (s), optional
  `record_interval` (s).

## Development

```bash
pip install -e .[dev,plot]
pytest
python examples/two_room_house.py
```
