# Scientific methods and calculator reference

This document records the equations implemented by the editable specialty workspaces. Results are educational estimates. They do not replace a validated laboratory method, certified instrument, process model, safety data sheet, or site procedure. Inputs must be entered in the displayed units and on a consistent sample or reaction basis.

## Organic chemistry

| Calculator | Equation and units | Assumptions, limits, example |
|---|---|---|
| Molecular formula molar mass | `M = Σ(nᵢ Aᵣ,ᵢ)`; element counts times atomic weights; output g/mol. | Supports all 118 symbols, nested `()` / `[]`, positive integer subscripts, and hydrate dots. It rejects charges, isotope labels, leading coefficients, and fractional occupancy. Natural CIAAW ranges and representative radioactive mass numbers are disclosed; uncertainty is not propagated. H₂O gives about 18.015 g/mol. |
| Degree of unsaturation (DBE) | `DBE = (2C + 2 + N − H − X)/2`; `X = F + Cl + Br + I`; atom counts are integers. | Oxygen and sulfur do not enter this approximation. Formula should represent a neutral, closed-shell organic molecule containing carbon; negative or nonintegral values trigger a consistency warning. C₆H₆ gives 4. |
| Percent yield | `100 × actual product mass / theoretical product mass`; both masses in g. | Same product and limiting-reagent basis; theoretical yield must be positive. Values above 100% are allowed but prompt a purity/drying/basis check. 8 g / 10 g gives 80%. |
| Stoichiometric atom economy | `100 × νₚ Mₚ / Σ(νᵣ Mᵣ)`; coefficients are dimensionless and molar masses g/mol. | Uses the desired product coefficient and the total coefficient-weighted reactant molar mass from the balanced equation. This theoretical metric is not yield or process mass intensity. A value above 100% triggers a balance/basis warning. 58.08 / 60 × 100 = 96.8%. |

## Analytical chemistry

| Calculator | Equation and units | Assumptions, limits, example |
|---|---|---|
| Molarity | `M = n / V`; n in mol and final solution V in L; output mol/L. | Enter final solution volume, not solvent volume. 0.5 mol in 0.250 L gives 2 mol/L. |
| Dilution | `C₁V₁ = C₂V₂`, therefore `V₂ = C₁V₁/C₂`; concentrations in matching units, volumes in mL. | Solute amount is conserved; target concentration cannot exceed the initial concentration. 2 mol/L × 25 mL / 0.5 mol/L gives 100 mL final volume. |
| Unknown concentration by titration | `Mᵤ = Mₜ Vₜ νᵤ / (Vᵤ νₜ)`; molarity in mol/L, both volumes in matching units, coefficients from the balanced reaction. | Assumes the measured endpoint corresponds to stoichiometric equivalence and the aliquot/titrant represent the stated reaction. Indicator bias, side reactions, and activity are not modeled. 0.100 mol/L × 20 mL / 25 mL for a 1:1 reaction gives 0.0800 mol/L. |
| Gravimetric analyte mass percent | `100 × mₚ νₐ Mₐ / (νₚ Mₚ mₛ)`; masses g, molar masses g/mol, coefficients dimensionless. | Precipitate has known dry stoichiometry, is pure, and analyte recovery is quantitative. Digestion, solubility, contamination, and weighing uncertainty are not modeled. The example test case returns 14.1978 mass %. |
| Mass for a standard solution | `m = M V Mᵣ`; M in mol/L, final V in L, molar mass in g/mol; output g. | Does not automatically correct for purity, water of hydration, hygroscopicity, or volumetric temperature. 0.1 mol/L × 0.250 L × 58.44 g/mol gives 1.461 g. |
| Replicate statistics | Arithmetic mean `x̄`; sample standard deviation `s = √(Σ(xᵢ−x̄)²/(n−1))`; `RSD = 100|s/x̄|`. | At least two finite values in identical units; reports sample, not population, standard deviation. RSD is undefined when the mean is zero. Test data 10.02, 10.05, 9.98 give RSD about 0.3506%. |
| Strong monoprotic acid pH | At 25 °C, `h = (C + √(C² + 4K_w))/2`, pH `= −log₁₀h`, with `K_w = 1.0×10⁻¹⁴`; C in mol/L. | Ideal concentration model includes water autoionization, assumes complete acid dissociation and ignores activity coefficients. At ultra-dilution the result approaches neutral water. It is not a general weak-acid model. |
| Strong monobasic base pH | At 25 °C, `o = (C + √(C² + 4K_w))/2`, pH `= 14 + log₁₀o`; C in mol/L. | Ideal concentration model includes water autoionization, assumes complete base dissociation, uses `pK_w = 14` at 25 °C, and ignores activity coefficients. |
| Buffer pH | Henderson–Hasselbalch: `pH = pKa + log₁₀([A⁻]/[HA])`. | Requires a conjugate acid/base pair and a useful buffer range; ratio concentrations/activities must share a basis. Does not solve full equilibrium or ionic-strength effects. Equal concentrations return pH = pKa. |
| Analytical percent recovery | `100 × found amount / expected amount`. | Both quantities must use the same units, sample basis, and spike basis. Recovery above 100% is possible and should be investigated; the calculator does not correct bias. 9 / 10 gives 90%. |

