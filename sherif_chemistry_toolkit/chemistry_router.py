from __future__ import annotations

from dataclasses import dataclass, field
import math
import re

from . import chemistry_core as core
from .explanation_engine import explain_concept, explain_for_request
from .input_parser import ParsedChemistryQuery, QuantityMention, parse_number, parse_query
from .kinetics import (
    KineticsInputError,
    calculate_half_life,
    detect_reaction_order,
    format_number,
    format_order,
    infer_rate_law_from_trials,
)
from .query_classifier import (
    DOMAIN_ACID_BASE,
    DOMAIN_CONCEPT,
    DOMAIN_ELECTROCHEM,
    DOMAIN_FALLBACK,
    DOMAIN_KINETICS,
    DOMAIN_REACTION,
    DOMAIN_SOLUBILITY,
    DOMAIN_STOICHIOMETRY,
    ClassificationResult,
    classify_query,
)


FARADAY_CONSTANT = 96485.33212
COMMON_REACTION_HINTS = {
    frozenset({"H2", "O2"}): "2H2 + O2 = 2H2O",
    frozenset({"Fe", "O2"}): "4Fe + 3O2 = 2Fe2O3",
    frozenset({"N2", "H2"}): "N2 + 3H2 = 2NH3",
}
STRONG_ACID_PRESETS = {
    "HCl": "Strong Acid (1 H+)",
    "HNO3": "Strong Acid (1 H+)",
    "HBr": "Strong Acid (1 H+)",
    "HI": "Strong Acid (1 H+)",
    "HClO4": "Strong Acid (1 H+)",
    "H2SO4": "Strong Acid (2 H+)",
}
STRONG_BASE_PRESETS = {
    "NaOH": "Strong Base (1 OH-)",
    "KOH": "Strong Base (1 OH-)",
    "LiOH": "Strong Base (1 OH-)",
    "Ca(OH)2": "Strong Base (2 OH-)",
    "Ba(OH)2": "Strong Base (2 OH-)",
    "Sr(OH)2": "Strong Base (2 OH-)",
}


@dataclass
class SolverResponse:
    domain: str
    request_type: str
    confidence: float
    route_reason: str
    parsed_request: str
    formulas: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    results: list[str] = field(default_factory=list)
    interpretation: str = ""
    notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    follow_up: str = ""
    success: bool = True


