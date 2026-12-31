"""Pure-Python specialty metadata, concepts, calculators, and references (no GUI)."""
from __future__ import annotations

SPECIALTIES = {
    "organic": {
        "title": "Organic Chemistry",
        "subtitle": "Structure, nomenclature, functional groups, mechanisms, and reaction patterns.",
        "folders": ("Organic chemistry",),
        "concepts": (
            ("Structure and bonding", "Carbon forms four covalent bonds. Compare sp³, sp² and sp hybridization, sigma and pi bonds, polarity, and how structure controls physical properties and reactivity."),
            ("Functional groups", "Recognize alkanes, alkenes, alkynes, aromatic rings, haloalkanes, alcohols, ethers, aldehydes, ketones, carboxylic acids, esters, amides, amines, and nitriles. The functional group is the first clue to likely reactions."),
            ("Naming and isomerism", "Choose the parent chain containing the principal functional group and multiple bonds, number it by the lowest appropriate locants, then name substituents alphabetically. Distinguish constitutional, geometric (E/Z), and optical stereoisomers."),
            ("Reaction language", "Track electron movement with curved arrows. Nucleophiles donate an electron pair; electrophiles accept one. Compare substitution, addition, elimination, and rearrangement by substrate, reagent, solvent, and conditions."),
            ("Hydrocarbons and aromaticity", "Alkanes commonly undergo radical substitution; alkenes and alkynes undergo electrophilic addition; aromatic rings favor substitution that preserves aromatic stabilization. Mark regioselectivity and stereochemical outcomes."),
            ("Oxygen and nitrogen chemistry", "Alcohol oxidation depends on alcohol class and reagent. Carbonyls undergo nucleophilic addition; carboxylic acid derivatives undergo nucleophilic acyl substitution. Amines act as bases and nucleophiles; compare their basicity and substitution."),
            ("Spectroscopic identification", "Use IR functional-group regions first, then combine molecular formula/DBE with proton and carbon NMR environments and integrations. A single peak rarely proves a structure; check that every signal fits."),
            ("Study workflow", "For each reaction, write the starting functional group, reagent role, product functional group, mechanism family, and conditions. Confirm atom balance and stereochemistry before accepting a proposed product."),
        ),
        "calculators": (
            {"id": "formula_mass", "name": "Molecular formula molar mass", "inputs": (("formula", "Formula (example C6H6O)"),), "help": "Supports all 118 element symbols, nested parentheses/square brackets, positive subscripts, and hydrate dots (CuSO4·5H2O). Isotope labels, charges, and leading coefficients are not accepted."},
            {"id": "dbe", "name": "Degree of unsaturation (DBE)", "inputs": (("C", "Carbon atoms"), ("H", "Hydrogen atoms"), ("N", "Nitrogen atoms"), ("X", "Halogen atoms: F + Cl + Br + I")), "help": "DBE = (2C + 2 + N - H - X) / 2. Oxygen and sulfur do not enter this expression."},
        ),
        "note": "Reaction outcomes depend on reagents, solvent, temperature, and substrate. Use the course lecture and verify mechanisms before applying a reaction to an unfamiliar compound.",
    },
    "analytical": {
        "title": "Analytical Chemistry",
        "subtitle": "Classical quantitative analysis, concentration units, titration, redox, and gravimetry.",
        "folders": ("Analytical Laboratory", "Classical method of analysis"),
        "concepts": (
            ("Measurement quality", "Separate accuracy from precision. Record significant figures, identify the measurand and sample basis, and consider blank correction, calibration, sampling, and uncertainty."),
            ("Concentration units", "Molarity is mol solute per litre of solution; molality is mol per kilogram of solvent; mass percent is mass fraction times 100; ppm is a mass ratio that is approximately mg/L only for dilute aqueous solutions."),
            ("Volumetric analysis", "A titration uses a known titrant and a measured stoichiometric reaction. Standardize solutions when necessary, rinse burettes with titrant, remove air bubbles, read the meniscus consistently, and use concordant titres."),
            ("Equivalence and endpoint", "The equivalence point is stoichiometric; the endpoint is the observed indicator or instrument change. Select an indicator whose transition range matches the steep part of the titration curve."),
            ("Acid-base and redox titration", "Balance the reaction first, including electron transfer for redox. Convert each measured volume to litres before calculating moles, then apply the balanced mole ratio."),
            ("Complexometric analysis", "EDTA commonly forms 1:1 complexes with metal ions. Control pH with a buffer and choose an indicator that changes near the equivalence point; masking agents may be needed for interferences."),
            ("Gravimetric analysis", "Precipitate the analyte quantitatively, digest, filter, wash, dry or ignite to a defined composition, cool in a desiccator, and weigh to constant mass. Include the analyte-to-precipitate stoichiometric factor."),
            ("Errors and reporting", "Check reagent purity, glassware calibration, temperature, contamination, incomplete reaction, coprecipitation, and endpoint overshoot. Report units, reaction basis, significant figures, and assumptions."),
        ),
        "calculators": (
            {"id": "molarity", "name": "Molarity from moles and volume", "inputs": (("n", "Amount of solute (mol)"), ("V", "Final solution volume (mL)")), "help": "M = n / V(L). Enter final solution volume, not the solvent volume."},
            {"id": "dilution", "name": "Dilution", "inputs": (("C1", "Initial concentration"), ("V1", "Initial volume (mL)"), ("C2", "Target concentration")), "help": "V₂ = C₁V₁ / C₂. Concentration units must match; volume is returned in mL."},
            {"id": "titration", "name": "Unknown concentration by titration", "inputs": (("Mt", "Titrant molarity (mol/L)"), ("Vt", "Titrant volume (mL)"), ("Vu", "Unknown aliquot volume (mL)"), ("nu", "Unknown coefficient in balanced reaction"), ("nt", "Titrant coefficient in balanced reaction")), "help": "M_unknown = M_titrant × V_titrant × ν_unknown / (V_unknown × ν_titrant). Use coefficients from the balanced reaction."},
            {"id": "gravimetry", "name": "Gravimetric analyte mass percent", "inputs": (("ms", "Original sample mass (g)"), ("mp", "Dry precipitate mass (g)"), ("Ma", "Analyte molar mass (g/mol)"), ("Mp", "Precipitate molar mass (g/mol)"), ("na", "Analyte coefficient in balanced relation"), ("np", "Precipitate coefficient in balanced relation")), "help": "% analyte = precipitate mass × (ν_analyte M_analyte)/(ν_precipitate M_precipitate) ÷ sample mass × 100."},
        ),
        "note": "Calculators assume the reaction is complete and the stated stoichiometric coefficients and chemical forms are correct. Follow the lab protocol for reagent handling and waste disposal.",
    },
    "petroleum": {
        "title": "Petroleum Chemistry",
        "subtitle": "Crude oil, refining, fuel quality, laboratory properties, and biofuels.",
        "folders": ("Petroleum chemistry and biofuel", "Lab Petroleum"),
        "concepts": (
            ("Crude petroleum", "Crude oil is a mixture of hydrocarbons with sulfur-, nitrogen-, oxygen-, and metal-containing compounds. Composition varies by source and controls processing needs, product yields, and environmental treatment."),
            ("Refining sequence", "Atmospheric and vacuum distillation separate fractions mainly by boiling range. Conversion processes such as cracking, reforming, and isomerization change molecular structure; treating removes or reduces unwanted impurities."),
            ("Density and API gravity", "API gravity describes petroleum relative to water at the specified reference temperature: °API = 141.5/SG₆₀°F - 131.5. Lower specific gravity means higher API gravity; temperature basis must be stated."),
            ("Volatility and safety tests", "Vapor pressure describes volatility under a defined test. Flash point is the lowest test temperature at which vapour flashes momentarily; fire point is the temperature at which burning continues. These are test-method dependent."),
            ("Low-temperature flow", "Cloud point marks the appearance of wax crystals; pour point is the lowest temperature at which a sample still flows under the specified test. They describe different behaviors and are not interchangeable."),
            ("Fuel ignition quality", "Octane rating indicates resistance to knock in spark-ignition engines. Cetane number relates to ignition quality in compression-ignition fuels. Neither is a direct measure of energy content."),
            ("Aniline point and acidity", "Aniline point is a compatibility-based indicator associated with aromatic content and solvency; method and blend composition matter. Acid value quantifies neutralization demand and is commonly reported as mg KOH per gram of sample."),
            ("Biofuels and emulsions", "Compare feedstock, conversion route, composition, stability, water content, and compatibility when evaluating biofuels. Emulsions depend on phase composition, mixing, temperature, and surface-active components."),
        ),
        "calculators": (
            {"id": "api_from_sg", "name": "API gravity from specific gravity", "inputs": (("sg", "Specific gravity at 60 °F"),), "help": "°API = 141.5 / SG₆₀°F - 131.5. Use the reference-temperature corrected specific gravity."},
            {"id": "sg_from_api", "name": "Specific gravity from API gravity", "inputs": (("api", "API gravity (°API)"),), "help": "SG₆₀°F = 141.5 / (°API + 131.5)."},
            {"id": "temp_c_f", "name": "Temperature conversion (°C to °F)", "inputs": (("c", "Temperature (°C)"),), "help": "°F = (9/5 × °C) + 32. This is a unit conversion, not a laboratory method correction."},
            {"id": "acid_value", "name": "Acid value", "inputs": (("V", "KOH titrant volume (mL)"), ("N", "KOH normality (eq/L)"), ("m", "Sample mass (g)"), ("B", "Blank volume (mL; enter 0 if none)")), "help": "Acid value = (V - B) × N × 56.1 / sample mass, reported as mg KOH/g."},
        ),
        "note": "Petroleum properties depend on the referenced ASTM/IP test method, sample conditioning, and temperature. Use the method specified in your laboratory handout; calculators here do not replace it.",
    },
    "thermodynamics": {
        "title": "Thermodynamics",
        "subtitle": "Energy, heat, work, state functions, entropy, Gibbs energy, and process calculations.",
        "folders": ("Thermodynamics",),
        "concepts": (
            ("System and state", "Define the system, surroundings, boundary, and sign convention. State variables include temperature, pressure, volume, and composition; heat and work describe energy transfer, not properties stored in a state."),
            ("First law", "Energy is conserved. With the chemistry convention ΔU = q + w, q is positive when heat enters the system and w is positive when work is done on it. State your convention before using signs."),
            ("Heat capacity and calorimetry", "For a temperature interval with approximately constant heat capacity, q = m c ΔT. In an isolated calorimeter, heat lost by one part is balanced by heat gained by the others, subject to the apparatus calibration."),
            ("Ideal gases and work", "Use PV = nRT with consistent units and absolute temperature. For pressure-volume work, the expression and sign depend on whether pressure is constant or the process is reversible; write the path assumptions."),
            ("Enthalpy", "At constant pressure with only pressure-volume work, heat transfer equals enthalpy change. Hess's law adds reaction enthalpies; reverse a reaction to reverse its sign and scale coefficients to scale ΔH."),
            ("Entropy and the second law", "For a reversible transfer, ΔS = q_rev/T. Total entropy change of system plus surroundings indicates direction for an isolated universe; use kelvin and distinguish system from surroundings."),
            ("Gibbs energy", "At constant temperature and pressure, ΔG = ΔH - TΔS. Negative ΔG indicates thermodynamic favorability in that stated condition, not necessarily a fast reaction or a guaranteed real-world outcome."),
            ("Equilibrium and phases", "At equilibrium ΔG = 0 for the actual composition. Temperature, pressure, and composition affect phase and reaction equilibria; identify the constraint before applying a relation."),
        ),
        "calculators": (
            {"id": "heat", "name": "Sensible heat q = mcΔT", "inputs": (("m", "Mass (g)"), ("cp", "Specific heat capacity (J g⁻¹ K⁻¹)"), ("Ti", "Initial temperature (°C)"), ("Tf", "Final temperature (°C)")), "help": "q is reported in joules; positive q means heat enters the specified material."},
            {"id": "ideal_gas", "name": "Ideal gas pressure", "inputs": (("n", "Amount of gas (mol)"), ("T", "Temperature (K)"), ("V", "Volume (L)")), "help": "P = nRT/V using R = 0.082057 L·atm·mol⁻¹·K⁻¹. Result is atm."},
            {"id": "gibbs", "name": "Gibbs energy change", "inputs": (("H", "ΔH (kJ/mol)"), ("S", "ΔS (J mol⁻¹ K⁻¹)"), ("T", "Temperature (K)")), "help": "ΔG = ΔH - TΔS. The calculator converts ΔS to kJ mol⁻¹ K⁻¹ before calculating."},
            {"id": "efficiency", "name": "Thermal efficiency", "inputs": (("W", "Useful work output (J)"), ("Q", "Heat supplied (J)")), "help": "η = W_out / Q_in × 100%. For a cycle, use work and heat over the same cycle and sign convention."},
        ),
        "note": "Confirm the system boundary, sign convention, units, and process constraints before interpreting a result. Ideal-gas and constant-heat-capacity models are approximations.",
    },
}

