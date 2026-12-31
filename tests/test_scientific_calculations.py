from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from sherif_chemistry_toolkit import chemistry_core as legacy_core
from sherif_chemistry_toolkit.app_settings import get_course_directory, load_settings, set_course_directory
from sherif_chemistry_toolkit.formula_parser import calculate_molar_mass, parse_formula_counts
from sherif_chemistry_toolkit.kinetics import (
    KINETICS_EXAMPLES,
    MAX_SIMULATION_POINTS,
    KineticsInputError,
    calculate_half_life,
    concentration_at_time,
    detect_reaction_order,
    evaluate_rate_law,
    guide_text,
    infer_rate_law_from_trials,
    instantaneous_rate,
    linear_regression,
    model_to_rows,
    simulate_concentration,
    study_explanation_text,
    transformed_concentration,
)
from sherif_chemistry_toolkit.kinetics_workspace import KineticsWorkspace
from sherif_chemistry_toolkit.periodic_table_data import PERIODIC_TABLE_DATA
from sherif_chemistry_toolkit.specialty_workspaces import SPECIALTIES, _calculate


REFERENCE_CASES = {
    "formula_mass": ({"formula": "H2O"}, "18.015 g/mol"),
    "dbe": ({"C": "6", "H": "6", "N": "0", "X": "0"}, "4.000"),
    "percent_yield": ({"actual": "8", "theoretical": "10"}, "80%"),
    "atom_economy": ({"Mp": "58.08", "np": "1", "Mr": "60"}, "96.8%"),
    "molarity": ({"n": "0.5", "V": "250"}, "2 mol/L"),
    "dilution": ({"C1": "2", "V1": "25", "C2": "0.5"}, "100 mL"),
    "titration": ({"Mt": "0.1", "Vt": "20", "Vu": "25", "nu": "1", "nt": "1"}, "0.08 mol/L"),
    "gravimetry": ({"ms": "0.5", "mp": "0.287", "Ma": "35.45", "Mp": "143.32", "na": "1", "np": "1"}, "14.1978 mass %"),
    "solution_prep": ({"M": "0.1", "V": "250", "MW": "58.44"}, "1.461 g"),
    "statistics": ({"data": "10.02,10.05,9.98"}, "0.3506%"),
    "acid_ph": ({"C": "0.1"}, "pH = 1"),
    "base_ph": ({"C": "0.1"}, "pH = 13"),
    "buffer_ph": ({"pKa": "4.75", "base": "0.1", "acid": "0.1"}, "pH = 4.75"),
    "recovery": ({"found": "9", "expected": "10"}, "90%"),
    "api_from_sg": ({"sg": "0.85"}, "34.9706 °API"),
    "sg_from_api": ({"api": "35"}, "0.849850"),
    "temp_c_f": ({"c": "25"}, "77.0000 °F"),
    "acid_value": ({"V": "5", "N": "0.1", "m": "1", "B": "0.2"}, "26.928 mg KOH/g"),
    "api_blend": ({"api1": "35", "v1": "60", "api2": "20", "v2": "40"}, "28.6571 °API"),
    "fraction_yield": ({"vf": "70", "vfeed": "100"}, "70%"),
    "heat": ({"m": "100", "cp": "4.18", "Ti": "20", "Tf": "30"}, "4180 J"),
    "ideal_gas": ({"n": "1", "T": "273.15", "V": "22.414"}, "0.999994 atm"),
    "gibbs": ({"H": "-100", "S": "-200", "T": "298"}, "-40.4 kJ/mol"),
    "efficiency": ({"W": "100", "Q": "250"}, "40%"),
    "first_law": ({"q": "100", "w": "-40"}, "60 J"),
    "mix_temp": ({"m1": "1", "cp1": "4.18", "t1": "0", "m2": "1", "cp2": "4.18", "t2": "100"}, "50 °C"),
    "carnot": ({"Th": "500", "Tc": "300"}, "40%"),
    "adiabatic_temp": ({"T1": "300", "V1": "10", "V2": "5", "gamma": "1.4"}, "395.852 K"),
    "isothermal_work": ({"n": "1", "T": "298", "V1": "1", "V2": "2"}, "-1717.42 J"),
    "gas_entropy": ({"n": "1", "Cv": "20.8", "T1": "300", "T2": "400", "V1": "1", "V2": "2"}, "11.7469 J/K"),
    "linear": ({"a": "2", "b": "-6"}, "x = 3"),
    "quadratic": ({"a": "1", "b": "-5", "c": "6"}, "x₁ = 3"),
    "arithmetic_sequence": ({"a1": "2", "d": "3", "n": "5"}, "Sₙ = 40"),
    "geometric_sequence": ({"a1": "2", "r": "3", "n": "4"}, "Sₙ = 80"),
    "eoq": ({"D": "1000", "S": "25", "H": "2"}, "158.114 units/order"),
    "reorder_point": ({"d": "10", "L": "5", "ss": "20"}, "70 units"),
    "inventory_turnover": ({"usage": "3600", "avg": "300"}, "30.4167 days"),
    "risk_score": ({"severity": "5", "likelihood": "4", "exposure": "3"}, "60 / 125"),
}

