"""Pure-Python scientific core for Sherif Chemistry Toolkit (zero GUI dependencies)."""
from __future__ import annotations

from .calculators import CalculationResult, calculate, calculate_text
from .lab_notebook import ExperimentRecord, LabNotebook
from .nonideal import (
    COMMON_GAS_CONSTANTS,
    GrubbsResult,
    RealGasParameters,
    debye_huckel_gamma,
    grubbs_outlier_test,
    ionic_strength,
    peng_robinson_pressure,
    van_der_waals_pressure,
)
from .plugins import CalculatorPlugin, PluginRegistry, load_plugins_from_directory
from .simulators import (
    PVIsotherm,
    TitrationCurve,
    export_series_csv,
    save_pv_plot_png,
    save_titration_plot_png,
    simulate_pv_isotherm,
    simulate_titration_curve,
)
from .specialties_data import SPECIALTIES
from .uncertainty import (
    UncertaintyResult,
    format_with_uncertainty,
    monte_carlo_propagate,
    propagate_uncertainty,
)
from .units import UnitError, convert_unit, list_units, parse_quantity

__all__ = [
    "COMMON_GAS_CONSTANTS",
    "SPECIALTIES",
    "CalculationResult",
    "CalculatorPlugin",
    "ExperimentRecord",
    "GrubbsResult",
    "LabNotebook",
    "PVIsotherm",
    "PluginRegistry",
    "RealGasParameters",
    "TitrationCurve",
    "UncertaintyResult",
    "UnitError",
    "calculate",
    "calculate_text",
    "convert_unit",
    "debye_huckel_gamma",
    "export_series_csv",
    "format_with_uncertainty",
    "grubbs_outlier_test",
    "ionic_strength",
    "list_units",
    "load_plugins_from_directory",
    "monte_carlo_propagate",
    "parse_quantity",
    "peng_robinson_pressure",
    "propagate_uncertainty",
    "save_pv_plot_png",
    "save_titration_plot_png",
    "simulate_pv_isotherm",
    "simulate_titration_curve",
    "van_der_waals_pressure",
]
