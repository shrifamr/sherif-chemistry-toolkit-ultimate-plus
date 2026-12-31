"""Source compatibility layer for the chemistry engine.

When the preserved Python 3.13 bytecode (.pyc) is available and matches the
running interpreter, extra legacy helpers are loaded from it while formula
parsing, molar-mass calculation, and periodic metadata use sourced code.
On any other Python version or OS (or if .pyc is removed), all core functions
fall back seamlessly to pure-Python SymPy implementations in ``core.legacy_replacements``.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import math
import sys
from pathlib import Path

from .core.legacy_replacements import (
    analyze_redox as _py_analyze_redox,
    balance_equation as _py_balance_equation,
    calc_concentration_cell as _py_calc_concentration_cell,
    calc_nernst as _py_calc_nernst,
    calc_standard_cell as _py_calc_standard_cell,
    species_element_counts as _py_species_element_counts,
)
from .formula_parser import FormulaError as StrictFormulaError
from .formula_parser import parse_formula_counts as _strict_parse_formula_counts
from .periodic_table_data import ATOMIC_MASSES, PERIODIC_TABLE_DATA


def _load_legacy_module():
    module_name = "sherif_chemistry_toolkit._legacy_chemistry_core"
    if module_name in sys.modules:
        return sys.modules[module_name]
    legacy_path = Path(__file__).resolve().with_name("chemistry_core.pyc")
    if not legacy_path.is_file():
        return None
    loader = importlib.machinery.SourcelessFileLoader(module_name, str(legacy_path))
    spec = importlib.util.spec_from_loader(module_name, loader)
    if spec is None:
        return None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        loader.exec_module(module)
    except ImportError:
        sys.modules.pop(module_name, None)
        return None
    return module


_legacy = _load_legacy_module()
_LegacyFormulaError = getattr(_legacy, "FormulaError", ValueError) if _legacy is not None else ValueError
_original_periodic_element_details = (
    _legacy.periodic_element_details if _legacy is not None else None
)


_formula_bases = (ValueError,) if _LegacyFormulaError is ValueError else (_LegacyFormulaError, ValueError)


class FormulaError(*_formula_bases):
    """Formula validation error compatible with both legacy handlers and ValueError."""


def parse_formula_counts(formula: str) -> dict[str, int]:
    """Parse a neutral formula with strict element, group, subscript, and hydrate checks."""
    try:
        return _strict_parse_formula_counts(formula)
    except StrictFormulaError as error:
        raise FormulaError(str(error)) from error


def molar_mass(species: str) -> float:
    """Calculate molar mass only when all elements have CIAAW standard weights."""
    counts = parse_formula_counts(species)
    representative = [
        symbol for symbol in counts
        if PERIODIC_TABLE_DATA[symbol]["atomic_weight_kind"] == "representative_mass_number"
    ]
    if representative:
        symbols = ", ".join(sorted(representative))
        raise FormulaError(
            f"No standard atomic weight is assigned for {symbols}. "
            "Select an isotope-specific mass before using this legacy molar-mass calculation."
        )
    total = math.fsum(ATOMIC_MASSES[symbol] * count for symbol, count in counts.items())
    if not math.isfinite(total) or total <= 0:
        raise FormulaError("Formula must produce a finite positive molar mass.")
    return total


def periodic_element_details(symbol: str) -> dict | None:
    """Return element details with current, explicit atomic-weight metadata."""
    if _original_periodic_element_details is not None:
        details = _original_periodic_element_details(symbol)
        if not details:
            return details
    else:
        key = str(symbol).strip()
        row = PERIODIC_TABLE_DATA.get(key)
        if row is None:
            return None
        return dict(row)
    key = str(details.get("symbol", symbol)).strip()
    row = PERIODIC_TABLE_DATA.get(key)
    if row is not None:
        for field in (
            "standard_atomic_weight",
            "atomic_weight_uncertainty",
            "atomic_weight_kind",
            "atomic_weight_label",
            "atomic_weight_range",
            "atomic_mass_source_url",
        ):
            details[field] = row[field]
    return details


if _legacy is not None:
    _legacy.FormulaError = FormulaError
    _legacy.parse_formula_counts = parse_formula_counts
    _legacy.molar_mass = molar_mass
    _legacy.periodic_element_details = periodic_element_details
    _legacy.ATOMIC_MASSES = dict(ATOMIC_MASSES)
    _legacy.PERIODIC_TABLE_DATA = PERIODIC_TABLE_DATA
    _legacy.PERIODIC_TABLE_REFERENCE = PERIODIC_TABLE_DATA

    globals().update({
        name: value
        for name, value in vars(_legacy).items()
        if not name.startswith("__")
        and name not in {"parse_formula_counts", "molar_mass", "periodic_element_details", "FormulaError"}
    })
else:
    # Pure-Python cross-platform fallback (no .pyc required).
    balance_equation = _py_balance_equation
    calc_standard_cell = _py_calc_standard_cell
    calc_nernst = _py_calc_nernst
    calc_concentration_cell = _py_calc_concentration_cell
    species_element_counts = _py_species_element_counts
    analyze_redox = _py_analyze_redox
    PERIODIC_TABLE_REFERENCE = PERIODIC_TABLE_DATA

__all__ = [name for name in globals() if not name.startswith("_")]