INVALID_CASES = {
    "formula_mass": {"formula": "()"},
    "dbe": {"C": "-1", "H": "6", "N": "0", "X": "0"},
    "percent_yield": {"actual": "8", "theoretical": "0"},
    "atom_economy": {"Mp": "58", "np": "1", "Mr": "0"},
    "molarity": {"n": "0.5", "V": "0"},
    "dilution": {"C1": "2", "V1": "25", "C2": "3"},
    "titration": {"Mt": "0.1", "Vt": "20", "Vu": "25", "nu": "0", "nt": "1"},
    "gravimetry": {"ms": "0", "mp": "0.287", "Ma": "35.45", "Mp": "143.32", "na": "1", "np": "1"},
    "solution_prep": {"M": "0", "V": "250", "MW": "58.44"},
    "statistics": {"data": "10.02"},
    "acid_ph": {"C": "0"},
    "base_ph": {"C": "0"},
    "buffer_ph": {"pKa": "4.75", "base": "0.1", "acid": "0"},
    "recovery": {"found": "9", "expected": "0"},
    "api_from_sg": {"sg": "0"},
    "sg_from_api": {"api": "-131.5"},
    "temp_c_f": {"c": "nan"},
    "acid_value": {"V": "5", "N": "0.1", "m": "0", "B": "0"},
    "api_blend": {"api1": "35", "v1": "0", "api2": "20", "v2": "40"},
    "fraction_yield": {"vf": "70", "vfeed": "0"},
    "heat": {"m": "-1", "cp": "4.18", "Ti": "20", "Tf": "30"},
    "ideal_gas": {"n": "1", "T": "0", "V": "22.414"},
    "gibbs": {"H": "-100", "S": "-200", "T": "0"},
    "efficiency": {"W": "260", "Q": "250"},
    "first_law": {"q": "nan", "w": "0"},
    "mix_temp": {"m1": "0", "cp1": "0", "t1": "0", "m2": "0", "cp2": "0", "t2": "100"},
    "carnot": {"Th": "300", "Tc": "500"},
    "adiabatic_temp": {"T1": "300", "V1": "10", "V2": "5", "gamma": "1"},
    "isothermal_work": {"n": "1", "T": "298", "V1": "0", "V2": "2"},
    "gas_entropy": {"n": "1", "Cv": "0", "T1": "300", "T2": "400", "V1": "1", "V2": "2"},
    "linear": {"a": "nan", "b": "1"},
    "quadratic": {"a": "1", "b": "1e308", "c": "1"},
    "arithmetic_sequence": {"a1": "2", "d": "3", "n": "0"},
    "geometric_sequence": {"a1": "2", "r": "3", "n": "0"},
    "eoq": {"D": "1000", "S": "25", "H": "0"},
    "reorder_point": {"d": "-1", "L": "5", "ss": "20"},
    "inventory_turnover": {"usage": "3600", "avg": "0"},
    "risk_score": {"severity": "6", "likelihood": "4", "exposure": "3"},
}

