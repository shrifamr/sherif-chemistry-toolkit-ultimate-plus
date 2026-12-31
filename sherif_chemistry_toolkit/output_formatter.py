from __future__ import annotations


def _section(title: str) -> list[str]:
    return ["", title]


def format_solver_output(response) -> str:
    lines = [
        "UNIVERSAL CHEMISTRY SOLVER",
        "",
        f"Detected domain: {response.domain}",
        f"Routing confidence: {response.confidence:.0%}",
        f"Reason for routing: {response.route_reason}",
        f"Parsed request: {response.parsed_request}",
        f"Request type: {response.request_type}",
    ]

    if response.formulas:
        lines.extend(_section("Formulas Used"))
        lines.extend(response.formulas)

    if response.steps:
        lines.extend(_section("Step-by-Step Solution"))
        for index, step in enumerate(response.steps, start=1):
            lines.append(f"{index}. {step}")

    if response.results:
        lines.extend(_section("Result"))
        lines.extend(response.results)

    if response.interpretation:
        lines.extend(_section("Interpretation"))
        lines.append(response.interpretation)

    if response.notes:
        lines.extend(_section("Notes"))
        lines.extend(response.notes)

    if response.warnings:
        lines.extend(_section("Warnings"))
        lines.extend(response.warnings)

    if response.follow_up:
        lines.extend(_section("Suggested Next Detail"))
        lines.append(response.follow_up)

    return "\n".join(lines)


def format_route_report(question: str, classification, parsed) -> str:
    lines = [
        "CHEMISTRY AI ROUTING REPORT",
        "",
        f"Original question: {question.strip()}",
        f"Detected domain: {classification.domain}",
        f"Intent: {classification.intent}",
        f"Confidence: {classification.confidence:.0%}",
        f"Reason: {classification.reason}",
    ]

    if classification.matched_keywords:
        lines.extend(_section("Matched Cues"))
        lines.extend(f"- {keyword}" for keyword in classification.matched_keywords)

    parsed_bits: list[str] = []
    if parsed.equation:
        parsed_bits.append(f"Equation: {parsed.equation}")
    if parsed.cell_notation:
        parsed_bits.append(f"Cell notation: {parsed.cell_notation}")
    if classification.domain == "Electrochemistry" and parsed.half_cell_keys:
        parsed_bits.append(f"Half-cell keys: {', '.join(parsed.half_cell_keys)}")
    if parsed.k_value is not None:
        parsed_bits.append(f"k value: {parsed.k_value}")
    if parsed.order is not None:
        parsed_bits.append(f"Order hint: {parsed.order}")
    if parsed.ph_value is not None:
        parsed_bits.append(f"pH value: {parsed.ph_value}")
    if parsed.poh_value is not None:
        parsed_bits.append(f"pOH value: {parsed.poh_value}")
    if parsed.salt_name:
        parsed_bits.append(f"Salt preset: {parsed.salt_name}")
    if parsed.quantity_mentions:
        parsed_bits.append(
            "Quantities: "
            + "; ".join(
                f"{mention.value} {mention.unit} {mention.species or ''}".strip()
                for mention in parsed.quantity_mentions
            )
        )
    if parsed.time_data:
        parsed_bits.append(f"Concentration-time points detected: {len(parsed.time_data)}")
    if parsed.trial_data:
        parsed_bits.append(f"Experimental trials detected: {len(parsed.trial_data)}")

    if parsed_bits:
        lines.extend(_section("Parsed Signals"))
        lines.extend(parsed_bits)

    return "\n".join(lines)


__all__ = ["format_route_report", "format_solver_output"]
