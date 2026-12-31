"""Example plugin demonstrating how contributors add new calculators without touching core."""
from __future__ import annotations

from sherif_chemistry_toolkit.core.plugins import CalculatorPlugin


def _total_hardness(values: dict[str, float]) -> str:
    ca_mg_l = values["Ca"]
    mg_mg_l = values["Mg"]
    if ca_mg_l < 0 or mg_mg_l < 0:
        raise ValueError("Ca and Mg concentrations cannot be negative.")
    # Standard formula: Hardness (mg/L as CaCO3) = 2.497*[Ca] + 4.118*[Mg]
    hardness = 2.497 * ca_mg_l + 4.118 * mg_mg_l
    if hardness < 60:
        classification = "Soft"
    elif hardness < 120:
        classification = "Moderately hard"
    elif hardness < 180:
        classification = "Hard"
    else:
        classification = "Very hard"
    return f"Total hardness = {hardness:.2f} mg/L as CaCO3 ({classification})"


REGISTER_PLUGINS = (
    CalculatorPlugin(
        plugin_id="water_total_hardness",
        name="Total Water Hardness (as CaCO3)",
        category="Water Treatment",
        description="Calculates total water hardness from dissolved Ca²⁺ and Mg²⁺ in mg/L.",
        inputs=(("Ca", "Calcium Ca²⁺ (mg/L)"), ("Mg", "Magnesium Mg²⁺ (mg/L)")),
        compute=_total_hardness,
        assumptions="Uses molar mass ratios CaCO3/Ca = 2.497 and CaCO3/Mg = 4.118; ignores Fe/Mn hardness.",
    ),
)