BOUNDARY_CASES = {
    "acid_ph": ({"C": "1e-14"}, "pH = 7"),
    "base_ph": ({"C": "1e-14"}, "pH = 7"),
    "statistics": ({"data": "2,2,2"}, "0%"),
    "fraction_yield": ({"vf": "0", "vfeed": "10"}, "0%"),
    "heat": ({"m": "10", "cp": "4", "Ti": "25", "Tf": "25"}, "0 J"),
    "efficiency": ({"W": "250", "Q": "250"}, "100%"),
    "isothermal_work": ({"n": "1", "T": "300", "V1": "2", "V2": "2"}, "0 J"),
    "gas_entropy": ({"n": "1", "Cv": "20", "T1": "300", "T2": "300", "V1": "2", "V2": "2"}, "0 J/K"),
    "linear": ({"a": "0", "b": "0"}, "Every value of x"),
    "quadratic": ({"a": "1", "b": "2", "c": "1"}, "x₁ = -1"),
    "arithmetic_sequence": ({"a1": "9", "d": "4", "n": "1"}, "Sₙ = 9"),
    "geometric_sequence": ({"a1": "9", "r": "1", "n": "4"}, "Sₙ = 36"),
    "inventory_turnover": ({"usage": "0", "avg": "100"}, "undefined"),
    "risk_score": ({"severity": "1", "likelihood": "1", "exposure": "1"}, "1 / 125"),
}


class FormulaParserTests(unittest.TestCase):
    def test_common_formulas_nested_groups_and_hydrate(self):
        self.assertEqual(parse_formula_counts("H2O"), {"H": 2, "O": 1})
        self.assertEqual(parse_formula_counts("(CH3)2CO"), {"C": 3, "H": 6, "O": 1})
        self.assertEqual(parse_formula_counts("K4[Fe(CN)6]"), {"K": 4, "Fe": 1, "C": 6, "N": 6})
        self.assertEqual(parse_formula_counts("CuSO4·5H2O"), {"Cu": 1, "S": 1, "O": 9, "H": 10})
        self.assertAlmostEqual(calculate_molar_mass("H2O").molar_mass_g_mol, 18.015, places=6)
        self.assertAlmostEqual(calculate_molar_mass("CuSO4·5H2O").molar_mass_g_mol, 249.677, places=6)

    def test_rejects_empty_malformed_unknown_and_zero_count_formulas(self):
        bad_formulas = (
            "", "()", "H2O()", "H0", "C0H2", "C-1", "Xx2", "H2O.",
            "H2O··H2O", "0H2O", "5H2O", "C6 H6", "[Fe(CN)6)", "H2O+",
        )
        for formula in bad_formulas:
            with self.subTest(formula=formula):
                with self.assertRaises(ValueError):
                    parse_formula_counts(formula)

    def test_nested_depth_and_atom_count_limits(self):
        with self.assertRaises(ValueError):
            parse_formula_counts("(" * 33 + "H" + ")" * 33)
        with self.assertRaises(ValueError):
            parse_formula_counts("H1000001")

    def test_all_118_symbols_have_a_documented_mass_basis(self):
        self.assertEqual(len(PERIODIC_TABLE_DATA), 118)
        for atomic_number, (symbol, row) in enumerate(PERIODIC_TABLE_DATA.items(), start=1):
            with self.subTest(symbol=symbol):
                self.assertEqual(row["number"], atomic_number)
                self.assertGreater(calculate_molar_mass(symbol).molar_mass_g_mol, 0)
                self.assertIn(row["atomic_weight_kind"], {"abridged_standard", "representative_mass_number"})
                self.assertTrue(row["atomic_weight_label"])
                if row["atomic_weight_kind"] == "representative_mass_number":
                    self.assertIsNone(row["standard_atomic_weight"])
                    self.assertTrue(row["atomic_weight_label"].startswith("("))
                else:
                    self.assertIsNotNone(row["standard_atomic_weight"])

    def test_representative_mass_numbers_are_disclosed_and_guarded_in_legacy_engine(self):
        result = calculate_molar_mass("Tc")
        self.assertEqual(result.representative_mass_number_elements, ("Tc",))
        with self.assertRaisesRegex(legacy_core.FormulaError, "No standard atomic weight"):
            legacy_core.molar_mass("Tc")
        with self.assertRaisesRegex(legacy_core.FormulaError, "Empty formula"):
            legacy_core.molar_mass("()")

    def test_variable_atomic_weight_ranges_keep_published_precision(self):
        result = _calculate("formula_mass", {"formula": "H"})
        self.assertIn("H [1.00784, 1.00811]", result)
        self.assertIn("uncertainty is not propagated", result)