# Additional tools used across the rest of the Industrial Chemistry Level 2 curriculum.
SPECIALTIES["organic"]["concepts"] += (
    ("Green chemistry metrics", "Atom economy compares the stoichiometric mass of the desired product with the total stoichiometric mass of reactants. Pair it with actual yield and waste considerations; high atom economy alone does not establish that a process is safe or sustainable."),
    ("Laboratory planning", "Before synthesis, check reagent identity and purity, limiting reagent, theoretical yield, solvent and waste route, hazards, and the course-approved procedure. Record observations and deviations as they occur."),
)
SPECIALTIES["organic"]["calculators"] += (
    {"id": "percent_yield", "name": "Reaction percent yield", "inputs": (("actual", "Actual isolated product mass (g)"), ("theoretical", "Theoretical product mass (g)")), "help": "% yield = actual product / theoretical product × 100. Both masses must refer to the same product basis."},
    {"id": "atom_economy", "name": "Stoichiometric atom economy", "inputs": (("Mp", "Desired product molar mass (g/mol)"), ("np", "Desired product coefficient"), ("Mr", "Sum of reactant coefficient × molar mass (g/mol)")), "help": "Atom economy = ν_product M_product / Σ(ν_reactant M_reactant) × 100. This theoretical metric is not reaction yield."},
)
SPECIALTIES["analytical"]["concepts"] += (
    ("Calibration and linear response", "A calibration curve relates instrument response to known standards. Inspect residuals and range, use a blank appropriately, and do not extrapolate beyond the validated calibration range."),
    ("Replicate results", "Use replicate measurements to summarize the mean and sample standard deviation. Relative standard deviation expresses spread relative to the mean; report the number of replicates and units."),
    ("Solution preparation", "Calculate the required solute mass from target molarity, final volume, and molar mass. Dissolve first, transfer quantitatively, and make up to the final mark after the solution reaches the appropriate temperature."),
)
SPECIALTIES["analytical"]["calculators"] += (
    {"id": "solution_prep", "name": "Mass for a standard solution", "inputs": (("M", "Target molarity (mol/L)"), ("V", "Final solution volume (mL)"), ("MW", "Solute molar mass (g/mol)")), "help": "Required mass = M × V(L) × molar mass. Correct for purity or hydrate form separately when required."},
    {"id": "statistics", "name": "Replicate statistics (comma separated)", "inputs": (("data", "Measurements, for example 10.02, 10.05, 9.98"),), "help": "Reports arithmetic mean, sample standard deviation (n−1), and relative standard deviation. Keep all measurements in the same units."},
    {"id": "acid_ph", "name": "pH of a strong monoprotic acid", "inputs": (("C", "Acid concentration (mol/L)"),), "help": "At 25 °C solve [H⁺] = C + Kw/[H⁺] with Kw = 1.0×10⁻¹⁴, then pH = −log₁₀[H⁺]. Ideal concentration model; activity effects are ignored."},
    {"id": "base_ph", "name": "pH of a strong monobasic base", "inputs": (("C", "Base concentration (mol/L)"),), "help": "At 25 °C solve [OH⁻] = C + Kw/[OH⁻] with Kw = 1.0×10⁻¹⁴, then pH = 14 + log₁₀[OH⁻]. Ideal concentration model; activity effects are ignored."},
    {"id": "buffer_ph", "name": "Buffer pH (Henderson–Hasselbalch)", "inputs": (("pKa", "Acid pKa"), ("base", "Conjugate-base concentration"), ("acid", "Weak-acid concentration")), "help": "pH = pKa + log₁₀([A⁻]/[HA]). Use concentrations or activities on the same basis; most reliable for a suitable buffer range."},
    {"id": "recovery", "name": "Analytical percent recovery", "inputs": (("found", "Measured analyte amount"), ("expected", "Known or spiked analyte amount")), "help": "% recovery = measured amount / expected amount × 100. Use the same units and sample basis."},
)
SPECIALTIES["petroleum"]["concepts"] += (
    ("Distillation yield and material balance", "Report each fraction on a stated mass or volume basis. Check that recovered fractions plus residue and documented losses close to the feed within the method's tolerance."),
    ("Viscosity and lubricants", "Dynamic viscosity describes resistance to shear; kinematic viscosity is dynamic viscosity divided by density. Always report temperature and test method because viscosity changes strongly with temperature."),
    ("Quality assurance", "Condition and homogenize the sample as required, run checks or reference materials, document test-method version, and report units, temperature, repeatability, and any deviations."),
)
SPECIALTIES["petroleum"]["calculators"] += (
    {"id": "api_blend", "name": "Approximate API of a two-stream blend", "inputs": (("api1", "Stream 1 API gravity"), ("v1", "Stream 1 volume"), ("api2", "Stream 2 API gravity"), ("v2", "Stream 2 volume")), "help": "Convert each API to SG, volume-average SG, then convert back. Assumes additive volumes and SG values on the same reference-temperature basis; real blend behavior may differ."},
    {"id": "fraction_yield", "name": "Distillation fraction recovery", "inputs": (("vf", "Recovered fraction volume"), ("vfeed", "Feed volume")), "help": "Volume recovery = recovered fraction volume / feed volume × 100. Use one consistent volume basis and record the test conditions."},
)
SPECIALTIES["thermodynamics"]["concepts"] += (
    ("Closed-system energy balance", "For the chemistry sign convention ΔU = q + w, add heat entering and work done on the system. For an ideal gas, ΔU depends only on temperature; for real substances, use appropriate property data."),
    ("Heat-exchanger and mixing balances", "For an insulated mixer with no phase change and constant heat capacities, total sensible heat is conserved. Include vessel heat capacity or heat loss when the experiment requires it."),
    ("Heat-engine limits", "A reversible engine between two thermal reservoirs has the Carnot upper bound η = 1 − T_cold/T_hot. Temperatures must be absolute kelvin; actual engines have lower efficiencies."),
    ("Entropy change of an ideal gas", "For constant molar heat capacity, ΔS = nCᵥ ln(T₂/T₁) + nR ln(V₂/V₁). Use kelvin and compatible units; the relation depends on the stated ideal-gas and constant-Cᵥ assumptions."),
)
SPECIALTIES["thermodynamics"]["calculators"] += (
    {"id": "first_law", "name": "First-law internal-energy change", "inputs": (("q", "Heat entering system q (J)"), ("w", "Work done on system w (J)")), "help": "Chemistry convention: ΔU = q + w. Heat entering and work done on the system are positive."},
    {"id": "mix_temp", "name": "Adiabatic two-stream mixing temperature", "inputs": (("m1", "Stream 1 mass (g)"), ("cp1", "Stream 1 specific heat (J g⁻¹ K⁻¹)"), ("t1", "Stream 1 temperature (°C)"), ("m2", "Stream 2 mass (g)"), ("cp2", "Stream 2 specific heat (J g⁻¹ K⁻¹)"), ("t2", "Stream 2 temperature (°C)")), "help": "Assumes an insulated mixer, no phase change or reaction, and constant heat capacities. Vessel heat capacity and heat loss are omitted."},
    {"id": "carnot", "name": "Carnot efficiency upper bound", "inputs": (("Th", "Hot-reservoir temperature (K)"), ("Tc", "Cold-reservoir temperature (K)")), "help": "η_max = 1 - T_cold/T_hot. Requires T_hot > T_cold > 0 K."},
    {"id": "adiabatic_temp", "name": "Ideal-gas reversible adiabatic final temperature", "inputs": (("T1", "Initial temperature (K)"), ("V1", "Initial volume (L)"), ("V2", "Final volume (L)"), ("gamma", "Heat-capacity ratio Cp/Cv (>1)")), "help": "T₂ = T₁(V₁/V₂)^(γ−1). Applies to a reversible adiabatic ideal-gas process with constant γ."},
    {"id": "isothermal_work", "name": "Reversible isothermal ideal-gas work", "inputs": (("n", "Amount of gas (mol)"), ("T", "Temperature (K)"), ("V1", "Initial volume (L)"), ("V2", "Final volume (L)")), "help": "Chemistry convention: w_on = −nRT ln(V₂/V₁). Ideal gas, constant T, reversible path; output J."},
    {"id": "gas_entropy", "name": "Ideal-gas entropy change", "inputs": (("n", "Amount of gas (mol)"), ("Cv", "Molar Cv (J mol⁻¹ K⁻¹)"), ("T1", "Initial temperature (K)"), ("T2", "Final temperature (K)"), ("V1", "Initial volume (L)"), ("V2", "Final volume (L)")), "help": "ΔS = nCv ln(T₂/T₁) + nR ln(V₂/V₁), using constant Cv and ideal-gas assumptions. Output J/K."},
)