class ChemistryRouter:
    def analyze_route(self, question: str) -> tuple[ClassificationResult, ParsedChemistryQuery]:
        parsed = parse_query(question)
        classification = classify_query(question, parsed)
        return classification, parsed

    def solve(self, question: str, explain: bool = False) -> tuple[ClassificationResult, ParsedChemistryQuery, SolverResponse]:
        cleaned = question.strip()
        if not cleaned:
            classification = ClassificationResult(
                domain=DOMAIN_FALLBACK,
                intent="empty_query",
                confidence=0.0,
                reason="No chemistry question was entered.",
            )
            parsed = parse_query("")
            return classification, parsed, self._error_response(
                domain=DOMAIN_FALLBACK,
                request_type="Input validation",
                classification=classification,
                parsed_request="No query entered",
                message="Type a chemistry question first, then press Analyze.",
            )

        classification, parsed = self.analyze_route(cleaned)
        try:
            handler_map = {
                DOMAIN_REACTION: self._handle_reaction,
                DOMAIN_STOICHIOMETRY: self._handle_stoichiometry,
                DOMAIN_ELECTROCHEM: self._handle_electrochemistry,
                DOMAIN_KINETICS: self._handle_kinetics,
                DOMAIN_ACID_BASE: self._handle_acid_base,
                DOMAIN_SOLUBILITY: self._handle_solubility,
                DOMAIN_CONCEPT: self._handle_concept,
                DOMAIN_FALLBACK: self._handle_fallback,
            }
            handler = handler_map.get(classification.domain, self._handle_fallback)
            response = handler(cleaned, parsed, classification, explain=explain)
        except Exception as exc:
            response = self._error_response(
                domain=classification.domain,
                request_type=classification.intent,
                classification=classification,
                parsed_request=cleaned,
                message=f"The request was classified successfully, but the solver hit a problem: {exc}",
            )

        if explain and response.success and response.request_type != "Concept explanation":
            response.notes.append(explain_for_request(response.domain, classification.intent))
        return classification, parsed, response

    def _make_response(
        self,
        classification: ClassificationResult,
        parsed_request: str,
        *,
        request_type: str,
        formulas: list[str] | None = None,
        steps: list[str] | None = None,
        results: list[str] | None = None,
        interpretation: str = "",
        notes: list[str] | None = None,
        warnings: list[str] | None = None,
        follow_up: str = "",
        success: bool = True,
    ) -> SolverResponse:
        return SolverResponse(
            domain=classification.domain,
            request_type=request_type,
            confidence=classification.confidence,
            route_reason=classification.reason,
            parsed_request=parsed_request,
            formulas=formulas or [],
            steps=steps or [],
            results=results or [],
            interpretation=interpretation,
            notes=notes or [],
            warnings=warnings or [],
            follow_up=follow_up,
            success=success,
        )

    def _error_response(self, domain: str, request_type: str, classification: ClassificationResult, parsed_request: str, message: str) -> SolverResponse:
        return SolverResponse(
            domain=domain,
            request_type=request_type,
            confidence=classification.confidence,
            route_reason=classification.reason,
            parsed_request=parsed_request,
            results=[message],
            interpretation="The system made a best-effort interpretation but still needs a clearer or more complete chemistry prompt.",
            follow_up="Add the missing species, equation, data table, or units and try Analyze again.",
            success=False,
        )

    def _first_formula(self, text: str) -> str | None:
        for token in re.findall(r"[A-Z][A-Za-z0-9()^+\-]*", text):
            if token not in {"Time", "Calculate", "Balance", "Determine", "Explain", "Reaction"}:
                return token
        return None

    def _quantity_to_moles(self, mention: QuantityMention) -> float:
        if not mention.species:
            raise ValueError("A species formula is required for stoichiometric conversion.")
        molar_mass_value = core.molar_mass(mention.species)
        converted = core.convert_amount(mention.value, mention.unit, molar_mass_value)
        return converted["moles"]

    def _reaction_type(self, equation: str) -> str:
        normalized = equation.replace("->", "=")
        left, right = [side.strip() for side in normalized.split("=", maxsplit=1)]
        reactants = [core.strip_coefficient(item.strip())[1] for item in left.split("+") if item.strip()]
        products = [core.strip_coefficient(item.strip())[1] for item in right.split("+") if item.strip()]
        if any("O2" in item for item in reactants) and any("CO2" in item or "H2O" in item for item in products):
            return "Combustion"
        if len(reactants) == 1 and len(products) > 1:
            return "Decomposition"
        if len(reactants) > 1 and len(products) == 1:
            return "Synthesis"
        if len(reactants) == 2 and len(products) == 2:
            element_like = lambda species: species.isalpha() and species[0].isupper()
            if any(element_like(item) for item in reactants) and any(element_like(item) for item in products):
                return "Single displacement"
            return "Double displacement or exchange"
        return "General reaction pattern"

    def _handle_reaction(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        if not parsed.equation:
            return self._error_response(
                domain=DOMAIN_REACTION,
                request_type="Reaction analysis",
                classification=classification,
                parsed_request="No reaction equation detected",
                message="I detected reaction analysis, but I still need a full chemical equation to balance or inspect redox behavior.",
            )

        balanced_equation = core.balance_equation(parsed.equation)
        redox = core.analyze_redox(parsed.equation)
        reaction_type = self._reaction_type(balanced_equation)
        redox_detected = bool(redox["oxidation"] or redox["reduction"])

        steps = [
            f"Normalized equation: {redox['normalized']}",
            f"Balanced equation: {balanced_equation}",
            f"Reaction-type heuristic: {reaction_type}",
        ]
        if redox_detected:
            for element, start_species, start_state, end_species, end_state in redox["oxidation"]:
                steps.append(f"Oxidation: {element} changes from {start_state} in {start_species} to {end_state} in {end_species}.")
            for element, start_species, start_state, end_species, end_state in redox["reduction"]:
                steps.append(f"Reduction: {element} changes from {start_state} in {start_species} to {end_state} in {end_species}.")

        results = [
            f"Balanced equation: {balanced_equation}",
            f"Reaction type: {reaction_type}",
            f"Redox reaction: {'Yes' if redox_detected else 'No clear oxidation-state change detected'}",
        ]
        if redox["oxidizing_agent"] != "Not determined":
            results.append(f"Oxidizing agent: {redox['oxidizing_agent']}")
        if redox["reducing_agent"] != "Not determined":
            results.append(f"Reducing agent: {redox['reducing_agent']}")

        interpretation = (
            "Reaction analysis combines atom conservation with oxidation-state tracking. "
            "That lets the solver balance the equation, identify whether electrons are transferred, and describe the chemistry in a study-friendly way."
        )
        return self._make_response(
            classification,
            parsed_request=parsed.equation,
            request_type="Reaction balancing and analysis",
            formulas=["Atom conservation across reactants and products.", "Oxidation-state comparison for redox identification."],
            steps=steps,
            results=results,
            interpretation=interpretation,
            warnings=redox.get("warnings", []),
        )

    def _infer_limiting_equation(self, parsed: ParsedChemistryQuery) -> str | None:
        if parsed.equation:
            return core.balance_equation(parsed.equation)
        species = {mention.species for mention in parsed.quantity_mentions if mention.species}
        return COMMON_REACTION_HINTS.get(frozenset(species))

    def _handle_stoichiometry(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        lowered = parsed.normalized_text

        if "molar mass" in lowered:
            species = parsed.source_species or parsed.target_species or self._first_formula(question)
            if not species:
                return self._error_response(DOMAIN_STOICHIOMETRY, "Molar mass", classification, question, "I need a chemical formula to calculate molar mass.")
            value = core.molar_mass(species)
            return self._make_response(
                classification,
                parsed_request=f"Molar mass of {species}",
                request_type="Molar mass",
                steps=[f"Parsed species formula: {species}.", "Summed the atomic masses for all atoms in the formula."],
                results=[f"Molar mass({species}) = {format_number(value, digits=3)} g/mol"],
                interpretation="Molar mass converts between microscopic particle count and macroscopic mass, so it is the entry point for most stoichiometric calculations.",
            )

        if "limiting reagent" in lowered:
            equation = self._infer_limiting_equation(parsed)
            if not equation:
                return self._error_response(
                    DOMAIN_STOICHIOMETRY,
                    "Limiting reagent",
                    classification,
                    question,
                    "I detected a limiting-reagent problem, but I still need a balanced reaction or a recognizable reactant pair.",
                )
            if len(parsed.quantity_mentions) < 2:
                return self._error_response(DOMAIN_STOICHIOMETRY, "Limiting reagent", classification, question, "Please provide at least two reactant amounts with units.")
            coefficients, _ordered_species, reactant_terms, _product_terms = core.equation_coefficients(equation)
            reactant_species = [core.strip_coefficient(term)[1] for term in reactant_terms]
            extents: list[tuple[float, QuantityMention, float]] = []
            for mention in parsed.quantity_mentions:
                if mention.species not in reactant_species:
                    continue
                moles = self._quantity_to_moles(mention)
                extent = moles / coefficients[mention.species]
                extents.append((extent, mention, moles))
            if len(extents) < 2:
                return self._error_response(DOMAIN_STOICHIOMETRY, "Limiting reagent", classification, question, "The reactant quantities did not match the balanced reaction clearly enough.")
            limiting_extent, limiting_mention, _limiting_moles = min(extents, key=lambda item: item[0])
            excess_lines = []
            for extent, mention, moles in extents:
                excess_lines.append(f"{mention.species}: available moles = {format_number(moles)}, coefficient = {coefficients[mention.species]}, reaction extent = {format_number(extent)}")
            return self._make_response(
                classification,
                parsed_request=f"Limiting reagent in {equation}",
                request_type="Limiting reagent",
                formulas=["Reaction extent = available moles / stoichiometric coefficient"],
                steps=[f"Balanced equation used: {equation}", *excess_lines],
                results=[f"Limiting reagent: {limiting_mention.species}", f"Controlling reaction extent: {format_number(limiting_extent)}"],
                interpretation="The smallest stoichiometric extent determines how far the reaction can proceed, so that reactant is limiting.",
            )

        if "theoretical yield" in lowered:
            if not parsed.equation or not parsed.quantity_mentions:
                return self._error_response(
                    DOMAIN_STOICHIOMETRY,
                    "Theoretical yield",
                    classification,
                    question,
                    "I detected a theoretical-yield request, but I still need a balanced equation and at least one starting quantity.",
                )
            source = parsed.quantity_mentions[0]
            target_species = parsed.target_species
            if not target_species:
                _coefficients, _ordered, _reactants, products = core.equation_coefficients(parsed.equation)
                target_species = core.strip_coefficient(products[0])[1] if products else None
            if not source.species or not target_species:
                return self._error_response(DOMAIN_STOICHIOMETRY, "Theoretical yield", classification, question, "I need both a source species and a target product species.")
            data = core.stoichiometry_from_equation(parsed.equation, source.species, source.value, source.unit, target_species)
            return self._make_response(
                classification,
                parsed_request=f"{source.value} {source.unit} {source.species} -> theoretical yield of {target_species}",
                request_type="Theoretical yield",
                steps=[
                    f"Balanced equation: {data['balanced_equation']}",
                    f"Converted {source.species} to moles: {format_number(data['source_moles'])}",
                    f"Applied coefficient ratio {data['source_coefficient']}:{data['target_coefficient']}.",
                ],
                results=[
                    f"Target moles of {target_species}: {format_number(data['target_moles'])}",
                    f"Theoretical mass of {target_species}: {format_number(data['target_grams'])} g",
                    f"Target particles: {format_number(data['target_particles'])}",
                ],
                interpretation="Theoretical yield assumes the source reactant is fully converted according to the balanced mole ratio.",
            )

        if parsed.quantity_mentions and parsed.target_unit:
            mention = parsed.quantity_mentions[0]
            if not mention.species:
                return self._error_response(DOMAIN_STOICHIOMETRY, "Amount conversion", classification, question, "I need a chemical species formula for the conversion.")
            converted = core.convert_amount(mention.value, mention.unit, core.molar_mass(mention.species))
            target_value = converted["grams" if parsed.target_unit == "g" else "moles" if parsed.target_unit == "mol" else "particles"]
            target_label = "g" if parsed.target_unit == "g" else "mol" if parsed.target_unit == "mol" else "particles"
            return self._make_response(
                classification,
                parsed_request=f"{mention.value} {mention.unit} of {mention.species} to {target_label}",
                request_type="Amount conversion",
                steps=[
                    f"Molar mass({mention.species}) = {format_number(core.molar_mass(mention.species), digits=3)} g/mol",
                    "Converted the source amount to the full grams / moles / particles set.",
                ],
                results=[f"{mention.value} {mention.unit} {mention.species} = {format_number(target_value)} {target_label}"],
                interpretation="Stoichiometric amount conversion moves through the mole concept even when the requested answer is grams or particles.",
            )

        return self._error_response(
            DOMAIN_STOICHIOMETRY,
            "Stoichiometry",
            classification,
            question,
            "I detected stoichiometry, but I still need a clearer target such as molar mass, a unit conversion, a limiting-reagent setup, or a theoretical-yield statement.",
        )

    def _half_reaction_text(self, key: str, *, oxidation: bool = False) -> str:
        details = core.HALF_CELL_DETAILS[key]
        electrons = core.HALF_CELL_ELECTRONS.get(key, 1)
        solution = details["solution"].replace("(aq)", "").strip()
        electrode = details["electrode"].replace("(s)", "").strip()
        if oxidation:
            return f"{electrode} -> {solution} + {electrons}e-"
        return f"{solution} + {electrons}e- -> {electrode}"

    def _cell_from_parsed(self, parsed: ParsedChemistryQuery) -> tuple[str, str, str]:
        if len(parsed.half_cell_keys) >= 2 and parsed.cell_notation:
            anode_key, cathode_key = parsed.half_cell_keys[:2]
            return anode_key, cathode_key, "Used the order of the cell notation: left side as anode and right side as cathode."
        if len(parsed.half_cell_keys) >= 2:
            key_a, key_b = parsed.half_cell_keys[:2]
            if core.STANDARD_POTENTIALS[key_a] >= core.STANDARD_POTENTIALS[key_b]:
                return key_b, key_a, "Compared standard reduction potentials and selected the larger value as the cathode."
            return key_a, key_b, "Compared standard reduction potentials and selected the larger value as the cathode."
        raise ValueError("I need two recognizable half-cells or a standard cell notation to solve the electrochemistry request.")

    def _handle_electrochemistry(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        anode_key, cathode_key, selection_reason = self._cell_from_parsed(parsed)
        e_anode = core.STANDARD_POTENTIALS[anode_key]
        e_cathode = core.STANDARD_POTENTIALS[cathode_key]
        e_cell = e_cathode - e_anode
        electrons = math.lcm(core.HALF_CELL_ELECTRONS.get(anode_key, 1), core.HALF_CELL_ELECTRONS.get(cathode_key, 1))
        delta_g = -electrons * FARADAY_CONSTANT * e_cell
        spontaneous = e_cell > 0

        results = [
            f"Anode: {anode_key}",
            f"Cathode: {cathode_key}",
            f"E°cell = {format_number(e_cell)} V",
            f"Spontaneous under standard conditions: {'Yes' if spontaneous else 'No'}",
            f"DeltaG° = {format_number(delta_g)} J/mol",
        ]
        if parsed.q_value is not None:
            nernst_value = core.calc_nernst(e_cell, electrons, parsed.q_value)
            results.append(f"Nernst-adjusted E = {format_number(nernst_value)} V for Q = {format_number(parsed.q_value)}")

        return self._make_response(
            classification,
            parsed_request=f"{anode_key} || {cathode_key}",
            request_type="Electrochemical cell analysis",
            formulas=["E°cell = E°cathode - E°anode", "DeltaG° = -nFE°cell"],
            steps=[
                selection_reason,
                f"Cathode reduction potential: {cathode_key} = {format_number(e_cathode)} V",
                f"Anode reduction potential: {anode_key} = {format_number(e_anode)} V",
                f"Reduction half-reaction: {self._half_reaction_text(cathode_key)}",
                f"Oxidation half-reaction: {self._half_reaction_text(anode_key, oxidation=True)}",
            ],
            results=results,
            interpretation="The cell potential compares the driving force for reduction at the cathode against oxidation at the anode. A positive E°cell means the galvanic cell is thermodynamically favorable.",
        )

    def _handle_kinetics(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        lowered = parsed.normalized_text
        if classification.intent == "half_life" or "half-life" in lowered or "half life" in lowered:
            if parsed.order is None:
                return self._error_response(DOMAIN_KINETICS, "Half-life", classification, question, "I detected a half-life problem, but I still need the reaction order.")
            if parsed.k_value is None:
                return self._error_response(DOMAIN_KINETICS, "Half-life", classification, question, "I detected a half-life problem, but I still need the rate constant k.")
            result = calculate_half_life(parsed.order, parsed.k_value, parsed.initial_concentration)
            return self._make_response(
                classification,
                parsed_request=f"{['zero', 'first', 'second'][parsed.order]}-order half-life",
                request_type="Half-life calculation",
                formulas=[result.formula],
                steps=[f"Parsed reaction order: {result.order}", f"Substitution: {result.substitution}"],
                results=[f"t1/2 = {format_number(result.value)} time units"],
                interpretation=result.dependency_note,
            )

        if parsed.time_data:
            result = detect_reaction_order(parsed.time_data)
            best = result.best_fit
            comparison_lines = [
                f"{fit.name}: plot {fit.transform_label}, slope = {format_number(fit.regression.slope)}, intercept = {format_number(fit.regression.intercept)}, R^2 = {fit.regression.r_squared:.5f}"
                for fit in result.fits.values()
            ]
            return self._make_response(
                classification,
                parsed_request=f"{len(parsed.time_data)} concentration-time points",
                request_type="Reaction-order detection",
                formulas=[
                    "[A]t = [A]0 - kt",
                    "ln[A]t = ln[A]0 - kt",
                    "1/[A]t = 1/[A]0 + kt",
                ],
                steps=comparison_lines,
                results=[
                    f"Best-fit order: {best.name}",
                    f"Most linear plot: {best.transform_label}",
                    f"Inferred k: {format_number(best.inferred_k)}",
                    f"R^2 = {best.regression.r_squared:.5f}",
                ],
                interpretation="The correct integrated rate law makes its transformed plot as linear as possible, so the highest R^2 identifies the most likely order.",
            )

        if parsed.trial_data:
            normalized_trials: list[dict[str, float]] = []
            reactants: list[str] = []
            for trial in parsed.trial_data:
                normalized_trial: dict[str, float] = {}
                for key, value in trial.items():
                    if key.lower() == "rate":
                        normalized_trial["rate"] = value
                    else:
                        clean_key = key.strip("[]")
                        normalized_trial[clean_key] = value
                        if clean_key not in reactants:
                            reactants.append(clean_key)
                normalized_trials.append(normalized_trial)
            result = infer_rate_law_from_trials(normalized_trials, reactants)
            return self._make_response(
                classification,
                parsed_request=f"{len(normalized_trials)} experimental trials",
                request_type="Rate-law inference",
                formulas=[result.expression],
                steps=[
                    f"Order in {reactant}: {format_order(result.display_orders[reactant])} (raw fit {format_order(result.raw_orders[reactant])})"
                    for reactant in result.reactants
                ],
                results=[
                    f"Rate law: {result.expression}",
                    f"Overall order: {format_order(result.overall_order)}",
                    f"Rate constant k: {format_number(result.rate_constant)}",
                    f"Fit quality (R^2): {result.log_r_squared:.5f}",
                ],
                interpretation="The logarithmic fit compares how rate changes with each reactant concentration and infers the experimentally supported order for each reactant.",
            )

        return self._make_response(
            classification,
            parsed_request="Kinetics concept explanation",
            request_type="Concept explanation",
            results=[explain_concept(question, domain=DOMAIN_KINETICS)],
            interpretation="The kinetics route was selected because the question focused on rate behavior, order, half-life, or concentration-time trends.",
        )

    def _extract_named_value(self, text: str, label: str) -> float | None:
        match = re.search(rf"\b{label}\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)", text, flags=re.IGNORECASE)
        return parse_number(match.group(1)) if match else None

    def _strong_preset_for_formula(self, formula: str | None) -> str | None:
        if not formula:
            return None
        if formula in STRONG_ACID_PRESETS:
            return STRONG_ACID_PRESETS[formula]
        if formula in STRONG_BASE_PRESETS:
            return STRONG_BASE_PRESETS[formula]
        return None

    def _handle_acid_base(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        lowered = parsed.normalized_text

        if parsed.ph_value is not None and ("[h+]" in lowered or "h+" in lowered):
            h_conc = 10 ** (-parsed.ph_value)
            return self._make_response(
                classification,
                parsed_request=f"[H+] from pH = {parsed.ph_value}",
                request_type="pH conversion",
                formulas=["[H+] = 10^(-pH)"],
                steps=[f"Substituted pH = {parsed.ph_value} into [H+] = 10^(-pH)."],
                results=[f"[H+] = {format_number(h_conc)} M"],
                interpretation="Hydrogen-ion concentration decreases logarithmically as pH increases.",
            )

        if parsed.poh_value is not None and ("[oh-]" in lowered or "oh-" in lowered):
            oh_conc = 10 ** (-parsed.poh_value)
            return self._make_response(
                classification,
                parsed_request=f"[OH-] from pOH = {parsed.poh_value}",
                request_type="pOH conversion",
                formulas=["[OH-] = 10^(-pOH)"],
                steps=[f"Substituted pOH = {parsed.poh_value} into [OH-] = 10^(-pOH)."],
                results=[f"[OH-] = {format_number(oh_conc)} M"],
                interpretation="Hydroxide concentration is the direct antilog of the pOH value.",
            )

        if "ph" in lowered and parsed.concentration_mentions:
            concentration_mention = parsed.concentration_mentions[0]
            formula = concentration_mention.species or self._first_formula(question)
            preset = self._strong_preset_for_formula(formula)
            if preset:
                data = core.strong_acid_base_profile(preset, concentration_mention.value)
                return self._make_response(
                    classification,
                    parsed_request=f"pH of {concentration_mention.value} M {formula}",
                    request_type="Strong acid/base pH",
                    formulas=["pH = -log[H+]", "pOH = -log[OH-]"],
                    steps=[
                        f"Recognized {formula} as preset {preset}.",
                        f"Active ion concentration = {format_number(data['active_concentration'])} M",
                    ],
                    results=[
                        f"pH = {format_number(data['ph'])}",
                        f"pOH = {format_number(data['poh'])}",
                        f"[H+] = {format_number(data['h_concentration'])} M",
                        f"[OH-] = {format_number(data['oh_concentration'])} M",
                    ],
                    interpretation="For strong acids and bases, the active ion concentration is governed mainly by stoichiometric dissociation in water.",
                )

        if "buffer" in lowered or ("ka" in lowered and len(parsed.concentration_mentions) >= 2):
            ka_value = self._extract_named_value(question, "ka")
            if ka_value is None or len(parsed.concentration_mentions) < 2:
                return self._error_response(DOMAIN_ACID_BASE, "Buffer pH", classification, question, "I detected a buffer-style problem, but I still need Ka plus acid and base concentrations.")
            acid_conc = parsed.concentration_mentions[0].value
            base_conc = parsed.concentration_mentions[1].value
            data = core.buffer_profile(ka_value, acid_conc, base_conc)
            return self._make_response(
                classification,
                parsed_request=f"Buffer with Ka = {ka_value}",
                request_type="Buffer pH",
                formulas=["pH = pKa + log([base]/[acid])"],
                steps=[
                    f"Computed pKa = {format_number(data['pka'])}.",
                    f"Used acid concentration = {format_number(acid_conc)} M and base concentration = {format_number(base_conc)} M.",
                ],
                results=[f"pH = {format_number(data['ph'])}", f"pOH = {format_number(data['poh'])}"],
                interpretation="The Henderson-Hasselbalch form is appropriate when both weak acid and conjugate base concentrations are provided.",
            )

        return self._make_response(
            classification,
            parsed_request="Acid-base concept explanation",
            request_type="Concept explanation",
            results=[explain_concept(question, domain=DOMAIN_ACID_BASE)],
            interpretation="The acid-base route was selected because the question focused on pH, pOH, hydrogen ions, hydroxide ions, or acid/base theory.",
        )

    def _custom_molar_solubility(self, salt_name: str, ksp_value: float) -> dict[str, float]:
        data = core.ksp_species_data(salt_name)
        cation_coeff = data["cation_coeff"]
        anion_coeff = data["anion_coeff"]
        denominator = (cation_coeff ** cation_coeff) * (anion_coeff ** anion_coeff)
        solubility = (ksp_value / denominator) ** (1.0 / (cation_coeff + anion_coeff))
        enriched = dict(data)
        enriched["ksp"] = ksp_value
        enriched["molar_solubility"] = solubility
        enriched["cation_equilibrium"] = cation_coeff * solubility
        enriched["anion_equilibrium"] = anion_coeff * solubility
        return enriched

    def _handle_solubility(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        lowered = parsed.normalized_text
        salt_name = parsed.salt_name
        if not salt_name and classification.intent != "common_ion_effect":
            return self._make_response(
                classification,
                parsed_request="Solubility concept explanation",
                request_type="Concept explanation",
                results=[explain_concept(question, domain=DOMAIN_SOLUBILITY)],
                interpretation="No explicit Ksp preset was detected, so the solver returned a study explanation.",
            )

        if "precipitate" in lowered or "precipitation" in lowered:
            data = core.ksp_species_data(salt_name)
            concentration_map = {mention.species: mention.value for mention in parsed.concentration_mentions if mention.species}
            cation = concentration_map.get(data["cation"])
            anion = concentration_map.get(data["anion"])
            if cation is None or anion is None:
                return self._error_response(
                    DOMAIN_SOLUBILITY,
                    "Precipitation test",
                    classification,
                    question,
                    f"I detected a precipitation question for {salt_name}, but I still need both {data['cation']} and {data['anion']} concentrations.",
                )
            profile = core.precipitation_profile(salt_name, cation, anion)
            return self._make_response(
                classification,
                parsed_request=f"Precipitation test for {salt_name}",
                request_type="Precipitation prediction",
                formulas=["Compare Qsp with Ksp"],
                steps=[
                    f"Computed Qsp = {format_number(profile['qsp'])}.",
                    f"Reference Ksp = {format_number(profile['ksp'])}.",
                ],
                results=[f"Status: {profile['status']}", profile["prediction"]],
                interpretation="If Qsp exceeds Ksp, the solution is supersaturated and precipitation is expected.",
            )

        if "common ion" in lowered and salt_name:
            if not parsed.common_ion_side:
                return self._error_response(DOMAIN_SOLUBILITY, "Common-ion effect", classification, question, "I detected a common-ion question, but I still need the identity and concentration of the common ion.")
            concentration = next((mention.value for mention in parsed.concentration_mentions if mention.species == parsed.common_ion_species), None)
            if concentration is None:
                return self._error_response(DOMAIN_SOLUBILITY, "Common-ion effect", classification, question, "I detected the common-ion side, but the common-ion concentration is still missing.")
            profile = core.common_ion_solubility(salt_name, parsed.common_ion_side, concentration)
            return self._make_response(
                classification,
                parsed_request=f"Common-ion solubility for {salt_name}",
                request_type="Common-ion effect",
                formulas=["Ksp remains constant while the added common ion suppresses dissolution."],
                steps=[f"Common-ion side: {parsed.common_ion_side}", f"Common-ion concentration: {format_number(concentration)} M"],
                results=[f"Molar solubility = {format_number(profile['molar_solubility'])} M"],
                interpretation="The common ion shifts the dissolution equilibrium toward the solid, lowering the molar solubility.",
            )

        if "solubility" in lowered or "ksp" in lowered:
            data = self._custom_molar_solubility(salt_name, parsed.ksp_value) if parsed.ksp_value is not None else core.molar_solubility(salt_name)
            return self._make_response(
                classification,
                parsed_request=f"Solubility of {salt_name}",
                request_type="Molar solubility",
                formulas=["Ksp = [cation]^m [anion]^n"],
                steps=[
                    f"Dissolution model: {data['equation']}",
                    f"Ksp used: {format_number(data['ksp'])}",
                ],
                results=[
                    f"Molar solubility = {format_number(data['molar_solubility'])} M",
                    f"{data['cation']} equilibrium = {format_number(data['cation_equilibrium'])} M",
                    f"{data['anion']} equilibrium = {format_number(data['anion_equilibrium'])} M",
                ],
                interpretation="Molar solubility is the amount of salt that dissolves while still satisfying the Ksp expression for the dissolution stoichiometry.",
            )

        return self._make_response(
            classification,
            parsed_request="Solubility concept explanation",
            request_type="Concept explanation",
            results=[explain_concept(question, domain=DOMAIN_SOLUBILITY)],
            interpretation="The solubility route was selected because the question referenced Ksp, solubility, precipitation, or common-ion behavior.",
        )

    def _handle_concept(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        return self._make_response(
            classification,
            parsed_request="Concept explanation",
            request_type="Concept explanation",
            results=[explain_concept(question, domain=classification.domain)],
            interpretation="The system selected explanation mode because the prompt was primarily conceptual or theory-focused.",
        )

    def _handle_fallback(self, question: str, parsed: ParsedChemistryQuery, classification: ClassificationResult, *, explain: bool) -> SolverResponse:
        return self._make_response(
            classification,
            parsed_request="General chemistry interpretation",
            request_type="General interpretation",
            results=[
                "I could not classify this question with high confidence, so I used a general chemistry interpretation path.",
                explain_concept(question, domain=DOMAIN_FALLBACK),
            ],
            interpretation="Try adding a formula, equation, numerical value, or a clearer keyword such as pH, rate law, E cell, Ksp, or moles for a more specific route.",
            follow_up="Examples: 'Balance Fe + O2 = Fe2O3', 'Find pH of 0.01 M HCl', or 'What is the half-life for a first-order reaction with k = 5.7e-4 s^-1?'",
        )


__all__ = ["ChemistryRouter", "SolverResponse"]