class SpecialtyCalculatorTests(unittest.TestCase):
    def test_reference_case_exists_for_every_calculator(self):
        calculator_ids = {
            calculator["id"]
            for specialty in SPECIALTIES.values()
            for calculator in specialty["calculators"]
        }
        self.assertEqual(calculator_ids, set(REFERENCE_CASES))
        self.assertEqual(calculator_ids, set(INVALID_CASES))

    def test_reference_values_and_units_for_all_38_calculators(self):
        for calc_id, (values, expected) in REFERENCE_CASES.items():
            with self.subTest(calculator=calc_id):
                output = _calculate(calc_id, values)
                self.assertIn(expected, output)
                self.assertNotRegex(output, r"(?<![A-Za-z])(?:nan|inf(?:inity)?)(?![A-Za-z])")

    def test_invalid_input_is_rejected_for_all_38_calculators(self):
        for calc_id, values in INVALID_CASES.items():
            with self.subTest(calculator=calc_id):
                with self.assertRaises((ValueError, ZeroDivisionError, OverflowError)):
                    _calculate(calc_id, values)

    def test_boundary_cases(self):
        for calc_id, (values, expected) in BOUNDARY_CASES.items():
            with self.subTest(calculator=calc_id):
                self.assertIn(expected, _calculate(calc_id, values))

    def test_dilute_strong_acid_and_base_approach_neutral_water(self):
        acid = _calculate("acid_ph", {"C": "1e-14"})
        base = _calculate("base_ph", {"C": "1e-14"})
        self.assertIn("pH = 7", acid)
        self.assertIn("pH = 7", base)

    def test_replicate_parser_rejects_missing_measurement_fields(self):
        for raw in ("1,,2", "1,2,", ",1,2", " ; "):
            with self.subTest(data=raw):
                with self.assertRaisesRegex(ValueError, "Every replicate"):
                    _calculate("statistics", {"data": raw})


