"""Pure-Python replacements for legacy bytecode-only core functions (SymPy-backed)."""
from __future__ import annotations

import math
import re
from typing import Any

import sympy as sp

from ..formula_parser import FormulaError, parse_formula_counts

FARADAY = 96485.33212
R_GAS = 8.314462618


def species_element_counts(species: str) -> tuple[str, int, int, dict[str, int]]:
    """Parse a chemical species (optionally charged) into (clean_formula, coeff, charge, counts)."""
    raw = species.strip()
    if not raw:
        raise FormulaError("Empty chemical species.")
    coeff = 1
    m_coeff = re.match(r"^(\d+)(?=[A-Z(\[])", raw)
    if m_coeff:
        coeff = int(m_coeff.group(1))
        raw = raw[m_coeff.end():]

    charge = 0
    formula = raw
    m_caret = re.search(r"\^(\d*)([+-])$", raw)
    if m_caret:
        mag_str, sign = m_caret.groups()
        mag = int(mag_str) if mag_str else 1
        charge = mag if sign == "+" else -mag
        formula = raw[: m_caret.start()]
    elif raw.endswith(("+", "-")) and not raw.endswith(")"):
        sign = raw[-1]
        stem = raw[:-1]
        # Single-element ions like Fe2+, Mn2+, Fe3+ carry charge magnitude before sign.
        m_mono = re.fullmatch(r"([A-Z][a-z]?)(\d+)", stem)
        if m_mono:
            mag = int(m_mono.group(2))
            charge = mag if sign == "+" else -mag
            formula = m_mono.group(1)
        else:
            # Polyatomic ions written without '^' (e.g., MnO4-, NO3-, OH-).
            charge = 1 if sign == "+" else -1
            formula = stem

    counts = parse_formula_counts(formula)
    return formula, coeff, charge, counts


