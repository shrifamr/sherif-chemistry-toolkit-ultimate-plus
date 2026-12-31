"""Deterministic chemistry simulators and headless matplotlib plot exporters."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from .nonideal import COMMON_GAS_CONSTANTS, R_L_ATM, peng_robinson_pressure, van_der_waals_pressure

KW = 1.0e-14


@dataclass(frozen=True)
class TitrationCurve:
    volumes_ml: list[float]
    ph_values: list[float]
    equivalence_volume_ml: float
    equivalence_ph: float
    half_equivalence_ml: float | None
    label: str


@dataclass(frozen=True)
class PVIsotherm:
    gas: str
    temperature_k: float
    n_moles: float
    volumes_l: list[float]
    ideal_atm: list[float]
    vdw_atm: list[float]
    pr_atm: list[float]


def _strong_acid_strong_base_ph(c_acid: float, v_acid_ml: float, c_base: float, v_base_ml: float) -> float:
    total_l = (v_acid_ml + v_base_ml) / 1000.0
    n_h = c_acid * (v_acid_ml / 1000.0)
    n_oh = c_base * (v_base_ml / 1000.0)
    net = (n_h - n_oh) / total_l
    if net > 0:
        h_conc = (net + math.sqrt(net * net + 4.0 * KW)) / 2.0
    elif net < 0:
        excess_oh = -net
        oh_conc = (excess_oh + math.sqrt(excess_oh * excess_oh + 4.0 * KW)) / 2.0
        h_conc = KW / oh_conc
    else:
        h_conc = math.sqrt(KW)
    return -math.log10(h_conc)


def _weak_acid_strong_base_ph(
    c_acid: float,
    v_acid_ml: float,
    c_base: float,
    v_base_ml: float,
    pka: float,
) -> float:
    """Exact charge-balance cubic solve (via bisection on pH in [0, 14]) for weak acid + strong base."""
    ka = 10.0 ** (-pka)
    total_l = (v_acid_ml + v_base_ml) / 1000.0
    ca = c_acid * (v_acid_ml / 1000.0) / total_l
    cb = c_base * (v_base_ml / 1000.0) / total_l

    def charge_balance(h: float) -> float:
        # [H+] + [Na+] - [OH-] - [A-] = 0
        a_minus = ca * ka / (h + ka)
        return h + cb - (KW / h) - a_minus

    lo, hi = 0.0, 14.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        h_mid = 10.0 ** (-mid)
        if charge_balance(h_mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def simulate_titration_curve(
    c_acid: float,
    v_acid_ml: float,
    c_base: float,
    *,
    pka: float | None = None,
    max_volume_ml: float | None = None,
    points: int = 121,
) -> TitrationCurve:
    """Simulate an acid–base titration curve at 25 °C (strong or weak monoprotic acid)."""
    if min(c_acid, v_acid_ml, c_base) <= 0:
        raise ValueError("Concentrations and initial acid volume must be positive.")
    if points < 5 or points > 2000:
        raise ValueError("points must be between 5 and 2000.")
    eq_vol = (c_acid * v_acid_ml) / c_base
    v_max = max_volume_ml if max_volume_ml is not None else eq_vol * 2.0
    if v_max <= 0:
        raise ValueError("max_volume_ml must be positive.")

    volumes = [v_max * i / (points - 1) for i in range(points)]
    if pka is None:
        ph_vals = [_strong_acid_strong_base_ph(c_acid, v_acid_ml, c_base, v) for v in volumes]
        eq_ph = _strong_acid_strong_base_ph(c_acid, v_acid_ml, c_base, eq_vol)
        half_eq = None
        label = "Strong acid / Strong base"
    else:
        ph_vals = [_weak_acid_strong_base_ph(c_acid, v_acid_ml, c_base, v, pka) for v in volumes]
        eq_ph = _weak_acid_strong_base_ph(c_acid, v_acid_ml, c_base, eq_vol, pka)
        half_eq = 0.5 * eq_vol
        label = f"Weak acid (pKa={pka:g}) / Strong base"

    return TitrationCurve(
        volumes_ml=volumes,
        ph_values=ph_vals,
        equivalence_volume_ml=eq_vol,
        equivalence_ph=eq_ph,
        half_equivalence_ml=half_eq,
        label=label,
    )


def simulate_pv_isotherm(
    gas: str,
    temperature_k: float,
    *,
    n_moles: float = 1.0,
    v_min_l: float = 0.2,
    v_max_l: float = 2.0,
    points: int = 80,
) -> PVIsotherm:
    """Compare Ideal, van der Waals, and Peng–Robinson P–V isotherms for a common gas."""
    key = gas.strip().upper()
    if key not in COMMON_GAS_CONSTANTS:
        raise ValueError(f"Unsupported gas {gas!r}. Choose from: {', '.join(sorted(COMMON_GAS_CONSTANTS))}.")
    if min(temperature_k, n_moles, v_min_l, v_max_l) <= 0 or v_max_l <= v_min_l:
        raise ValueError("Require T, n, V_min > 0 and V_max > V_min.")
    if points < 5 or points > 1000:
        raise ValueError("points must be between 5 and 1000.")

    params = COMMON_GAS_CONSTANTS[key]
    min_allowed_v = max(n_moles * params.vdw_b * 1.15, n_moles * 0.07780 * R_L_ATM * params.tc_k / params.pc_atm * 1.15)
    start_v = max(v_min_l, min_allowed_v)
    if v_max_l <= start_v:
        raise ValueError(f"v_max_l must exceed minimum excluded volume ({min_allowed_v:.3f} L).")

    volumes = [start_v + (v_max_l - start_v) * i / (points - 1) for i in range(points)]
    ideal_p = [n_moles * R_L_ATM * temperature_k / v for v in volumes]
    vdw_p = [van_der_waals_pressure(n_moles, temperature_k, v, params.vdw_a, params.vdw_b) for v in volumes]
    pr_p = [peng_robinson_pressure(n_moles, temperature_k, v, params.tc_k, params.pc_atm, params.omega) for v in volumes]

    return PVIsotherm(
        gas=key,
        temperature_k=temperature_k,
        n_moles=n_moles,
        volumes_l=volumes,
        ideal_atm=ideal_p,
        vdw_atm=vdw_p,
        pr_atm=pr_p,
    )


def save_titration_plot_png(curve: TitrationCurve, output_path: str | Path) -> Path:
    """Save a clean titration curve PNG using headless matplotlib."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=140)
    ax.plot(curve.volumes_ml, curve.ph_values, color="#1b7f79", linewidth=2.2, label=curve.label)
    ax.axvline(curve.equivalence_volume_ml, color="#c0392b", linestyle="--", linewidth=1.2, label=f"Equivalence ({curve.equivalence_volume_ml:.2f} mL, pH {curve.equivalence_ph:.2f})")
    ax.scatter([curve.equivalence_volume_ml], [curve.equivalence_ph], color="#c0392b", zorder=5)
    if curve.half_equivalence_ml is not None:
        ax.axvline(curve.half_equivalence_ml, color="#2980b9", linestyle=":", linewidth=1.1, label=f"Half-eq ({curve.half_equivalence_ml:.2f} mL)")
    ax.set_xlabel("Base Volume Added (mL)")
    ax.set_ylabel("pH")
    ax.set_ylim(0, 14)
    ax.set_title(f"Titration Curve — {curve.label}")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(target)
    plt.close(fig)
    return target


def save_pv_plot_png(isotherm: PVIsotherm, output_path: str | Path) -> Path:
    """Save an Ideal vs. van der Waals vs. Peng–Robinson P–V isotherm PNG."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.5), dpi=140)
    ax.plot(isotherm.volumes_l, isotherm.ideal_atm, label="Ideal Gas", linestyle="--", linewidth=1.8, color="#4a5568")
    ax.plot(isotherm.volumes_l, isotherm.vdw_atm, label="van der Waals", linewidth=2.0, color="#1b7f79")
    ax.plot(isotherm.volumes_l, isotherm.pr_atm, label="Peng–Robinson", linewidth=2.0, color="#d97706")
    ax.set_xlabel("Volume (L)")
    ax.set_ylabel("Pressure (atm)")
    ax.set_title(f"{isotherm.gas} P–V Isotherm at {isotherm.temperature_k:g} K (n = {isotherm.n_moles:g} mol)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(target)
    plt.close(fig)
    return target


def export_series_csv(columns: Sequence[str], rows: Sequence[Sequence[float]], output_path: str | Path) -> Path:
    """Export simulated curve data points to CSV."""
    import csv

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows(rows)
    return target
