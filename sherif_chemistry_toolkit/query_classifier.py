from __future__ import annotations

from dataclasses import dataclass, field


DOMAIN_STOICHIOMETRY = "Stoichiometry"
DOMAIN_ELECTROCHEM = "Electrochemistry"
DOMAIN_KINETICS = "Kinetics"
DOMAIN_ACID_BASE = "Acid-Base"
DOMAIN_SOLUBILITY = "Solubility"
DOMAIN_REACTION = "General Reaction Analysis"
DOMAIN_CONCEPT = "Concept Explanation / Theory"
DOMAIN_FALLBACK = "General Chemistry Interpretation"


@dataclass
class ClassificationResult:
    domain: str
    intent: str
    confidence: float
    reason: str
    matched_keywords: list[str] = field(default_factory=list)
    scores: dict[str, float] = field(default_factory=dict)


def _has_any(text: str, keywords: tuple[str, ...]) -> list[str]:
    return [keyword for keyword in keywords if keyword in text]


def classify_query(question: str, parsed=None) -> ClassificationResult:
    normalized = (parsed.normalized_text if parsed is not None else question.lower()).strip()
    scores = {
        DOMAIN_STOICHIOMETRY: 0.0,
        DOMAIN_ELECTROCHEM: 0.0,
        DOMAIN_KINETICS: 0.0,
        DOMAIN_ACID_BASE: 0.0,
        DOMAIN_SOLUBILITY: 0.0,
        DOMAIN_REACTION: 0.0,
        DOMAIN_CONCEPT: 0.0,
    }
    matched: dict[str, list[str]] = {domain: [] for domain in scores}

    keyword_groups = {
        DOMAIN_STOICHIOMETRY: (
            ("moles", "mole", "grams", "gram", "molar mass", "particles", "avogadro", "limiting reagent", "theoretical yield", "percent yield"),
            2.0,
        ),
        DOMAIN_ELECTROCHEM: (
            ("e cell", "cell potential", "electrode", "anode", "cathode", "oxidation", "reduction", "galvanic", "voltaic", "nernst", "spontaneous", "delta g"),
            2.0,
        ),
        DOMAIN_KINETICS: (
            ("rate law", "half-life", "half life", "reaction order", "first-order", "second-order", "zero-order", "kinetics", "integrated rate", "instantaneous rate", "concentration-time"),
            2.1,
        ),
        DOMAIN_ACID_BASE: (
            ("ph", "poh", "ka", "kb", "[h+]", "[oh-]", "hydrogen ion", "hydroxide", "strong acid", "weak acid", "buffer"),
            2.0,
        ),
        DOMAIN_SOLUBILITY: (
            ("ksp", "solubility", "precipitate", "precipitation", "common ion", "qsp"),
            2.0,
        ),
        DOMAIN_REACTION: (
            ("balance", "reaction type", "oxidizing agent", "reducing agent", "oxidation number", "redox reaction", "products"),
            1.9,
        ),
        DOMAIN_CONCEPT: (
            ("explain", "why", "what is", "difference between", "define", "theory", "concept"),
            1.5,
        ),
    }

    for domain, (keywords, weight) in keyword_groups.items():
        hits = _has_any(normalized, keywords)
        if hits:
            scores[domain] += weight * len(hits)
            matched[domain].extend(hits)

    if parsed is not None:
        if parsed.equation:
            scores[DOMAIN_REACTION] += 2.2
            matched[DOMAIN_REACTION].append("reaction equation")
        electrochem_cues = bool(matched[DOMAIN_ELECTROCHEM])
        if parsed.cell_notation or (len(parsed.half_cell_keys) >= 2 and electrochem_cues):
            scores[DOMAIN_ELECTROCHEM] += 3.2
            matched[DOMAIN_ELECTROCHEM].append("electrochemical cell notation")
        if parsed.time_data:
            scores[DOMAIN_KINETICS] += 3.0
            matched[DOMAIN_KINETICS].append("concentration-time dataset")
        if parsed.trial_data:
            scores[DOMAIN_KINETICS] += 3.2
            matched[DOMAIN_KINETICS].append("experimental trial data")
        if parsed.k_value is not None:
            scores[DOMAIN_KINETICS] += 1.1
            matched[DOMAIN_KINETICS].append("rate constant k")
        if parsed.ph_value is not None or parsed.poh_value is not None:
            scores[DOMAIN_ACID_BASE] += 3.0
            matched[DOMAIN_ACID_BASE].append("pH/pOH value")
        if parsed.salt_name:
            scores[DOMAIN_SOLUBILITY] += 1.2
            matched[DOMAIN_SOLUBILITY].append("Ksp salt preset")
        if parsed.quantity_mentions:
            scores[DOMAIN_STOICHIOMETRY] += 1.6
            matched[DOMAIN_STOICHIOMETRY].append("quantity with unit")

    concept_first = normalized.startswith(("why", "how", "what", "explain", "define"))
    if concept_first:
        scores[DOMAIN_CONCEPT] += 1.2
        matched[DOMAIN_CONCEPT].append("explanatory phrasing")

    if "balance" in normalized and parsed is not None and parsed.equation:
        intent = "reaction_balancing"
    elif "oxidizing agent" in normalized or "reducing agent" in normalized:
        intent = "redox_agent_identification"
    elif "redox" in normalized:
        intent = "redox_analysis"
    elif "limiting reagent" in normalized:
        intent = "limiting_reagent"
    elif "theoretical yield" in normalized:
        intent = "theoretical_yield"
    elif "percent yield" in normalized:
        intent = "percent_yield"
    elif "molar mass" in normalized:
        intent = "molar_mass"
    elif "to moles" in normalized or "to grams" in normalized or "to particles" in normalized:
        intent = "amount_conversion"
    elif "e cell" in normalized or "cell potential" in normalized:
        intent = "cell_potential"
    elif "anode" in normalized or "cathode" in normalized:
        intent = "electrode_roles"
    elif "spontaneous" in normalized:
        intent = "spontaneity"
    elif "rate law" in normalized:
        intent = "rate_law"
    elif "half-life" in normalized or "half life" in normalized:
        intent = "half_life"
    elif "order" in normalized and parsed is not None and parsed.time_data:
        intent = "reaction_order"
    elif parsed is not None and parsed.time_data:
        intent = "reaction_order"
    elif parsed is not None and parsed.trial_data:
        intent = "rate_law"
    elif "ph" in normalized or "poh" in normalized:
        intent = "ph_poh"
    elif "buffer" in normalized:
        intent = "buffer_ph"
    elif "precipitate" in normalized or "precipitation" in normalized:
        intent = "precipitation"
    elif "common ion" in normalized:
        intent = "common_ion_effect"
    elif "solubility" in normalized or "ksp" in normalized:
        intent = "solubility"
    elif concept_first:
        intent = "concept_explanation"
    else:
        intent = "general_analysis"

    best_domain = max(scores, key=scores.get)
    best_score = scores[best_domain]
    sorted_scores = sorted(scores.values(), reverse=True)
    margin = best_score - sorted_scores[1] if len(sorted_scores) > 1 else best_score

    if best_score < 1.5:
        fallback_reason = "No domain reached strong routing confidence, so a general interpretation route was selected."
        return ClassificationResult(
            domain=DOMAIN_FALLBACK,
            intent=intent,
            confidence=0.32,
            reason=fallback_reason,
            matched_keywords=[],
            scores=scores,
        )

    confidence = 0.48 + min(best_score / 12.0, 0.36) + min(max(margin, 0.0) / 12.0, 0.14)
    confidence = max(0.0, min(confidence, 0.97))
    matched_keywords = matched[best_domain]
    if matched_keywords:
        reason = f"Detected cues: {', '.join(matched_keywords[:5])}."
    else:
        reason = "Routing was based on the overall chemistry phrasing and parsed structure."

    if best_domain == DOMAIN_CONCEPT and best_score < 2.6 and any(
        scores[domain] >= best_score - 0.6 for domain in (DOMAIN_KINETICS, DOMAIN_ACID_BASE, DOMAIN_ELECTROCHEM, DOMAIN_SOLUBILITY, DOMAIN_STOICHIOMETRY)
    ):
        for candidate in (DOMAIN_KINETICS, DOMAIN_ACID_BASE, DOMAIN_ELECTROCHEM, DOMAIN_SOLUBILITY, DOMAIN_STOICHIOMETRY, DOMAIN_REACTION):
            if scores[candidate] >= best_score - 0.6:
                best_domain = candidate
                reason = f"Detected a concept-style question, but the chemistry cues fit {candidate}: {', '.join(matched[candidate][:5])}."
                matched_keywords = matched[candidate]
                confidence = max(confidence - 0.04, 0.44)
                break

    return ClassificationResult(
        domain=best_domain,
        intent=intent,
        confidence=confidence,
        reason=reason,
        matched_keywords=matched_keywords,
        scores=scores,
    )


__all__ = [
    "ClassificationResult",
    "DOMAIN_ACID_BASE",
    "DOMAIN_CONCEPT",
    "DOMAIN_ELECTROCHEM",
    "DOMAIN_FALLBACK",
    "DOMAIN_KINETICS",
    "DOMAIN_REACTION",
    "DOMAIN_SOLUBILITY",
    "DOMAIN_STOICHIOMETRY",
    "classify_query",
]