## Petroleum chemistry

| Calculator | Equation and units | Assumptions, limits, example |
|---|---|---|
| API gravity from specific gravity | `°API = 141.5/SG₆₀°F − 131.5`. | SG is dimensionless and must refer to the 60 °F reference basis. The conversion alone does not perform temperature correction or implement a petroleum test standard. SG = 0.85 gives 34.9706 °API. |
| Specific gravity from API gravity | `SG₆₀°F = 141.5/(°API + 131.5)`. | Algebraic inverse of the API definition; input must be greater than −131.5. 35 °API gives SG ≈ 0.849850. |
| Temperature conversion | `°F = (9/5)°C + 32`. | Unit conversion only; no instrument, pressure, or petroleum correction. 25 °C gives 77 °F. |
| Acid value | `AV = (V−B) N 56.1/m`; V and blank B in mL, KOH normality N in eq/L, sample mass m in g; output mg KOH/g. | Blank cannot exceed titre; assumes the titrant basis is expressed as normality and acid equivalents are measured by the stated titration. It is a calculation helper, not an ASTM/IP method claim. 5.0 mL, 0.100 eq/L, 1.0 g, blank 0.2 mL gives 26.928 mg KOH/g. |
| Two-stream API blend estimate | Convert each API to SG; volume-weight SG; convert blended SG back to API. | Approximation assumes volumes are additive, a common reference temperature, and no shrinkage or mixing nonideality. API degrees themselves are not averaged. 60 parts at 35 °API and 40 parts at 20 °API estimate about 28.6571 °API. |
| Distillation fraction recovery | `100 × recovered fraction volume / feed volume`; same volume units. | Simple volume recovery on the stated basis; does not calculate mass yield, boiling-range yield, losses, or material balance. 70/100 gives 70%. |

## Thermodynamics

| Calculator | Equation and units | Assumptions, limits, example |
|---|---|---|
| Sensible heat | `q = m cₚ (T_f−T_i)`; mass g, heat capacity J g⁻¹ K⁻¹, temperature difference K or °C; output J. | Constant specific heat, no phase change, and the displayed sign convention (positive heat enters material). 100 g × 4.18 J g⁻¹ K⁻¹ × 10 K = 4180 J. |
| Ideal gas pressure | `P = nRT/V`; n mol, T K, V L, `R = 0.082057 L atm mol⁻¹ K⁻¹`; output atm. | Ideal-gas behavior; no real-gas correction. 1 mol, 273.15 K, 22.414 L gives about 0.999994 atm. |
| Gibbs energy change | `ΔG = ΔH − TΔS`; ΔH kJ/mol, ΔS J mol⁻¹ K⁻¹, T K; output kJ/mol. | ΔS is converted to kJ mol⁻¹ K⁻¹. Assumes the supplied thermodynamic quantities apply at the specified temperature; temperature dependence and standard-state corrections are not calculated. |
| Thermal efficiency | `η = 100 W_out/Q_in`; both J on the same cycle/basis. | Input model requires `0 ≤ W_out ≤ Q_in`, so it describes a heat-engine efficiency, not every device or sign convention. It does not infer cycle boundaries. 100/250 gives 40%. |
| First-law internal-energy change | Chemistry convention `ΔU = q + w`; q is heat into system and w is work done on system, both J. | Signs must follow the chemistry convention. Work done by the system is negative. q=100 J, w=−40 J gives ΔU=60 J. |
| Adiabatic two-stream mixing temperature | `T_f = (m₁cₚ₁T₁ + m₂cₚ₂T₂)/(m₁cₚ₁+m₂cₚ₂)`; masses g, heat capacities J g⁻¹ K⁻¹, temperatures °C. | Insulated mixing, no phase change/reaction, constant heat capacities, no vessel heat capacity or loss. Equal masses and heat capacities at 0 and 100 °C give 50 °C. |
| Carnot efficiency upper bound | `ηₘₐₓ = 100(1−T_c/T_h)`; both temperatures K. | Reversible engine between two reservoirs, requires `0 < T_c < T_h`. It is a theoretical upper bound, not a predicted plant efficiency. 500 K and 300 K give 40%. |
| Reversible adiabatic ideal-gas final temperature | `T₂ = T₁(V₁/V₂)^(γ−1)`; T in K, V in L, γ = Cp/Cv > 1. | Reversible adiabatic ideal-gas path and constant γ. Not valid for irreversible free expansion, phase change, or strongly nonideal gas. |
| Reversible isothermal ideal-gas work | Chemistry convention `w_on = −nRT ln(V₂/V₁)`; n mol, T K, volumes in same units, R=8.314462618 J mol⁻¹ K⁻¹; output J. | Ideal gas, constant T, reversible path. Expansion gives negative work on the gas. 1 mol, 298 K, V₂/V₁=2 gives about −1717.42 J. |
| Ideal-gas entropy change | `ΔS = nCᵥ ln(T₂/T₁) + nR ln(V₂/V₁)`; n mol, Cv J mol⁻¹ K⁻¹, T K, volumes same units; output J/K. | Ideal gas with constant molar Cv over the interval; internal degree-of-freedom changes and nonideality are ignored. |

