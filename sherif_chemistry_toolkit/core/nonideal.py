"""Non-ideal gas equations of state, electrolyte activity, and Grubbs' outlier test."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

R_L_ATM = 0.082057366080960  # L·atm/(mol·K)
R_J_MOL_K = 8.314462618


@dataclass(frozen=True)
class RealGasParameters:
    formula: str
    vdw_a: float  # L²·atm/mol²
    vdw_b: float  # L/mol
    tc_k: float   # Critical temperature (K)
    pc_atm: float # Critical pressure (atm)
    omega: float  # Pitzer acentric factor


# Standard textbook critical & van der Waals constants (for educational/engineering estimates).
COMMON_GAS_CONSTANTS: dict[str, RealGasParameters] = {
    "CO2": RealGasParameters("CO2", 3.592, 0.04267, 304.13, 72.77, 0.2239),
    "CH4": RealGasParameters("CH4", 2.253, 0.04278, 190.56, 45.39, 0.0114),
    "N2": RealGasParameters("N2", 1.390, 0.03913, 126.19, 33.52, 0.0372),
    "O2": RealGasParameters("O2", 1.360, 0.03183, 154.58, 49.77, 0.0222),
    "H2": RealGasParameters("H2", 0.2444, 0.02661, 33.15, 12.79, -0.219),
    "NH3": RealGasParameters("NH3", 4.170, 0.03707, 405.5, 111.8, 0.256),
    "H2O": RealGasParameters("H2O", 5.464, 0.03049, 647.10, 217.75, 0.3443),
}


def van_der_waals_pressure(
    n: float,
    temperature_k: float,
    volume_l: float,
    a: float,
    b: float,
) -> float:
    """Compute pressure (atm) using the van der Waals real-gas equation."""
    if min(n, temperature_k, volume_l) <= 0:
        raise ValueError("n, temperature, and volume must be positive.")
    if a < 0 or b < 0:
        raise ValueError("van der Waals constants a and b must be non-negative.")
    effective_volume = volume_l - n * b
    if effective_volume <= 0:
        raise ValueError("Container volume must exceed excluded molecular volume (n·b).")
    return (n * R_L_ATM * temperature_k) / effective_volume - a * (n / volume_l) ** 2


def peng_robinson_pressure(
    n: float,
    temperature_k: float,
    volume_l: float,
    tc_k: float,
    pc_atm: float,
    omega: float,
) -> float:
    """Compute pressure (atm) using the Peng–Robinson cubic equation of state."""
    if min(n, temperature_k, volume_l, tc_k, pc_atm) <= 0:
        raise ValueError("n, T, V, Tc, and Pc must all be positive.")
    vm = volume_l / n
    a_c = 0.45724 * (R_L_ATM ** 2) * (tc_k ** 2) / pc_atm
    b = 0.07780 * R_L_ATM * tc_k / pc_atm
    if vm <= b:
        raise ValueError("Molar volume must exceed Peng–Robinson covolume b.")
    kappa = 0.37464 + 1.54226 * omega - 0.26992 * (omega ** 2)
    alpha = (1.0 + kappa * (1.0 - math.sqrt(temperature_k / tc_k))) ** 2
    denom = vm * vm + 2.0 * b * vm - b * b
    return (R_L_ATM * temperature_k) / (vm - b) - (a_c * alpha) / denom


def ionic_strength(ions: Sequence[tuple[float, int]]) -> float:
    """Compute ionic strength I = 0.5 * sum(c_i * z_i^2) in mol/L."""
    if not ions:
        raise ValueError("Provide at least one (concentration, charge) pair.")
    total = 0.0
    for conc, charge in ions:
        if conc < 0 or not math.isfinite(conc):
            raise ValueError("Ion concentration must be a finite non-negative number.")
        if not isinstance(charge, int) or charge == 0:
            raise ValueError("Ion charge must be a non-zero integer.")
        total += conc * (charge ** 2)
    return 0.5 * total


def debye_huckel_gamma(
    ionic_str: float,
    z_plus: int,
    z_minus: int,
    *,
    extended: bool = False,
    ion_size_nm: float = 0.4,
) -> float:
    """Mean ionic activity coefficient γ± in water at 25 °C (Debye–Hückel).

    Limiting law is valid only for dilute solutions (I ≲ 0.01 mol/L).
    Extended form uses B = 3.28 nm⁻¹·(L/mol)^½ up to I ≈ 0.1 mol/L.
    """
    if ionic_str < 0 or not math.isfinite(ionic_str):
        raise ValueError("Ionic strength must be finite and non-negative.")
    if z_plus <= 0 or z_minus >= 0:
        raise ValueError("Use positive cation charge (z_plus > 0) and negative anion charge (z_minus < 0).")
    a_const = 0.509
    sqrt_i = math.sqrt(ionic_str)
    if extended:
        if ion_size_nm <= 0:
            raise ValueError("ion_size_nm must be positive.")
        log_gamma = -a_const * abs(z_plus * z_minus) * sqrt_i / (1.0 + 3.28 * ion_size_nm * sqrt_i)
    else:
        log_gamma = -a_const * abs(z_plus * z_minus) * sqrt_i
    return 10.0 ** log_gamma


@dataclass(frozen=True)
class GrubbsResult:
    suspect_value: float
    suspect_index: int
    g_statistic: float
    g_critical: float
    is_outlier: bool
    alpha: float
    mean: float
    std_dev: float


# Two-sided Grubbs critical values for alpha = 0.05 (n = 3..20).
_GRUBBS_CRITICAL_005: dict[int, float] = {
    3: 1.153, 4: 1.463, 5: 1.672, 6: 1.822, 7: 1.938, 8: 2.032,
    9: 2.110, 10: 2.176, 11: 2.234, 12: 2.285, 13: 2.331, 14: 2.371,
    15: 2.409, 16: 2.443, 17: 2.475, 18: 2.504, 19: 2.532, 20: 2.557,
}


def grubbs_outlier_test(data: Sequence[float], alpha: float = 0.05) -> GrubbsResult:
    """Two-sided Grubbs' test for a single outlier in replicate measurements."""
    if alpha != 0.05:
        raise ValueError("Built-in critical table currently supports alpha=0.05.")
    n = len(data)
    if n < 3:
        raise ValueError("Grubbs' test requires at least 3 measurements.")
    if n > 20:
        raise ValueError("Built-in Grubbs' table supports n from 3 to 20.")
    values = [float(x) for x in data]
    if not all(math.isfinite(x) for x in values):
        raise ValueError("All measurements must be finite numbers.")
    mean = math.fsum(values) / n
    sd = math.sqrt(math.fsum((x - mean) ** 2 for x in values) / (n - 1))
    if sd == 0:
        return GrubbsResult(values[0], 0, 0.0, _GRUBBS_CRITICAL_005[n], False, alpha, mean, 0.0)
    suspect_index = max(range(n), key=lambda i: abs(values[i] - mean))
    g_stat = abs(values[suspect_index] - mean) / sd
    g_crit = _GRUBBS_CRITICAL_005[n]
    return GrubbsResult(
        suspect_value=values[suspect_index],
        suspect_index=suspect_index,
        g_statistic=g_stat,
        g_critical=g_crit,
        is_outlier=g_stat > g_crit,
        alpha=alpha,
        mean=mean,
        std_dev=sd,
    )
