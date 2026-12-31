"""Strict chemical-formula parsing and molar-mass estimates."""
from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Mapping

from .periodic_table_data import PERIODIC_TABLE_DATA

MAX_FORMULA_LENGTH = 256
MAX_NESTING_DEPTH = 32
MAX_ATOM_COUNT = 1_000_000


class FormulaError(ValueError):
    """Raised when a chemical formula is empty, malformed, or unsupported."""


@dataclass(frozen=True)
class MolarMassResult:
    formula: str
    counts: Mapping[str, int]
    molar_mass_g_mol: float
    representative_mass_number_elements: tuple[str, ...]
    variable_weight_elements: tuple[str, ...]

    @property
    def is_approximate(self) -> bool:
        return bool(self.representative_mass_number_elements or self.variable_weight_elements)


def parse_formula_counts(formula: str, *, allow_hydrates: bool = True) -> dict[str, int]:
    """Parse element symbols, positive subscripts, groups, and optional hydrates.

    Supported group delimiters are matching parentheses and square brackets.
    Hydrates use a middle dot, bullet, or period (for example CuSO4·5H2O).
    Isotope notation, charges, fractional stoichiometry, and leading equation
    coefficients are rejected; those require explicit chemistry-specific handling.
    """
    if not isinstance(formula, str):
        raise FormulaError("Formula must be text.")
    text = formula.strip()
    if not text:
        raise FormulaError("Enter a non-empty chemical formula.")
    if len(text) > MAX_FORMULA_LENGTH:
        raise FormulaError(f"Formula is too long (maximum {MAX_FORMULA_LENGTH} characters).")
    if any(character.isspace() for character in text):
        raise FormulaError("Do not include spaces inside a chemical formula.")

    separators = "·∙."
    if not allow_hydrates and any(char in text for char in separators):
        raise FormulaError("Hydrate dot notation is not enabled for this calculation.")
    parts = re.split(r"[·∙.]", text) if allow_hydrates else [text]
    if any(not part for part in parts):
        raise FormulaError("A hydrate separator must have a formula on both sides.")

    total: dict[str, int] = {}
    for part_index, part in enumerate(parts):
        multiplier = 1
        body = part
        if part_index:
            match = re.match(r"([0-9]+)(?=[A-Z\[(])", part)
            if match:
                multiplier = _positive_count(match.group(1), "hydrate coefficient")
                body = part[match.end():]
            elif part[0].isdigit():
                raise FormulaError("A hydrate coefficient must be a positive integer followed by a formula.")
        elif part[0].isdigit():
            raise FormulaError("A leading coefficient is not part of a molecular formula.")

        part_counts = _parse_sequence(body)
        for symbol, count in part_counts.items():
            combined = total.get(symbol, 0) + count * multiplier
            if combined > MAX_ATOM_COUNT:
                raise FormulaError(f"Atom count for {symbol} exceeds the supported limit.")
            total[symbol] = combined

    if not total:
        raise FormulaError("Formula must contain at least one element.")
    return total


def _positive_count(raw: str, label: str) -> int:
    try:
        value = int(raw)
    except ValueError as error:
        raise FormulaError(f"{label.capitalize()} must be a positive integer.") from error
    if value <= 0 or value > MAX_ATOM_COUNT:
        raise FormulaError(f"{label.capitalize()} must be from 1 to {MAX_ATOM_COUNT}.")
    return value


def _parse_sequence(text: str) -> dict[str, int]:
    position = 0

    def parse_group(expected_closer: str | None = None, depth: int = 0) -> dict[str, int]:
        nonlocal position
        if depth > MAX_NESTING_DEPTH:
            raise FormulaError(f"Formula nesting exceeds {MAX_NESTING_DEPTH} levels.")
        counts: dict[str, int] = {}
        saw_token = False
        while position < len(text):
            char = text[position]
            if char in ")]":
                if expected_closer is None:
                    raise FormulaError("Formula has an unmatched closing bracket.")
                if char != expected_closer:
                    raise FormulaError("Formula brackets are mismatched.")
                if not saw_token:
                    raise FormulaError("Empty formula groups are not allowed.")
                return counts
            if char in "([":
                closer = ")" if char == "(" else "]"
                position += 1
                nested = parse_group(closer, depth + 1)
                if position >= len(text) or text[position] != closer:
                    raise FormulaError("Formula has an unmatched opening bracket.")
                position += 1
                multiplier = read_subscript()
                _merge_counts(counts, nested, multiplier)
                saw_token = True
                continue
            if char.isupper():
                start = position
                position += 1
                if position < len(text) and text[position].islower():
                    position += 1
                symbol = text[start:position]
                if symbol not in PERIODIC_TABLE_DATA:
                    raise FormulaError(f"Unknown element symbol: {symbol}.")
                multiplier = read_subscript()
                _merge_counts(counts, {symbol: 1}, multiplier)
                saw_token = True
                continue
            if char.isdigit():
                raise FormulaError("A subscript must follow an element symbol or a closed group.")
            raise FormulaError(f"Unsupported formula character: {char!r}.")
        if expected_closer is not None:
            raise FormulaError("Formula has an unmatched opening bracket.")
        if not saw_token:
            raise FormulaError("Formula must contain at least one element.")
        return counts

    def read_subscript() -> int:
        nonlocal position
        start = position
        while position < len(text) and text[position].isdigit():
            position += 1
        if start == position:
            return 1
        return _positive_count(text[start:position], "subscript")

    return parse_group()


def _merge_counts(target: dict[str, int], addition: Mapping[str, int], multiplier: int) -> None:
    for symbol, count in addition.items():
        combined = target.get(symbol, 0) + count * multiplier
        if combined > MAX_ATOM_COUNT:
            raise FormulaError(f"Atom count for {symbol} exceeds the supported limit.")
        target[symbol] = combined


def calculate_molar_mass(formula: str) -> MolarMassResult:
    """Return a molar-mass estimate and disclose its atomic-weight basis."""
    counts = parse_formula_counts(formula)
    terms: list[float] = []
    representative: list[str] = []
    variable: list[str] = []
    for symbol, count in counts.items():
        row = PERIODIC_TABLE_DATA[symbol]
        mass = float(row["atomic_mass"])
        if not math.isfinite(mass) or mass <= 0:
            raise FormulaError(f"No usable atomic-weight value is configured for {symbol}.")
        terms.append(mass * count)
        if row["atomic_weight_kind"] == "representative_mass_number":
            representative.append(symbol)
        if row.get("atomic_weight_range") is not None:
            variable.append(symbol)
    total = math.fsum(terms)
    if not math.isfinite(total):
        raise FormulaError("Calculated molar mass is outside the supported numeric range.")
    return MolarMassResult(
        formula=formula.strip(),
        counts=counts,
        molar_mass_g_mol=total,
        representative_mass_number_elements=tuple(sorted(representative)),
        variable_weight_elements=tuple(sorted(variable)),
    )


__all__ = ["FormulaError", "MolarMassResult", "calculate_molar_mass", "parse_formula_counts"]

