"""Pure-Python deterministic engine for all 38 specialty calculators (zero GUI imports)."""
from __future__ import annotations

import math
import re
import statistics
from dataclasses import dataclass

from ..formula_parser import calculate_molar_mass
from ..periodic_table_data import PERIODIC_TABLE_DATA
from .specialties_data import SPECIALTIES


@dataclass(frozen=True)
class CalculationResult:
    calculator_id: str
    inputs: dict[str, str]
    text: str


def _molar_mass(formula: str) -> float:
    """Compatibility helper backed by the sourced all-element formula parser."""
    return calculate_molar_mass(formula).molar_mass_g_mol


def _calculate(calc_id: str, values: dict[str, str]) -> str:
    if calc_id == "statistics":
        raw = values["data"].replace(";", ",")
        tokens = [item.strip() for item in raw.split(",")]
        if any(not token for token in tokens):
            raise ValueError("Every replicate measurement must contain a numeric value.")
        try:
            data = [float(item) for item in tokens]
        except ValueError as error:
            raise ValueError("Enter measurements separated by commas.") from error
        if len(data) < 2 or not all(math.isfinite(value) for value in data):
            raise ValueError("Enter at least two finite replicate measurements.")
        mean = statistics.mean(data)
        sd = statistics.stdev(data)
        rsd = abs(sd / mean * 100) if mean != 0 else float("nan")
        rsd_text = f"{rsd:.5g}%" if math.isfinite(rsd) else "undefined (mean is zero)"
        return f"n = {len(data)}\nMean = {mean:.7g}\nSample standard deviation = {sd:.6g}\nRelative standard deviation = {rsd_text}"
    if calc_id != "formula_mass":
        for key, value in values.items():
            try:
                number = float(value)
            except ValueError as error:
                raise ValueError(f"{key} must be a number.") from error
            if not math.isfinite(number):
                raise ValueError(f"{key} must be a finite number.")
    if calc_id == "formula_mass":
        result = calculate_molar_mass(values["formula"])
        answer = f"Calculated molar-mass estimate = {result.molar_mass_g_mol:.5g} g/mol"
        notes = []
        if result.variable_weight_elements:
            labels = []
            for symbol in result.variable_weight_elements:
                low, high = PERIODIC_TABLE_DATA[symbol]["atomic_weight_range"]
                labels.append(f"{symbol} [{low:.8g}, {high:.8g}]")
            notes.append(
                "CIAAW 2024 abridged values are used; natural atomic-weight ranges apply to "
                + ", ".join(labels)
                + ". Atomic-weight uncertainty is not propagated."
            )
        if result.representative_mass_number_elements:
            symbols = ", ".join(result.representative_mass_number_elements)
            notes.append(
                f"For {symbols}, the calculation uses the NIST 2024 longest-lived-isotope "
                "mass number, not an isotope-specific atomic mass or CIAAW standard atomic weight."
            )
        return answer + (("\n" + "\n".join(notes)) if notes else "")
    if calc_id == "dbe":
        c, h, n, x = (float(values[k]) for k in ("C", "H", "N", "X"))
        if min(c, h, n, x) < 0 or c < 1:
            raise ValueError("Carbon must be at least one and atom counts cannot be negative.")
        if any(not value.is_integer() for value in (c, h, n, x)):
            raise ValueError("Atom counts must be whole numbers.")
        dbe = (2 * c + 2 + n - h - x) / 2
        note = " Check formula, charge, or radical assumptions." if dbe < 0 or not math.isclose(dbe, round(dbe), abs_tol=1e-9) else ""
        return f"Degree of unsaturation (DBE) = {dbe:.3f}{note}"
    if calc_id == "molarity":
        n, volume = float(values["n"]), float(values["V"])
        if n < 0 or volume <= 0:
            raise ValueError("Moles must be zero or greater and volume must be greater than zero.")
        return f"Molarity = {n / (volume / 1000):.6g} mol/L"
    if calc_id == "dilution":
        c1, v1, c2 = (float(values[k]) for k in ("C1", "V1", "C2"))
        if c1 <= 0 or v1 <= 0 or c2 <= 0 or c2 > c1:
            raise ValueError("Use positive concentrations and volume; a dilution target cannot exceed the initial concentration.")
        return f"Required final volume V₂ = {c1 * v1 / c2:.6g} mL"
    if calc_id == "titration":
        mt, vt, vu, nu, nt = (float(values[k]) for k in ("Mt", "Vt", "Vu", "nu", "nt"))
        if min(mt, vt, nu, nt) <= 0 or vu <= 0:
            raise ValueError("Molarities, volumes, and balanced-reaction coefficients must be greater than zero.")
        return f"Unknown concentration = {mt * vt * nu / (vu * nt):.6g} mol/L"
    if calc_id == "gravimetry":
        ms, mp, ma, mprec, na, np = (float(values[k]) for k in ("ms", "mp", "Ma", "Mp", "na", "np"))
        if ms <= 0 or mprec <= 0 or na <= 0 or np <= 0 or mp < 0 or ma <= 0:
            raise ValueError("Sample mass, molar masses, and coefficients must be positive; precipitate mass cannot be negative.")
        percent = mp * (na * ma) / (np * mprec) / ms * 100
        return f"Analyte in sample = {percent:.6g} mass %"
    if calc_id == "solution_prep":
        molarity, volume_ml, molar_mass = (float(values[k]) for k in ("M", "V", "MW"))
        if min(molarity, volume_ml, molar_mass) <= 0:
            raise ValueError("Molarity, final volume, and molar mass must all be greater than zero.")
        return f"Required solute mass = {molarity * volume_ml / 1000 * molar_mass:.6g} g"
    if calc_id == "acid_ph":
        concentration = float(values["C"])
        if concentration <= 0:
            raise ValueError("Concentration must be greater than zero.")
        hydrogen = (concentration + math.sqrt(concentration * concentration + 4e-14)) / 2
        return f"Ideal concentration-model pH = {-math.log10(hydrogen):.6g} at 25 °C (includes water autoionization; ignores activity effects)"
    if calc_id == "base_ph":
        concentration = float(values["C"])
        if concentration <= 0:
            raise ValueError("Concentration must be greater than zero.")
        hydroxide = (concentration + math.sqrt(concentration * concentration + 4e-14)) / 2
        return f"Ideal concentration-model pH = {14 + math.log10(hydroxide):.6g} at 25 °C (includes water autoionization; ignores activity effects)"
    if calc_id == "buffer_ph":
        pka, base, acid = (float(values[k]) for k in ("pKa", "base", "acid"))
        if min(base, acid) <= 0:
            raise ValueError("Conjugate-base and weak-acid concentrations must be greater than zero.")
        return f"Henderson–Hasselbalch pH = {pka + math.log10(base / acid):.6g}"
    if calc_id == "recovery":
        found, expected = float(values["found"]), float(values["expected"])
        if found < 0 or expected <= 0:
            raise ValueError("Measured amount cannot be negative and expected amount must be positive.")
        return f"Analytical recovery = {found / expected * 100:.6g}%"
    if calc_id == "percent_yield":
        actual, theoretical = float(values["actual"]), float(values["theoretical"])
        if actual < 0 or theoretical <= 0:
            raise ValueError("Actual mass cannot be negative and theoretical mass must be positive.")
        yield_percent = actual / theoretical * 100
        suffix = " Check product purity, drying, and the theoretical-yield basis." if yield_percent > 100 else ""
        return f"Percent yield = {yield_percent:.6g}%{suffix}"
    if calc_id == "atom_economy":
        product_mass, product_coefficient, reactants_mass = (float(values[k]) for k in ("Mp", "np", "Mr"))
        if min(product_mass, product_coefficient, reactants_mass) <= 0:
            raise ValueError("Molar masses, coefficient, and total reactant stoichiometric mass must be positive.")
        economy = product_mass * product_coefficient / reactants_mass * 100
        suffix = " Check coefficients and molar-mass basis." if economy > 100 else ""
        return f"Stoichiometric atom economy = {economy:.6g}%{suffix}"
    if calc_id == "api_from_sg":
        sg = float(values["sg"])
        if sg <= 0:
            raise ValueError("Specific gravity must be greater than zero.")
        return f"API gravity = {141.5 / sg - 131.5:.4f} °API"
    if calc_id == "sg_from_api":
        api = float(values["api"])
        if api <= -131.5:
            raise ValueError("API gravity must be greater than -131.5 for this conversion.")
        return f"Specific gravity at 60 °F = {141.5 / (api + 131.5):.6f}"
    if calc_id == "temp_c_f":
        c = float(values["c"])
        return f"Temperature = {(9 / 5) * c + 32:.4f} °F"
    if calc_id == "acid_value":
        volume, normality, mass, blank = (float(values[k]) for k in ("V", "N", "m", "B"))
        if mass <= 0 or normality < 0 or volume < blank or blank < 0:
            raise ValueError("Sample mass must be positive; titrant volume must be at least the nonnegative blank volume.")
        return f"Acid value = {(volume - blank) * normality * 56.1 / mass:.6g} mg KOH/g"
    if calc_id == "api_blend":
        api1, volume1, api2, volume2 = (float(values[k]) for k in ("api1", "v1", "api2", "v2"))
        if min(volume1, volume2) <= 0 or min(api1, api2) <= -131.5:
            raise ValueError("Both volumes must be positive and each API value must be greater than -131.5.")
        sg1, sg2 = 141.5 / (api1 + 131.5), 141.5 / (api2 + 131.5)
        blended_sg = (sg1 * volume1 + sg2 * volume2) / (volume1 + volume2)
        return f"Approximate blend SG = {blended_sg:.6g}\nApproximate blend API = {141.5 / blended_sg - 131.5:.6g} °API"
    if calc_id == "fraction_yield":
        fraction, feed = float(values["vf"]), float(values["vfeed"])
        if fraction < 0 or feed <= 0:
            raise ValueError("Recovered volume cannot be negative and feed volume must be positive.")
        recovery = fraction / feed * 100
        suffix = " Check the basis and material balance." if recovery > 100 else ""
        return f"Volume recovery = {recovery:.6g}%{suffix}"
    if calc_id == "heat":
        mass, cp, ti, tf = (float(values[k]) for k in ("m", "cp", "Ti", "Tf"))
        if mass < 0 or cp < 0:
            raise ValueError("Mass and specific heat capacity cannot be negative.")
        return f"Heat transfer q = {mass * cp * (tf - ti):.6g} J"
    if calc_id == "ideal_gas":
        n, temp, volume = (float(values[k]) for k in ("n", "T", "V"))
        if min(n, temp, volume) <= 0:
            raise ValueError("Amount, absolute temperature, and volume must be greater than zero.")
        return f"Ideal-gas pressure = {n * 0.082057 * temp / volume:.6g} atm"
    if calc_id == "gibbs":
        enthalpy, entropy, temp = (float(values[k]) for k in ("H", "S", "T"))
        if temp <= 0:
            raise ValueError("Temperature in kelvin must be greater than zero.")
        return f"ΔG = {enthalpy - temp * entropy / 1000:.6g} kJ/mol"
    if calc_id == "efficiency":
        work, heat = float(values["W"]), float(values["Q"])
        if heat <= 0 or work < 0 or work > heat:
            raise ValueError("Heat supplied must be positive and useful work must be between zero and heat supplied.")
        return f"Thermal efficiency = {work / heat * 100:.5g}%"
    if calc_id == "first_law":
        heat, work = float(values["q"]), float(values["w"])
        return f"ΔU = q + w = {heat + work:.6g} J (chemistry sign convention)"
    if calc_id == "mix_temp":
        m1, cp1, t1, m2, cp2, t2 = (float(values[k]) for k in ("m1", "cp1", "t1", "m2", "cp2", "t2"))
        capacity = m1 * cp1 + m2 * cp2
        if min(m1, cp1, m2, cp2) < 0 or capacity <= 0:
            raise ValueError("Masses and heat capacities cannot be negative; total heat capacity must be positive.")
        return f"Adiabatic final temperature = {(m1 * cp1 * t1 + m2 * cp2 * t2) / capacity:.6g} °C"
    if calc_id == "carnot":
        hot, cold = float(values["Th"]), float(values["Tc"])
        if not 0 < cold < hot:
            raise ValueError("Temperatures must satisfy 0 K < cold reservoir < hot reservoir.")
        return f"Carnot upper-bound efficiency = {(1 - cold / hot) * 100:.6g}%"
    if calc_id == "adiabatic_temp":
        t1, v1, v2, gamma = (float(values[k]) for k in ("T1", "V1", "V2", "gamma"))
        if min(t1, v1, v2) <= 0 or gamma <= 1:
            raise ValueError("Temperatures and volumes must be positive; heat-capacity ratio γ must exceed 1.")
        return f"Final temperature T₂ = {t1 * (v1 / v2) ** (gamma - 1):.6g} K"
    if calc_id == "isothermal_work":
        amount, temp, v1, v2 = (float(values[k]) for k in ("n", "T", "V1", "V2"))
        if min(amount, temp, v1, v2) <= 0:
            raise ValueError("Amount, temperature, and both volumes must be positive.")
        return f"Reversible work on system = {-amount * 8.314462618 * temp * math.log(v2 / v1):.6g} J"
    if calc_id == "gas_entropy":
        amount, cv, t1, t2, v1, v2 = (float(values[k]) for k in ("n", "Cv", "T1", "T2", "V1", "V2"))
        if min(amount, cv, t1, t2, v1, v2) <= 0:
            raise ValueError("Amount, heat capacity, temperatures, and volumes must all be positive.")
        delta_s = amount * cv * math.log(t2 / t1) + amount * 8.314462618 * math.log(v2 / v1)
        return f"Ideal-gas entropy change ΔS = {delta_s:.6g} J/K"
    if calc_id == "linear":
        a, b = float(values["a"]), float(values["b"])
        if a == 0:
            return "Every value of x is a solution." if b == 0 else "No solution: the equation is inconsistent."
        return f"x = {-b / a:.8g}"
    if calc_id == "quadratic":
        a, b, c = (float(values[k]) for k in ("a", "b", "c"))
        if a == 0:
            if b == 0:
                return "Every value of x is a solution." if c == 0 else "No solution."
            return f"Linear case: x = {-c / b:.8g}"
        discriminant = b * b - 4 * a * c
        if discriminant >= 0:
            root = math.sqrt(discriminant)
            return f"Discriminant = {discriminant:.8g}\nx₁ = {(-b + root) / (2 * a):.8g}\nx₂ = {(-b - root) / (2 * a):.8g}"
        real = -b / (2 * a)
        imaginary = math.sqrt(-discriminant) / abs(2 * a)
        return f"Discriminant = {discriminant:.8g}\nx = {real:.8g} ± {imaginary:.8g}i"
    if calc_id in {"arithmetic_sequence", "geometric_sequence"}:
        first, term_index = float(values["a1"]), float(values["n"])
        if term_index < 1 or not term_index.is_integer():
            raise ValueError("Term number n must be a positive whole number.")
        n = int(term_index)
        if calc_id == "arithmetic_sequence":
            difference = float(values["d"])
            last = first + (n - 1) * difference
            total = n * (first + last) / 2
            return f"aₙ = {last:.8g}\nSₙ = {total:.8g}"
        ratio = float(values["r"])
        last = first * ratio ** (n - 1)
        total = first * n if ratio == 1 else first * (1 - ratio ** n) / (1 - ratio)
        return f"aₙ = {last:.8g}\nSₙ = {total:.8g}"
    if calc_id == "eoq":
        demand, ordering, holding = (float(values[k]) for k in ("D", "S", "H"))
        if demand <= 0 or ordering < 0 or holding <= 0:
            raise ValueError("Demand and holding cost must be positive; order cost cannot be negative.")
        return f"Economic order quantity = {math.sqrt(2 * demand * ordering / holding):.6g} units/order"
    if calc_id == "reorder_point":
        demand, lead, safety = (float(values[k]) for k in ("d", "L", "ss"))
        if min(demand, lead, safety) < 0:
            raise ValueError("Demand, lead time, and safety stock cannot be negative.")
        return f"Reorder point = {demand * lead + safety:.6g} units"
    if calc_id == "inventory_turnover":
        usage, average = float(values["usage"]), float(values["avg"])
        if usage < 0 or average <= 0:
            raise ValueError("Annual usage cannot be negative and average inventory must be positive.")
        turnover = usage / average
        return "Inventory turnover = 0; days of supply is undefined." if turnover == 0 else f"Inventory turnover = {turnover:.6g} per year\nDays of supply = {365 / turnover:.6g} days"
    if calc_id == "risk_score":
        severity, likelihood, exposure = (float(values[k]) for k in ("severity", "likelihood", "exposure"))
        scores = (severity, likelihood, exposure)
        if any(value < 1 or value > 5 or not value.is_integer() for value in scores):
            raise ValueError("Use whole-number scores from 1 through 5 for all three inputs.")
        return f"Classroom priority score = {severity * likelihood * exposure:.0f} / 125\nUse your institution's approved risk matrix for real decisions."
    raise ValueError("Choose a supported calculation.")


_calculate_without_output_guard = _calculate


def _calculate(calc_id: str, values: dict[str, str]) -> str:
    """Run a calculator and reject overflow values that would print as infinity/NaN."""
    output = _calculate_without_output_guard(calc_id, values)
    if re.search(r"(?<![A-Za-z])(?:nan|inf(?:inity)?)(?![A-Za-z])", output, re.IGNORECASE):
        raise ValueError("The result is outside the supported numeric range; check the input magnitudes and units.")
    return output


def calculate_text(calc_id: str, values: dict[str, str]) -> str:
    """Run any of the 38 specialty calculators and return formatted result text."""
    return _calculate(calc_id, values)


def calculate(calc_id: str, values: dict[str, str]) -> CalculationResult:
    """Run a specialty calculator and return a structured CalculationResult."""
    return CalculationResult(
        calculator_id=calc_id,
        inputs=dict(values),
        text=_calculate(calc_id, values),
    )


__all__ = ["SPECIALTIES", "CalculationResult", "_calculate", "_molar_mass", "calculate", "calculate_text"]
