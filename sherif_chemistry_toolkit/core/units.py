"""Lightweight dimensional analysis and unit conversion (zero external dependencies)."""
from __future__ import annotations

import math
import re
from typing import Mapping


class UnitError(ValueError):
    """Raised when a unit is unknown or incompatible with the target dimension."""


# Linear conversion factors to the canonical SI/reference unit of each dimension.
_LINEAR_UNITS: dict[str, tuple[str, float]] = {
    # Pressure -> Pa
    "pa": ("pressure", 1.0),
    "kpa": ("pressure", 1_000.0),
    "mpa": ("pressure", 1_000_000.0),
    "bar": ("pressure", 100_000.0),
    "mbar": ("pressure", 100.0),
    "atm": ("pressure", 101_325.0),
    "psi": ("pressure", 6_894.757293168),
    "mmhg": ("pressure", 133.322387415),
    "torr": ("pressure", 133.322368421),
    # Volume -> L
    "l": ("volume", 1.0),
    "ml": ("volume", 0.001),
    "cm3": ("volume", 0.001),
    "m3": ("volume", 1_000.0),
    "ul": ("volume", 1e-6),
    # Mass -> kg
    "kg": ("mass", 1.0),
    "g": ("mass", 0.001),
    "mg": ("mass", 1e-6),
    "ug": ("mass", 1e-9),
    "lb": ("mass", 0.45359237),
    # Energy -> J
    "j": ("energy", 1.0),
    "kj": ("energy", 1_000.0),
    "mj": ("energy", 1_000_000.0),
    "cal": ("energy", 4.184),
    "kcal": ("energy", 4_184.0),
    # Amount -> mol
    "mol": ("amount", 1.0),
    "mmol": ("amount", 0.001),
    "umol": ("amount", 1e-6),
    # Molar concentration -> mol/L
    "mol/l": ("concentration", 1.0),
    "m": ("concentration", 1.0),
    "mmol/l": ("concentration", 0.001),
    "mm": ("concentration", 0.001),
    "umol/l": ("concentration", 1e-6),
    "um": ("concentration", 1e-6),
    # Time -> s
    "s": ("time", 1.0),
    "sec": ("time", 1.0),
    "min": ("time", 60.0),
    "h": ("time", 3_600.0),
    "hr": ("time", 3_600.0),
}

_UNIT_ALIASES: Mapping[str, str] = {
    "°c": "c",
    "degc": "c",
    "celsius": "c",
    "°f": "f",
    "degf": "f",
    "fahrenheit": "f",
    "kelvin": "k",
    "k": "k",
    "liter": "l",
    "liters": "l",
    "litre": "l",
    "milliliter": "ml",
    "cm^3": "cm3",
    "m^3": "m3",
    "µl": "ul",
    "µg": "ug",
    "µmol": "umol",
    "µmol/l": "umol/l",
    "µm": "um",
}


def _normalize(unit: str) -> str:
    raw = unit.strip().replace(" ", "").lower()
    return _UNIT_ALIASES.get(raw, raw)


def list_units(dimension: str | None = None) -> dict[str, list[str]]:
    """List supported units grouped by physical dimension."""
    grouped: dict[str, list[str]] = {
        "temperature": ["K", "C", "F"],
    }
    for unit_name, (dim, _factor) in _LINEAR_UNITS.items():
        grouped.setdefault(dim, []).append(unit_name)
    if dimension is not None:
        key = dimension.strip().lower()
        if key not in grouped:
            raise UnitError(f"Unknown dimension: {dimension!r}")
        return {key: grouped[key]}
    return grouped


def _convert_temperature(value: float, src: str, dst: str) -> float:
    if src == "k":
        kelvin = value
    elif src == "c":
        kelvin = value + 273.15
    elif src == "f":
        kelvin = (value - 32.0) * 5.0 / 9.0 + 273.15
    else:
        raise UnitError(f"Unsupported temperature unit: {src!r}")

    if kelvin < 0:
        raise UnitError("Temperature cannot be below absolute zero (0 K).")

    if dst == "k":
        return kelvin
    if dst == "c":
        return kelvin - 273.15
    if dst == "f":
        return (kelvin - 273.15) * 9.0 / 5.0 + 32.0
    raise UnitError(f"Unsupported temperature unit: {dst!r}")


def convert_unit(value: float, from_unit: str, to_unit: str) -> float:
    """Convert a finite numeric value between compatible scientific units."""
    if not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise UnitError("Value must be a finite number.")
    numeric = float(value)
    src = _normalize(from_unit)
    dst = _normalize(to_unit)

    if src in {"k", "c", "f"} or dst in {"k", "c", "f"}:
        if src not in {"k", "c", "f"} or dst not in {"k", "c", "f"}:
            raise UnitError(f"Incompatible dimensions: cannot convert '{from_unit}' to '{to_unit}'.")
        return _convert_temperature(numeric, src, dst)

    if src not in _LINEAR_UNITS:
        raise UnitError(f"Unknown unit: {from_unit!r}")
    if dst not in _LINEAR_UNITS:
        raise UnitError(f"Unknown unit: {to_unit!r}")

    src_dim, src_factor = _LINEAR_UNITS[src]
    dst_dim, dst_factor = _LINEAR_UNITS[dst]
    if src_dim != dst_dim:
        raise UnitError(
            f"Incompatible dimensions: cannot convert {src_dim} ('{from_unit}') to {dst_dim} ('{to_unit}')."
        )
    return numeric * src_factor / dst_factor


def parse_quantity(text: str, target_unit: str | None = None) -> tuple[float, str]:
    """Parse strings like '2.5 atm' or '25 °C', optionally converting to target_unit."""
    match = re.fullmatch(
        r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([A-Za-z°µ/%^0-9-]+)?\s*",
        text,
    )
    if not match:
        raise UnitError(f"Could not parse quantity: {text!r}")
    value = float(match.group(1))
    unit = match.group(2) or ""
    if not math.isfinite(value):
        raise UnitError("Quantity value must be finite.")
    if target_unit is not None:
        if not unit:
            raise UnitError(f"Unit is required to convert {text!r} to '{target_unit}'.")
        return convert_unit(value, unit, target_unit), target_unit
    return value, unit