## Mathematics, inventory, and safety aids

| Calculator | Equation and units | Assumptions, limits, example |
|---|---|---|
| Linear equation | Solve `ax+b=0`; `x=−b/a`, with explicit all/no-solution cases when a=0. | Coefficients must be finite; units are determined by the user's model. `2x−6=0` gives x=3. |
| Quadratic equation | Discriminant `D=b²−4ac`; roots `(-b±√D)/(2a)` or complex pair. | a=0 falls back to linear/all/no-solution cases. Extreme values outside floating-point range are rejected. `x²−5x+6=0` gives 3 and 2. |
| Arithmetic sequence and sum | `aₙ=a₁+(n−1)d`; `Sₙ=n(a₁+aₙ)/2`. | n must be a positive integer. a₁=2, d=3, n=5 gives a₅=14 and S₅=40. |
| Geometric sequence and sum | `aₙ=a₁rⁿ⁻¹`; `Sₙ=a₁(1−rⁿ)/(1−r)` for r≠1; `Sₙ=na₁` for r=1. | n must be a positive integer. a₁=2, r=3, n=4 gives a₄=54 and S₄=80. |
| Economic order quantity | `EOQ=√(2DS/H)`; D units/year, S currency/order, H currency/unit/year. | Steady demand, fixed costs, immediate replenishment, no shortage/discount model. Values and periods must share a basis. D=1000, S=25, H=2 gives 158.114 units/order. |
| Reorder point | `ROP=dL+SS`; d units/day, L days, safety stock SS units. | Constant average demand/lead time; uncertainty is represented only by the user-supplied safety stock. d=10, L=5, SS=20 gives 70 units. |
| Inventory turnover and days | `turnover=annual usage/average inventory`; `days=365/turnover`. | Numerator and denominator must share a quantity or monetary basis and annual period. Zero use gives zero turnover; days are then undefined. |
| Classroom hazard-priority score | `score=severity×likelihood×exposure`, each a whole number 1–5; maximum 125. | A ranking aid only. It is not an OSHA risk assessment, regulatory determination, or site-approved matrix. Use the institution's approved method for real work. 5×4×3=60/125. |

## Other legacy calculations and validation boundary

The recovered compiled chemistry core also provides equation balancing, redox/species parsing, stoichiometry, solution/equilibrium, electrochemistry, and periodic-table screens. Critical balancing, redox-agent, standard-cell-potential, Nernst, concentration-cell, and sample formula-mass behaviors have reference tests. Seven important legacy modules remain bytecode-only, so every branch and GUI explanation cannot be reviewed at source level. These screens are not presented as fully validated until original source or a complete independent specification is available.

## Data and equation sources

- CIAAW, *Standard Atomic Weights* and *Abridged Standard Atomic Weights*, including 2024 revisions and natural-material intervals: [CIAAW standard weights](https://ciaaw.org/atomic-weights.htm), [CIAAW abridged weights](https://ciaaw.org/abridged-atomic-weights.htm).
- NIST, *Periodic Table of the Elements*, June 2024. Parenthesized values for elements without standard atomic weights are representative mass numbers, not standard atomic weights or isotope-specific exact masses: [NIST PDF](https://www.nist.gov/system/files/documents/2024/06/25/NIST_periodictable_June24_iupac.pdf).
- OpenStax, *Organic Chemistry*, degree of unsaturation and treatment of halogens/nitrogen: [Section 7.2](https://openstax.org/books/organic-chemistry/pages/7-2-calculating-the-degree-of-unsaturation).
- OpenStax, *Chemistry 2e*, Gibbs free-energy relation and thermodynamic sign/temperature context: [Section 16.4](https://openstax.org/books/chemistry-2e/pages/16-4-free-energy).
- U.S. Energy Information Administration, API gravity definition: [EIA glossary](https://www.eia.gov/tools/glossary/index.php?id=API_gravity).
- OSHA, hierarchy of controls, SDS use, and workplace safety references are linked from the relevant application page; the classroom score above is not asserted to implement OSHA methodology.

The other equations above are algebraic derivations from the stated conservation, stoichiometric, statistical, or idealized-model assumptions. No ASTM, ISO, API, IP, or other test-method compliance is claimed.
