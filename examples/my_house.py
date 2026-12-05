"""Example: full house simulation driven by a JSON configuration.

The house — ground-floor living room, first floor with bedroom A, bedroom
B, office, and bathroom, second-floor attic room — is defined in
``my_house.json`` next to this script. Run with:
python examples/my_house.py
Requires matplotlib for the plot (install with the ``plot`` extra).
"""

import os
import sys

sys.path.insert(0, ".")

from homethermal.config import load_configuration
from homethermal.plot import plot_heating_powers, plot_temperatures

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "my_house.json")


def main() -> None:
    configuration = load_configuration(CONFIG_PATH)
    result = configuration.run()

    house = configuration.house
    print(f"{house.name}: {len(house.rooms)} rooms, {len(house.interior_walls)} interior couplings")
    for room_index, name in enumerate(result.room_names):
        series = result.temperatures[room_index]
        energy = result.heating_powers[room_index].sum() * configuration.time_step / 3.6e6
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
