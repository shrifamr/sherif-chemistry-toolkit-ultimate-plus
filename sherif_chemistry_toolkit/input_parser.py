from __future__ import annotations

from dataclasses import dataclass, field
import re

from .chemistry_core import HALF_CELL_DETAILS, KSP_DATA, STANDARD_POTENTIALS


NUMBER_PATTERN = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?"
FORMULA_PATTERN = r"[A-Z][A-Za-z0-9()^+\-]*"
COMMON_WORDS = {
    "Time",
    "Balance",
    "Calculate",
    "Determine",
    "Find",
    "Explain",
    "Difference",
    "Reaction",
    "Order",
    "Rate",
    "Cell",
    "Theory",
}


@dataclass
class QuantityMention:
    value: float
    unit: str
    species: str | None = None


@dataclass
class ParsedChemistryQuery:
    raw_text: str
    normalized_text: str
    equation: str | None = None
    cell_notation: str | None = None
    half_cell_keys: list[str] = field(default_factory=list)
    quantity_mentions: list[QuantityMention] = field(default_factory=list)
    concentration_mentions: list[QuantityMention] = field(default_factory=list)
    time_data: list[tuple[float, float]] = field(default_factory=list)
    trial_data: list[dict[str, float]] = field(default_factory=list)
    k_value: float | None = None
    q_value: float | None = None
    ksp_value: float | None = None
    ph_value: float | None = None
    poh_value: float | None = None
    order: int | None = None
    initial_concentration: float | None = None
    salt_name: str | None = None
    common_ion_species: str | None = None
    common_ion_side: str | None = None
    source_species: str | None = None
    target_species: str | None = None
    target_unit: str | None = None


def normalize_text(text: str) -> str:
    normalized = text.replace("→", "->").replace("⇒", "->").replace("—", "-")
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip().lower()


def parse_number(value: str) -> float:
    return float(value.strip().replace("×10^", "e").replace("x10^", "e"))


def _canonical_species(text: str) -> str:
    cleaned = text.lower()
    for marker in ("(aq)", "(s)", "(l)", "(g)"):
        cleaned = cleaned.replace(marker, "")
    cleaned = cleaned.replace(" ", "")
    return cleaned


def normalize_unit(unit: str) -> str:
    lowered = unit.lower()
    if lowered in {"g", "gram", "grams"}:
        return "g"
    if lowered in {"mol", "mole", "moles"}:
        return "mol"
    if lowered in {"particle", "particles"}:
        return "particles"
    if lowered in {"m", "molar"}:
        return "M"
    return unit


def extract_equation(text: str) -> str | None:
    match = re.search(
        r"((?:[A-Za-z0-9()^+\-\[\]]+\s*(?:\+\s*[A-Za-z0-9()^+\-\[\]]+\s*)*)(?:=|->)(?:\s*[A-Za-z0-9()^+\-\[\]]+\s*(?:\+\s*[A-Za-z0-9()^+\-\[\]]+\s*)*))",
        text,
    )
    if not match:
        return None
    candidate = re.sub(r"\s+", " ", match.group(1)).strip()
    separator = "->" if "->" in candidate else "="
    left, right = [side.strip() for side in candidate.split(separator, maxsplit=1)]
    left_formulas = re.findall(r"[A-Z][A-Za-z0-9()^+\-]*", left)
    right_formulas = re.findall(r"[A-Z][A-Za-z0-9()^+\-]*", right)
    if not left_formulas or not right_formulas:
        return None
    if right_formulas == ["M"]:
        return None
    return candidate


def extract_cell_notation(text: str) -> str | None:
    match = re.search(rf"({FORMULA_PATTERN}\s*\|\s*{FORMULA_PATTERN}\s*\|\|\s*{FORMULA_PATTERN}\s*\|\s*{FORMULA_PATTERN})", text)
    if not match:
        return None
    return re.sub(r"\s+", " ", match.group(1)).strip()


def _half_cell_alias_map() -> dict[str, set[str]]:
    aliases: dict[str, set[str]] = {}
    for key, details in HALF_CELL_DETAILS.items():
        alias_set = {
            _canonical_species(key),
            _canonical_species(details.get("solution", "")),
            _canonical_species(details.get("electrode", "")),
        }
        parts = key.split("/")
        for part in parts:
            alias_set.add(_canonical_species(part))
        aliases[key] = {alias for alias in alias_set if alias}
    return aliases


HALF_CELL_ALIASES = _half_cell_alias_map()


