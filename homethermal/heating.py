"""Heating power models applied per room."""

from __future__ import annotations


def constant_power(power: float) -> callable:
    """A heater that always delivers the same power, independent of state."""

    def controller(temperature: float, time: float) -> float:
        return power

    return controller


def hysteresis_controller(
    setpoint: float,
    power: float,
    hysteresis: float = 0.5,
    initial_on: bool = True,
) -> callable:
    """A simple thermostat.

    Full power is applied while the temperature is below ``setpoint``;
    the heater switches off above ``setpoint`` and back on once the
    temperature drops below ``setpoint - hysteresis``.
    """
    on = initial_on

    def controller(temperature: float, time: float) -> float:
        nonlocal on
        if on and temperature >= setpoint:
            on = False
        elif not on and temperature <= setpoint - hysteresis:
            on = True
        return power if on else 0.0

    return controller


def schedule_power(max_power: float, on_hours, off_hours) -> callable:
    """A time-schedule heater.

    ``on_hours`` and ``off_hours`` are the (exclusive) hour marks between
    which heating is on each day, e.g. ``schedule_power(1000, 6, 22)``.
    """
    on_hours = float(on_hours) % 24.0
    off_hours = float(off_hours) % 24.0

    def controller(temperature: float, time: float) -> float:
        hour = (time / 3600.0) % 24.0
        if on_hours < off_hours:
            is_on = on_hours <= hour < off_hours
        else:
            is_on = hour >= on_hours or hour < off_hours
        return max_power if is_on else 0.0

    return controller


def schedule_thermostat(
    setpoint: float,
    power: float,
    on_hours: float,
    off_hours: float,
    hysteresis: float = 0.5,
) -> callable:
    """A thermostat that only operates during a daily time window.

    Outside ``on_hours``..``off_hours`` the heater is off; inside the
    window it cycles with hysteresis around ``setpoint``.
    """
    on_hours = float(on_hours) % 24.0
    off_hours = float(off_hours) % 24.0
    on = False

    def controller(temperature: float, time: float) -> float:
        nonlocal on
        hour = (time / 3600.0) % 24.0
        if on_hours < off_hours:
            within = on_hours <= hour < off_hours
        else:
            within = hour >= on_hours or hour < off_hours
        if not within:
            on = False
            return 0.0
        if on and temperature >= setpoint:
            on = False
        elif not on and temperature <= setpoint - hysteresis:
            on = True
        return power if on else 0.0

    return controller
