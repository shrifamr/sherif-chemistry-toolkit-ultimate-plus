from __future__ import annotations

from .kinetics import guide_text as kinetics_guide_text
from .kinetics import study_explanation_text as kinetics_study_text


def explain_concept(query: str, domain: str | None = None) -> str:
    lowered = query.lower()

    if "kinetics" in lowered and "thermodynamics" in lowered:
        return (
            "Kinetics explains how fast a reaction proceeds and how the rate changes with concentration, temperature, catalysts, and time. "
            "Thermodynamics explains whether a process is energetically favorable by comparing initial and final energy states. "
            "A reaction can be thermodynamically favorable but still slow if its activation barrier is high."
        )

    if "rate decrease" in lowered or "reaction rate decreases" in lowered or "slows down" in lowered:
        return kinetics_study_text()

    if "first-order half-life" in lowered or "first order half-life" in lowered:
        return (
            "First-order half-life stays constant because the rate at any moment is proportional to the amount of reactant still present. "
            "The system loses the same fraction, not the same absolute amount, in equal time intervals. "
            "That is why the mathematical result t1/2 = 0.693 / k does not include the initial concentration."
        )

    if "order" in lowered and "coefficient" in lowered:
        return (
            "Stoichiometric coefficients describe the overall balanced equation, while reaction order is determined experimentally from the mechanism. "
            "If a reaction proceeds in several elementary steps, the measured rate law reflects the slow or rate-controlling steps rather than the final balanced coefficients. "
            "That is why order is not always equal to coefficient."
        )

    if "strong" in lowered and "weak" in lowered and "acid" in lowered:
        return (
            "A strong acid ionizes essentially completely in water, so its hydrogen-ion concentration is controlled mainly by the analytical concentration. "
            "A weak acid ionizes only partially and establishes an equilibrium, so Ka is needed to predict pH accurately. "
            "Strength refers to ionization extent, not simply how concentrated the solution is."
        )

    if "common ion" in lowered:
        return (
            "The common-ion effect shifts a dissolution equilibrium toward the undissolved solid when one of the ions is already present in solution. "
            "As the common-ion concentration rises, the molar solubility drops because the equilibrium must satisfy the same Ksp value."
        )

    if "anode" in lowered and "cathode" in lowered:
        return (
            "The anode is the electrode where oxidation occurs, and the cathode is the electrode where reduction occurs. "
            "In a spontaneous galvanic cell, electrons flow from anode to cathode through the external circuit. "
            "The electrode with the higher reduction potential acts as the cathode under standard conditions."
        )

    if "spontaneous" in lowered or "e cell" in lowered or "cell potential" in lowered:
        return (
            "A galvanic cell is spontaneous when Ecell is positive. "
            "Because DeltaG = -nFE, a positive cell potential makes DeltaG negative, which is the thermodynamic sign of spontaneity."
        )

    if "limiting reagent" in lowered:
        return (
            "The limiting reagent is the reactant that can produce the least amount of product after stoichiometric coefficients are considered. "
            "It is identified by converting each reactant amount into a common stoichiometric basis, usually available moles divided by its coefficient in the balanced equation."
        )

    if domain == "Kinetics":
        return kinetics_guide_text()

    if domain == "Electrochemistry":
        return (
            "Electrochemistry connects redox chemistry to electrical energy. "
            "Cell potential compares the tendency of one half-cell to be reduced relative to another, and the difference between cathode and anode reduction potentials gives Ecell."
        )

    if domain == "Stoichiometry":
        return (
            "Stoichiometry uses the mole concept to connect measurable quantities such as mass, particles, and volume to balanced chemical equations. "
            "Once a reaction is balanced, coefficients become mole ratios that let us convert from one substance to another."
        )

    if domain == "Acid-Base":
        return (
            "Acid-base calculations revolve around the relationship between hydrogen ions, hydroxide ions, and equilibrium strength. "
            "For strong acids and bases, concentration often gives pH directly, while weak systems require Ka, Kb, or buffer relationships."
        )

    if domain == "Solubility":
        return (
            "Solubility equilibria compare how much solid dissolves with how strongly the dissolved ions are favored thermodynamically. "
            "Ksp defines the equilibrium limit, and comparing Qsp with Ksp tells us whether more solid dissolves or precipitates."
        )

    return (
        "Chemistry questions are often solved by identifying the governing topic first, extracting the meaningful quantities, and then applying the correct physical law or equilibrium relationship. "
        "If the prompt is conceptual, a good explanation should connect the formula to the underlying molecular behavior."
    )


def explain_for_request(domain: str, intent: str) -> str:
    if domain == "Kinetics" and intent in {"half_life", "reaction_order", "rate_law"}:
        return kinetics_study_text()
    if domain == "Kinetics":
        return kinetics_guide_text()
    if domain == "Electrochemistry":
        return (
            "The electrochemical route compares competing reduction tendencies. "
            "After identifying the cathode and anode, Ecell is found from E(cathode) - E(anode), and the sign tells us whether the cell runs spontaneously."
        )
    if domain == "Stoichiometry":
        return (
            "The stoichiometric route first converts the measured quantity to moles, then applies balanced-equation coefficients, and finally converts to the requested unit if needed."
        )
    if domain == "Acid-Base":
        return (
            "The acid-base route identifies whether the question is driven by direct concentration, pH/pOH conversion, or equilibrium constants such as Ka or Kb."
        )
    if domain == "Solubility":
        return (
            "The solubility route checks whether the question asks for equilibrium solubility, Qsp versus Ksp comparison, or common-ion suppression of dissolution."
        )
    if domain == "General Reaction Analysis":
        return (
            "The reaction-analysis route checks equation structure, atom conservation, oxidation-state changes, and whether the chemistry suggests synthesis, combustion, displacement, or another reaction pattern."
        )
    return explain_concept(intent, domain=domain)


__all__ = ["explain_concept", "explain_for_request"]