SPECIALTIES.update({
    "mathematics": {
        "title": "Mathematics III",
        "subtitle": "Equation solving, sequences, functions, and data summaries for chemistry coursework.",
        "folders": ("Mathmatics lll",),
        "concepts": (
            ("Equations and rearrangement", "Keep equality balanced by applying the same operation to both sides. Check a solution by substituting it into the original equation and note any excluded denominator values."),
            ("Functions", "A function assigns an output to each allowed input. Track the domain, units, and the effect of transformations; use the original physical constraints to reject impossible answers."),
            ("Sequences and series", "Arithmetic sequences have constant difference; geometric sequences have constant ratio. Identify the pattern before using a term or sum formula."),
            ("Using mathematics in chemistry", "Keep units through every step, convert before substitution, retain guard digits during calculations, and round only the reported result to justified significant figures."),
        ),
        "calculators": (
            {"id": "linear", "name": "Solve a linear equation ax + b = 0", "inputs": (("a", "Coefficient a"), ("b", "Constant b")), "help": "Returns x = -b/a, or reports whether the equation has no or infinitely many solutions."},
            {"id": "quadratic", "name": "Quadratic equation ax² + bx + c = 0", "inputs": (("a", "Coefficient a"), ("b", "Coefficient b"), ("c", "Constant c")), "help": "Uses the discriminant b² - 4ac and reports real or complex roots."},
            {"id": "arithmetic_sequence", "name": "Arithmetic sequence term and sum", "inputs": (("a1", "First term a₁"), ("d", "Common difference d"), ("n", "Term number n (positive whole number)")), "help": "aₙ = a₁ + (n−1)d; Sₙ = n(a₁+aₙ)/2."},
            {"id": "geometric_sequence", "name": "Geometric sequence term and sum", "inputs": (("a1", "First term a₁"), ("r", "Common ratio r"), ("n", "Term number n (positive whole number)")), "help": "aₙ = a₁r^(n−1); Sₙ = a₁(1−rⁿ)/(1−r), with Sₙ=na₁ for r=1."},
        ),
        "note": "These tools solve the stated mathematical model. Interpret results in the context of the original chemistry problem and its domain and units.",
    },
    "supply_chain": {
        "title": "Supply Chain & Inventory",
        "subtitle": "Demand planning, purchasing quantities, reorder points, and inventory performance.",
        "folders": ("Supply chain",),
        "concepts": (
            ("Demand and lead time", "Keep demand units and lead-time units consistent. Distinguish average demand from variability and record the time period used for every forecast."),
            ("Replenishment decisions", "Economic order quantity balances fixed ordering cost against holding cost under steady-demand assumptions. Practical constraints, shelf life, minimum order sizes, and hazardous-material storage can override the simple optimum."),
            ("Reorder point", "A basic reorder point is demand during lead time plus an explicit safety-stock allowance. Recalculate when supplier reliability, production plans, or demand change."),
            ("Inventory performance", "Inventory turnover and days of supply depend on the selected cost/usage basis and time period. Compare like-for-like products and periods; a single ratio is not a full service or risk measure."),
        ),
        "calculators": (
            {"id": "eoq", "name": "Economic order quantity (EOQ)", "inputs": (("D", "Annual demand (units/year)"), ("S", "Ordering cost (currency/order)"), ("H", "Annual holding cost (currency/unit/year)")), "help": "EOQ = √(2DS/H). Assumes steady demand, fixed ordering and holding costs, and no quantity discounts or shortages."},
            {"id": "reorder_point", "name": "Reorder point with safety stock", "inputs": (("d", "Average demand (units/day)"), ("L", "Lead time (days)"), ("ss", "Safety stock (units)")), "help": "Reorder point = average daily demand × lead-time days + safety stock."},
            {"id": "inventory_turnover", "name": "Inventory turnover and days of supply", "inputs": (("usage", "Annual usage or cost of goods used"), ("avg", "Average inventory on the same basis")), "help": "Turnover = annual usage / average inventory; days of supply = 365 / turnover."},
        ),
        "note": "EOQ and reorder point are planning estimates. Validate units, demand variability, storage constraints, supplier terms, and material-specific safety requirements.",
    },
    "safety": {
        "title": "Industrial Safety",
        "subtitle": "Course notes, hazard prioritization, safety-data-sheet access, and a simple risk-ranking worksheet.",
        "folders": ("Industrial safty",),
        "concepts": (
            ("Identify before work", "Record the task, material, equipment, energy sources, exposure routes, people affected, nonroutine steps, and credible emergencies before selecting controls."),
            ("Risk ranking worksheet", "This workspace multiplies user-selected 1–5 severity, likelihood, and exposure scores to help sort hazards for discussion. It is a study aid, not a regulatory risk assessment or an authorization to proceed."),
            ("Control hierarchy", "Consider elimination, substitution, engineering controls, administrative controls, then PPE. Prefer higher-level controls where feasible; confirm controls with competent supervision and applicable procedures."),
            ("SDS and labels", "Use the exact product label and current Safety Data Sheet for the material in hand. Review identification, hazards, first aid, firefighting, accidental release, handling/storage, exposure controls, and disposal information."),
            ("Incident learning", "Record near misses and incidents, preserve relevant facts, identify contributing conditions, assign corrective actions, and check whether the action reduced the risk."),
        ),
        "calculators": (
            {"id": "risk_score", "name": "Simple hazard priority score (1–5 scale)", "inputs": (("severity", "Severity score (1–5)"), ("likelihood", "Likelihood score (1–5)"), ("exposure", "People/exposure score (1–5)")), "help": "Priority score = severity × likelihood × exposure. The 1–5 scale is a classroom ranking aid; define and approve your site's own matrix."},
        ),
        "note": "Use the course procedure, current SDS, local emergency plan, and competent supervision for real work. This study tool does not determine whether a task is safe or compliant.",
        "links": (("OSHA: Hazard identification and assessment", "https://www.osha.gov/safety-management/hazard-identification"), ("OSHA: Hazard prevention and control", "https://www.osha.gov/safety-management/hazard-prevention"), ("OSHA: Hazard communication and SDS", "https://www.osha.gov/hazcom")),
    },
})