class LegacyCalculationTests(unittest.TestCase):
    def test_balancing_redox_and_electrochemistry_reference_cases(self):
        self.assertEqual(legacy_core.balance_equation("H2 + O2 -> H2O"), "2H2 + O2 = 2H2O")
        self.assertEqual(legacy_core.calc_standard_cell(0.34, -0.76), (1.1, True))
        self.assertAlmostEqual(legacy_core.calc_nernst(1.10, 2, 10), 1.07045, places=5)
        self.assertAlmostEqual(legacy_core.calc_concentration_cell(2, 0.01, 1.0), 0.0591, places=4)
        self.assertEqual(legacy_core.species_element_counts("MnO4-")[3], {"Mn": 1, "O": 4})
        redox = legacy_core.analyze_redox("MnO4- + Fe2+ = Mn2+ + Fe3+")
        self.assertEqual(redox["oxidizing_agent"], "MnO4-")
        self.assertEqual(redox["reducing_agent"], "Fe2+")

    def test_kinetics_integrated_law_and_regression_cases(self):
        self.assertAlmostEqual(concentration_at_time(1, 1.0, 0.1, 10.0), math.exp(-1), places=12)
        self.assertAlmostEqual(calculate_half_life(1, 0.1).value, math.log(2) / 0.1, places=12)
        fit = linear_regression([1, 2, 3], [2, 4, 6])
        self.assertAlmostEqual(fit.slope, 2.0)
        self.assertAlmostEqual(fit.r_squared, 1.0)

    def test_kinetics_rate_law_inference_and_order_detection(self):
        known = evaluate_rate_law(0.5, {"A": 0.2, "B": 0.1}, {"A": 2.0, "B": 1.0})
        self.assertAlmostEqual(known.rate_value, 0.002)
        self.assertEqual(known.overall_order, 3.0)
        inferred = infer_rate_law_from_trials(KINETICS_EXAMPLES["rate_law"]["trials"], ["A", "B"])
        self.assertEqual(inferred.display_orders, {"A": 2.0, "B": 1.0})
        self.assertAlmostEqual(inferred.rate_constant, 0.5)
        self.assertAlmostEqual(inferred.log_r_squared, 1.0)
        detected = detect_reaction_order(KINETICS_EXAMPLES["first_order"]["time_data"])
        self.assertEqual(detected.best_fit.order, 1)
        self.assertAlmostEqual(detected.fits[1].inferred_k, 0.02, places=4)

    def test_kinetics_half_life_simulation_rates_and_transforms(self):
        self.assertAlmostEqual(calculate_half_life(0, 0.1, 1.0).value, 5.0)
        self.assertAlmostEqual(calculate_half_life(1, 0.1).value, math.log(2) / 0.1)
        self.assertAlmostEqual(calculate_half_life(2, 0.1, 1.0).value, 10.0)
        self.assertAlmostEqual(concentration_at_time(0, 1.0, 0.1, 10), 0.0)
        self.assertAlmostEqual(concentration_at_time(2, 1.0, 0.1, 10), 0.5)
        self.assertEqual(transformed_concentration(1, 0.0), None)
        self.assertAlmostEqual(transformed_concentration(2, 0.5), 2.0)
        points = simulate_concentration(1, 1.0, 0.1, 2.0, points=3)
        self.assertEqual(len(points), 3)
        self.assertAlmostEqual(points[1].concentration, math.exp(-0.1))
        self.assertEqual(len(model_to_rows(points)), 3)
        rate, tangent = instantaneous_rate(1, 0.1, 1.0, 0.0)
        self.assertAlmostEqual(rate, 0.1)
        self.assertAlmostEqual(tangent, -0.1)
        self.assertIn("Integrated rate laws", guide_text())
        self.assertIn("mechanism", study_explanation_text())

    def test_kinetics_rejects_underdetermined_and_invalid_series(self):
        with self.assertRaises(KineticsInputError):
            linear_regression([1.0], [2.0])
        with self.assertRaises(KineticsInputError):
            linear_regression([1.0, 1.0], [2.0, 3.0])
        with self.assertRaises(KineticsInputError):
            infer_rate_law_from_trials([{"A": 0.1, "rate": 0.01}])
        with self.assertRaises(KineticsInputError):
            detect_reaction_order([(0.0, 1.0), (1.0, -0.1), (2.0, 0.2)])
        with self.assertRaises(KineticsInputError):
            simulate_concentration(1, 1.0, 0.1, 0.0)
        with self.assertRaises(KineticsInputError):
            instantaneous_rate(9, 0.1, 1.0, 0.0)

    def test_kinetics_rejects_nonfinite_values_and_reports_overflow(self):
        from sherif_chemistry_toolkit.kinetics import evaluate_rate_law

        with self.assertRaises(KineticsInputError):
            linear_regression([0.0, math.nan], [1.0, 2.0])
        with self.assertRaises(KineticsInputError):
            concentration_at_time(1, 1.0, math.inf, 1.0)
        with self.assertRaises(KineticsInputError):
            calculate_half_life(1, math.nan)
        with self.assertRaises(KineticsInputError):
            evaluate_rate_law(1.0, {"A": 1.0}, {"A": math.nan})

    def test_kinetics_rejects_rounded_orders_and_unbounded_simulations(self):
        workspace = KineticsWorkspace.__new__(KineticsWorkspace)
        with self.assertRaisesRegex(KineticsInputError, "whole number"):
            workspace._parse_order("1.5")
        with self.assertRaisesRegex(KineticsInputError, "finite"):
            workspace._parse_float("nan", "rate constant")
        with self.assertRaises(KineticsInputError):
            simulate_concentration(1, 1.0, 0.1, 1.0, points=MAX_SIMULATION_POINTS + 1)
        with self.assertRaises(KineticsInputError):
            simulate_concentration(1, 1.0, 0.1, 1.0, points=2.5)


class SettingsTests(unittest.TestCase):
    def test_course_folder_setting_round_trip_and_invalid_json_fallback(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            base = Path(temporary_directory)
            settings_file = base / "settings.json"
            course_folder = base / "course"
            course_folder.mkdir()
            saved = set_course_directory(course_folder, settings_file)
            self.assertEqual(saved, course_folder.resolve())
            self.assertEqual(get_course_directory(settings_file), saved)
            self.assertEqual(load_settings(settings_file)["schema_version"], 1)
            settings_file.write_text("{invalid json", encoding="utf-8")
            self.assertEqual(get_course_directory(settings_file).name, "Level 2")
            with self.assertRaises(OSError):
                set_course_directory(base / "missing", settings_file)


if __name__ == "__main__":
    unittest.main()