def balance_equation(equation: str) -> str:
    """Balance a chemical equation using exact SymPy linear algebra (nullspace)."""
    normalized = equation.replace("->", "=").replace("→", "=").replace("⇌", "=")
    parts = normalized.split("=")
    if len(parts) != 2:
        raise ValueError("Equation must contain exactly one reaction arrow ('->' or '=').")
    left_species = [s.strip() for s in re.split(r"\s+\+\s+", parts[0].strip()) if s.strip()]
    right_species = [s.strip() for s in re.split(r"\s+\+\s+", parts[1].strip()) if s.strip()]
    if not left_species or not right_species:
        raise ValueError("Both reactants and products are required.")

    all_species = left_species + right_species
    parsed = [species_element_counts(s) for s in all_species]
    elements = sorted({el for _f, _c, _q, counts in parsed for el in counts})

    rows = []
    for el in elements:
        row = []
        for idx, (_f, _c, _q, counts) in enumerate(parsed):
            sign = 1 if idx < len(left_species) else -1
            row.append(sign * counts.get(el, 0))
        rows.append(row)

    if any(q != 0 for _f, _c, q, _counts in parsed):
        charge_row = [
            (1 if idx < len(left_species) else -1) * q
            for idx, (_f, _c, q, _counts) in enumerate(parsed)
        ]
        rows.append(charge_row)

    matrix = sp.Matrix(rows)
    nullspace = matrix.nullspace()
    if not nullspace:
        raise ValueError("Could not balance the given equation.")

    vec = nullspace[0]
    lcm = sp.ilcm(*[sp.Rational(x).q for x in vec])
    coeffs = [int(sp.Rational(x) * lcm) for x in vec]
    if all(c <= 0 for c in coeffs):
        coeffs = [-c for c in coeffs]
    if any(c <= 0 for c in coeffs):
        raise ValueError("Equation does not yield positive stoichiometric coefficients.")
    gcd = math.gcd(*coeffs)
    coeffs = [c // gcd for c in coeffs]

    def _fmt(c: int, s: str) -> str:
        return f"{c}{s}" if c != 1 else s

    left_str = " + ".join(_fmt(coeffs[i], left_species[i]) for i in range(len(left_species)))
    right_str = " + ".join(
        _fmt(coeffs[len(left_species) + i], right_species[i]) for i in range(len(right_species))
    )
    return f"{left_str} = {right_str}"


def calc_standard_cell(e_cathode: float, e_anode: float) -> tuple[float, bool]:
    """Return (E°cell in V, is_spontaneous) using E°cell = E°cathode - E°anode."""
    e_cell = float(e_cathode) - float(e_anode)
    if not math.isfinite(e_cell):
        raise ValueError("Electrode potentials must be finite numbers.")
    return round(e_cell, 10), e_cell > 0


def calc_nernst(
    e_standard: float,
    electrons: int,
    reaction_quotient: float,
    temperature_k: float = 298.15,
) -> float:
    """Compute non-standard cell potential via the Nernst equation (V)."""
    if electrons <= 0:
        raise ValueError("Number of electrons transferred must be positive.")
    if reaction_quotient <= 0:
        raise ValueError("Reaction quotient Q must be positive.")
    if temperature_k <= 0:
        raise ValueError("Temperature must be positive (K).")
    return float(e_standard) - (R_GAS * temperature_k / (electrons * FARADAY)) * math.log(reaction_quotient)


def calc_concentration_cell(
    electrons: int,
    c_dilute: float,
    c_concentrated: float,
    temperature_k: float = 298.15,
) -> float:
    """Compute potential (V) of a concentration cell at temperature_k."""
    if electrons <= 0 or c_dilute <= 0 or c_concentrated <= 0 or temperature_k <= 0:
        raise ValueError("All parameters must be positive.")
    q = min(c_dilute, c_concentrated) / max(c_dilute, c_concentrated)
    return calc_nernst(0.0, electrons, q, temperature_k=temperature_k)


def _estimate_primary_ox_state(counts: dict[str, int], charge: int) -> tuple[str, float]:
    """Estimate oxidation state of the non-H/O key element in simple ions/oxides."""
    remaining = charge
    for el, ox in (("O", -2), ("H", +1)):
        if el in counts and len(counts) > 1:
            remaining -= ox * counts[el]
    candidates = [el for el in counts if el not in {"O", "H"}] or list(counts)
    key_el = candidates[0]
    return key_el, remaining / counts[key_el]


def analyze_redox(equation: str) -> dict[str, Any]:
    """Identify oxidizing/reducing agents for common aqueous redox equations."""
    normalized = equation.replace("->", "=").replace("→", "=")
    parts = normalized.split("=")
    if len(parts) != 2:
        raise ValueError("Equation must contain '=' or '->'.")
    reactants = [s.strip() for s in re.split(r"\s+\+\s+", parts[0].strip()) if s.strip()]
    products = [s.strip() for s in re.split(r"\s+\+\s+", parts[1].strip()) if s.strip()]

    reactant_info = []
    for sp_str in reactants:
        _f, _c, q, counts = species_element_counts(sp_str)
        el, ox = _estimate_primary_ox_state(counts, q)
        reactant_info.append((sp_str, el, ox))

    product_ox: dict[str, float] = {}
    for sp_str in products:
        _f, _c, q, counts = species_element_counts(sp_str)
        el, ox = _estimate_primary_ox_state(counts, q)
        product_ox[el] = ox

    oxidized = None
    reduced = None
    changes = []
    for sp_str, el, ox_r in reactant_info:
        if el in product_ox:
            ox_p = product_ox[el]
            delta = ox_p - ox_r
            changes.append({"species": sp_str, "element": el, "from": ox_r, "to": ox_p, "delta": delta})
            if delta > 1e-9:
                oxidized = sp_str
            elif delta < -1e-9:
                reduced = sp_str

    return {
        "equation": equation,
        "oxidized": oxidized,
        "reduced": reduced,
        "oxidizing_agent": reduced,
        "reducing_agent": oxidized,
        "changes": changes,
    }