SPECIALTIES["organic"]["references"] = (
    ("Alkene addition patterns", "HX adds across C=C. Markovnikov orientation is usual for HX without radical initiators; HBr with peroxide conditions can give anti-Markovnikov addition. Check substrate and conditions."),
    ("Alkene hydration", "Acid-catalyzed hydration usually gives Markovnikov alcohol and may rearrange. Hydroboration–oxidation gives anti-Markovnikov alcohol with syn addition."),
    ("Alkene hydrogenation", "H₂ with a suitable metal catalyst reduces C=C to C–C. Product stereochemistry depends on the surface addition and substrate."),
    ("Haloalkane substitution", "SN2 is favored by less hindered substrates and strong nucleophiles; SN1 is favored when a stable carbocation can form. Solvent, leaving group, and competition with elimination matter."),
    ("Alcohol oxidation", "Primary alcohols can give aldehydes or carboxylic acids depending on oxidant and conditions; secondary alcohols give ketones. Tertiary alcohols resist simple oxidation without C–C bond cleavage."),
    ("Aromatic substitution", "Electrophilic aromatic substitution includes nitration, sulfonation, halogenation, and Friedel–Crafts reactions. Existing substituents influence both activation and directing position."),
    ("Carbonyl quick check", "Aldehydes and ketones commonly undergo nucleophilic addition. Acyl derivatives undergo substitution; leaving-group ability affects relative reactivity."),
    ("IR orientation guide", "Use broad O–H/N–H and strong C=O regions as clues, then confirm with the full spectrum and the molecular formula. Exact ranges vary with structure and conditions."),
)
SPECIALTIES["analytical"]["references"] = (
    ("Methyl orange", "Typical transition interval: pH 3.1–4.4; red in acidic solution and yellow above the interval. Choose it only when the titration endpoint lies in this transition region."),
    ("Methyl red", "Thermo Fisher product specifications list a visual transition interval of pH 4.2–6.2 (pink/red to yellow). Formulation and method can affect the observed transition."),
    ("Bromothymol blue", "Typical transition interval: pH 6.0–7.6; yellow to blue, with green near neutral. Match the indicator to the endpoint curve."),
    ("Phenolphthalein", "Typical transition interval: pH 8.3–10.0; colorless to pink. It is not appropriate for every acid–base titration."),
    ("Titration quality checklist", "Condition the burette with titrant; remove the tip bubble; read the meniscus at eye level; record initial and final readings; approach the endpoint dropwise; repeat for concordant titres."),
    ("Gravimetric quality checklist", "Use a defined precipitate composition; minimize coprecipitation; wash as specified; dry or ignite to constant mass; cool in a desiccator; retain sample and blank traceability."),
)
SPECIALTIES["petroleum"]["references"] = (
    ("Density and API", "API gravity is inversely related to specific gravity at the reference temperature. Always report the temperature basis and whether the value is measured or corrected."),
    ("Flash vs fire point", "Flash point is a momentary ignition under a specified test; fire point concerns sustained burning. Do not infer safe handling limits from either value alone."),
    ("Cloud vs pour point", "Cloud point indicates first visible wax crystals under the test; pour point indicates a low-temperature flow limit under its test. Report them separately."),
    ("Aniline point", "A compatibility test associated with aromatic solvency and hydrocarbon composition. Use the course method and report the test basis; it is not a direct aromatic-content assay."),
    ("Cetane number", "A diesel-fuel ignition-quality measure. It is not interchangeable with octane number or heating value."),
    ("Acid value", "Mass of KOH, in milligrams, equivalent to the titratable acidity in one gram of sample. State blank correction and test method."),
    ("Distillation material balance", "For a stated basis, feed = recovered fractions + residue + measured or justified losses. Investigate poor closure before interpreting yields."),
)
SPECIALTIES["thermodynamics"]["references"] = (
    ("Sign convention", "Chemistry convention: ΔU=q+w; q>0 into the system and w>0 on the system. Engineering conventions may differ; write the convention beside each balance."),
    ("Ideal-gas constants", "R = 8.3144626 J mol⁻¹ K⁻¹ = 0.082057 L atm mol⁻¹ K⁻¹. Pair R with compatible pressure, volume, amount, and absolute temperature units."),
    ("Hess's law", "Add thermochemical equations to obtain a target reaction. Reversing an equation changes the sign of ΔH; scaling its coefficients scales ΔH by the same factor."),
    ("Entropy units", "Convert entropy terms to units compatible with enthalpy before using ΔG=ΔH−TΔS. Use kelvin in temperature products and logarithms."),
    ("Carnot bound", "η_Carnot = 1 − T_cold/T_hot for a reversible engine between two reservoirs. It is an upper bound, not an expected operating efficiency."),
    ("Model assumptions", "Check constant heat capacity, ideal-gas behavior, reversibility, no phase change, no reaction, and negligible heat loss before using simplified formulas."),
)
SPECIALTIES["mathematics"]["references"] = (
    ("Arithmetic progression", "aₙ = a₁ + (n−1)d; Sₙ = n(a₁+aₙ)/2."),
    ("Geometric progression", "aₙ = a₁rⁿ⁻¹; for r≠1, Sₙ = a₁(1−rⁿ)/(1−r). For r=1, Sₙ=na₁."),
    ("Quadratic formula", "For ax²+bx+c=0 with a≠0: x = (−b ± √(b²−4ac))/(2a). The discriminant determines the real/complex root case."),
    ("Significant figures", "Keep guard digits in intermediate values and round the final answer based on measured input precision and the reporting rule required by the course."),
)
SPECIALTIES["supply_chain"]["references"] = (
    ("EOQ assumptions", "Stable demand, known order and holding costs, replenishment without shortages, and no price breaks. Treat EOQ as a baseline estimate."),
    ("Reorder point", "Expected lead-time demand plus safety stock. Define demand and lead-time periods consistently and document the service-level policy behind safety stock."),
    ("Inventory turnover", "Annual usage or cost of goods used divided by average inventory on the same basis and period. Higher is not automatically better if stockouts or supply risk increase."),
)
SPECIALTIES["safety"]["references"] = (
    ("Hierarchy of controls", "Consider controls in order: elimination, substitution, engineering, administrative measures, and PPE. OSHA notes higher-level controls are generally more effective than relying on administrative measures or PPE alone."),
    ("SDS review", "Use the SDS for the exact material and supplier. Sections 2, 4–8, 10, and 13 cover hazards, first aid, fire, release, handling/storage, exposure controls, stability/reactivity, and disposal information."),
)

__all__ = ["SPECIALTIES"]