def _best_half_cell_key(fragment: str) -> str | None:
    canonical = _canonical_species(fragment)
    best_key = None
    best_score = 0
    for key, aliases in HALF_CELL_ALIASES.items():
        score = sum(3 for alias in aliases if alias and alias in canonical)
        if score > best_score:
            best_key = key
            best_score = score
    return best_key


def extract_half_cell_keys(text: str, cell_notation: str | None = None) -> list[str]:
    if cell_notation:
        left_text, right_text = [item.strip() for item in cell_notation.split("||", maxsplit=1)]
        left_key = _best_half_cell_key(left_text)
        right_key = _best_half_cell_key(right_text)
        return [key for key in (left_key, right_key) if key]

    canonical = _canonical_species(text)
    scored: list[tuple[int, str]] = []
    for key, aliases in HALF_CELL_ALIASES.items():
        score = sum(1 for alias in aliases if alias and alias in canonical)
        if score:
            scored.append((score, key))
    scored.sort(reverse=True)
    keys: list[str] = []
    for _score, key in scored:
        if key not in keys:
            keys.append(key)
        if len(keys) == 2:
            break
    return keys


def extract_quantity_mentions(text: str) -> list[QuantityMention]:
    mentions: list[QuantityMention] = []
    patterns = (
        rf"(?P<value>{NUMBER_PATTERN})\s*(?P<unit>g|grams?|mol|moles?|particles?)\s+of\s+(?P<species>{FORMULA_PATTERN})",
        rf"(?P<value>{NUMBER_PATTERN})\s*(?P<unit>g|grams?|mol|moles?|particles?)\s*(?P<species>{FORMULA_PATTERN})",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            species = match.groupdict().get("species")
            if species in COMMON_WORDS:
                continue
            mentions.append(
                QuantityMention(
                    value=parse_number(match.group("value")),
                    unit=normalize_unit(match.group("unit")),
                    species=species,
                )
            )
    unique: list[QuantityMention] = []
    seen: set[tuple[float, str, str | None]] = set()
    for mention in mentions:
        key = (mention.value, mention.unit, mention.species)
        if key not in seen:
            unique.append(mention)
            seen.add(key)
    return unique


def extract_concentration_mentions(text: str) -> list[QuantityMention]:
    mentions: list[QuantityMention] = []
    for match in re.finditer(rf"(?P<value>{NUMBER_PATTERN})\s*(?P<unit>M|molar)\s*(?P<species>{FORMULA_PATTERN})?", text):
        mentions.append(
            QuantityMention(
                value=parse_number(match.group("value")),
                unit="M",
                species=match.groupdict().get("species"),
            )
        )
    for match in re.finditer(rf"(?P<species>{FORMULA_PATTERN})\s*=\s*(?P<value>{NUMBER_PATTERN})\s*M", text):
        mentions.append(
            QuantityMention(
                value=parse_number(match.group("value")),
                unit="M",
                species=match.group("species"),
            )
        )
    return mentions


def extract_time_data(text: str) -> list[tuple[float, float]]:
    time_match = re.search(rf"time\s*:\s*([0-9eE+,\-.\s]+)", text, flags=re.IGNORECASE)
    conc_match = re.search(rf"(?:\[a\]|concentration)\s*:\s*([0-9eE+,\-.\s]+)", text, flags=re.IGNORECASE)
    if not time_match or not conc_match:
        return []
    times = [parse_number(item) for item in re.findall(NUMBER_PATTERN, time_match.group(1), flags=re.IGNORECASE)]
    concentrations = [parse_number(item) for item in re.findall(NUMBER_PATTERN, conc_match.group(1), flags=re.IGNORECASE)]
    if len(times) < 3 or len(times) != len(concentrations):
        return []
    return list(zip(times, concentrations))


def extract_trial_data(text: str) -> list[dict[str, float]]:
    segments = re.findall(rf"([A-Za-z][A-Za-z0-9+\-\[\]]*)\s*:\s*([0-9eE+,\-.\s]+)", text)
    if len(segments) < 2:
        return []
    columns: dict[str, list[float]] = {}
    for name, values_text in segments:
        numbers = [parse_number(item) for item in re.findall(NUMBER_PATTERN, values_text, flags=re.IGNORECASE)]
        if numbers:
            columns[name.strip()] = numbers
    if "Time" in columns or "time" in columns:
        return []
    rate_key = next((key for key in columns if key.lower() == "rate"), None)
    if rate_key is None:
        return []
    length = len(columns[rate_key])
    if length < 3 or any(len(values) != length for values in columns.values()):
        return []
    trials: list[dict[str, float]] = []
    for index in range(length):
        trial = {name: values[index] for name, values in columns.items()}
        trials.append(trial)
    return trials


def extract_order(text: str) -> int | None:
    if "zero-order" in text or "zero order" in text or "order 0" in text:
        return 0
    if "first-order" in text or "first order" in text or "order 1" in text:
        return 1
    if "second-order" in text or "second order" in text or "order 2" in text:
        return 2
    return None


def extract_target_unit(text: str) -> str | None:
    match = re.search(r"\bto\s+(moles?|grams?|particles?)\b", text, flags=re.IGNORECASE)
    if not match:
        return None
    return normalize_unit(match.group(1))


def extract_k_value(text: str) -> float | None:
    match = re.search(rf"\bk\s*=\s*({NUMBER_PATTERN})", text, flags=re.IGNORECASE)
    return parse_number(match.group(1)) if match else None


def extract_q_value(text: str) -> float | None:
    match = re.search(rf"\bq\s*=\s*({NUMBER_PATTERN})", text, flags=re.IGNORECASE)
    return parse_number(match.group(1)) if match else None


def extract_initial_concentration(text: str) -> float | None:
    patterns = (
        rf"\[a\]0\s*=\s*({NUMBER_PATTERN})",
        rf"initial concentration(?:\s*\[a\]0)?\s*=?\s*({NUMBER_PATTERN})",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            return parse_number(match.group(1))
    return None


def extract_ph_poh(text: str) -> tuple[float | None, float | None]:
    ph_match = re.search(rf"\bph\s*=\s*({NUMBER_PATTERN})", text, flags=re.IGNORECASE)
    poh_match = re.search(rf"\bpoh\s*=\s*({NUMBER_PATTERN})", text, flags=re.IGNORECASE)
    return (
        parse_number(ph_match.group(1)) if ph_match else None,
        parse_number(poh_match.group(1)) if poh_match else None,
    )


def extract_ksp_value(text: str) -> float | None:
    match = re.search(rf"\bksp\s*=\s*({NUMBER_PATTERN})", text, flags=re.IGNORECASE)
    return parse_number(match.group(1)) if match else None


def extract_salt_name(text: str) -> str | None:
    lowered = text.lower()
    for salt_name in KSP_DATA:
        if salt_name.lower() in lowered:
            return salt_name
    return None


def extract_target_species(text: str) -> str | None:
    patterns = (
        rf"(?:yield|produce|form|for)\s+(?:of\s+)?({FORMULA_PATTERN})",
        rf"\bto\s+({FORMULA_PATTERN})\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text)
        if match and match.group(1) not in COMMON_WORDS:
            return match.group(1)
    return None


def parse_query(question: str) -> ParsedChemistryQuery:
    normalized = normalize_text(question)
    equation = extract_equation(question)
    cell_notation = extract_cell_notation(question)
    quantity_mentions = extract_quantity_mentions(question)
    concentration_mentions = extract_concentration_mentions(question)
    time_data = extract_time_data(question)
    trial_data = extract_trial_data(question)
    ph_value, poh_value = extract_ph_poh(question)
    salt_name = extract_salt_name(question)

    parsed = ParsedChemistryQuery(
        raw_text=question.strip(),
        normalized_text=normalized,
        equation=equation,
        cell_notation=cell_notation,
        half_cell_keys=extract_half_cell_keys(question, cell_notation=cell_notation),
        quantity_mentions=quantity_mentions,
        concentration_mentions=concentration_mentions,
        time_data=time_data,
        trial_data=trial_data,
        k_value=extract_k_value(question),
        q_value=extract_q_value(question),
        ksp_value=extract_ksp_value(question),
        ph_value=ph_value,
        poh_value=poh_value,
        order=extract_order(normalized),
        initial_concentration=extract_initial_concentration(question),
        salt_name=salt_name,
        target_species=extract_target_species(question),
        target_unit=extract_target_unit(question),
    )
    if quantity_mentions:
        parsed.source_species = quantity_mentions[0].species
    if salt_name:
        details = KSP_DATA[salt_name]
        for mention in concentration_mentions:
            species = mention.species or ""
            if details["cation"].lower() == species.lower():
                parsed.common_ion_species = details["cation"]
                parsed.common_ion_side = "cation"
            if details["anion"].lower() == species.lower():
                parsed.common_ion_species = details["anion"]
                parsed.common_ion_side = "anion"
    return parsed


__all__ = [
    "ParsedChemistryQuery",
    "QuantityMention",
    "extract_half_cell_keys",
    "extract_k_value",
    "extract_order",
    "normalize_text",
    "normalize_unit",
    "parse_number",
    "parse_query",
]
