"""Symbolic (SymPy) and Monte Carlo uncertainty propagation."""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Mapping

import sympy as sp


@dataclass(frozen=True)
class UncertaintyResult:
    expression: str
    value: float
    uncertainty: float
    relative_uncertainty_pct: float | None
    contributions_pct: dict[str, float]
    formatted: str
    method: str
    partial_derivatives: dict[str, str]


_ALLOWED_FUNCS = {
    "sqrt": sp.sqrt,
    "exp": sp.exp,
    "log": sp.log,
    "ln": sp.log,
    "log10": lambda x: sp.log(x, 10),
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "abs": sp.Abs,
}


def format_with_uncertainty(value: float, uncertainty: float, sig_figs: int = 2) -> str:
    """Format 'value ± uncertainty' rounded to metrology-standard significant digits."""
    if not math.isfinite(value) or not math.isfinite(uncertainty) or uncertainty < 0:
        raise ValueError("Value must be finite and uncertainty must be finite and non-negative.")
    if sig_figs < 1:
        raise ValueError("sig_figs must be at least 1.")
    if uncertainty == 0:
        return f"{value:.6g} ± 0"
    exponent = math.floor(math.log10(uncertainty))
    decimals = max(0, sig_figs - 1 - exponent)
    scale = 10 ** (exponent - (sig_figs - 1))
    u_rounded = round(uncertainty / scale) * scale
    v_rounded = round(value, decimals) if decimals > 0 else round(value / scale) * scale
    if decimals > 0:
        return f"{v_rounded:.{decimals}f} ± {u_rounded:.{decimals}f}"
    return f"{v_rounded:.0f} ± {u_rounded:.0f}"


def propagate_uncertainty(
    expression: str,
    values: Mapping[str, float],
    uncertainties: Mapping[str, float],
    *,
    sig_figs: int = 2,
) -> UncertaintyResult:
    """Compute analytical Gaussian error propagation using SymPy partial derivatives.

    Assumes independent, uncorrelated input uncertainties.
    """
    if not expression.strip():
        raise ValueError("Expression cannot be empty.")
    symbols = {name: sp.Symbol(name, real=True) for name in values}
    locals_map = {**_ALLOWED_FUNCS, **symbols}
    expr = sp.sympify(expression, locals=locals_map)

    free_names = {sym.name for sym in expr.free_symbols}
    missing = free_names - set(values)
    if missing:
        raise ValueError(f"Missing values for variables: {', '.join(sorted(missing))}")

    subs = {}
    for name, raw_val in values.items():
        val = float(raw_val)
        unc = float(uncertainties.get(name, 0.0))
        if not math.isfinite(val) or not math.isfinite(unc) or unc < 0:
            raise ValueError(f"Invalid value or uncertainty for '{name}'.")
        subs[symbols[name]] = val

    nominal = float(expr.evalf(subs=subs))
    if not math.isfinite(nominal):
        raise ValueError("Expression evaluated to a non-finite value.")

    variance_terms: dict[str, float] = {}
    partials: dict[str, str] = {}
    for name in sorted(free_names):
        sym = symbols[name]
        deriv_expr = sp.diff(expr, sym)
        partials[name] = str(deriv_expr)
        deriv_val = float(deriv_expr.evalf(subs=subs))
        if not math.isfinite(deriv_val):
            raise ValueError(f"Partial derivative with respect to '{name}' is non-finite.")
        u_i = float(uncertainties.get(name, 0.0))
        variance_terms[name] = (deriv_val * u_i) ** 2

    total_var = math.fsum(variance_terms.values())
    combined_u = math.sqrt(total_var)
    contributions = {
        name: (term / total_var * 100.0 if total_var > 0 else 0.0)
        for name, term in variance_terms.items()
    }
    rel_pct = abs(combined_u / nominal * 100.0) if nominal != 0 else None
    return UncertaintyResult(
        expression=expression,
        value=nominal,
        uncertainty=combined_u,
        relative_uncertainty_pct=rel_pct,
        contributions_pct=contributions,
        formatted=format_with_uncertainty(nominal, combined_u, sig_figs=sig_figs),
        method="analytical_sympy",
        partial_derivatives=partials,
    )


def monte_carlo_propagate(
    expression: str,
    values: Mapping[str, float],
    uncertainties: Mapping[str, float],
    *,
    samples: int = 10_000,
    seed: int = 42,
    sig_figs: int = 2,
) -> UncertaintyResult:
    """Validate/propagate uncertainty via Gaussian Monte Carlo sampling."""
    if samples < 100 or samples > 200_000:
        raise ValueError("samples must be between 100 and 200,000.")
    symbols = {name: sp.Symbol(name, real=True) for name in values}
    locals_map = {**_ALLOWED_FUNCS, **symbols}
    expr = sp.sympify(expression, locals=locals_map)
    free_names = sorted(sym.name for sym in expr.free_symbols)
    missing = set(free_names) - set(values)
    if missing:
        raise ValueError(f"Missing values for variables: {', '.join(sorted(missing))}")

    ordered_syms = [symbols[n] for n in free_names]
    fn = sp.lambdify(ordered_syms, expr, modules=["math"])
    rng = random.Random(seed)

    results: list[float] = []
    for _ in range(samples):
        draw = [
            rng.gauss(float(values[n]), float(uncertainties.get(n, 0.0)))
            for n in free_names
        ]
        try:
            out = float(fn(*draw))
        except (ValueError, ZeroDivisionError, OverflowError):
            continue
        if math.isfinite(out):
            results.append(out)

    if len(results) < 10:
        raise ValueError("Too few valid Monte Carlo samples.")
    mean = math.fsum(results) / len(results)
    var = math.fsum((x - mean) ** 2 for x in results) / (len(results) - 1)
    sd = math.sqrt(var)
    rel_pct = abs(sd / mean * 100.0) if mean != 0 else None
    return UncertaintyResult(
        expression=expression,
        value=mean,
        uncertainty=sd,
        relative_uncertainty_pct=rel_pct,
        contributions_pct={},
        formatted=format_with_uncertainty(mean, sd, sig_figs=sig_figs),
        method=f"monte_carlo (n={len(results)})",
        partial_derivatives={},
    )
