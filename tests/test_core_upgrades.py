"""Comprehensive headless tests for refactored core, legacy replacements, and new scientific engines."""
from __future__ import annotations

import csv
import math
import tempfile
import unittest
from pathlib import Path

from sherif_chemistry_toolkit import cli
from sherif_chemistry_toolkit.core import (
    COMMON_GAS_CONSTANTS,
    SPECIALTIES,
    LabNotebook,
    UnitError,
    calculate,
    calculate_text,
    convert_unit,
    debye_huckel_gamma,
    format_with_uncertainty,
    grubbs_outlier_test,
    ionic_strength,
    list_units,
    load_plugins_from_directory,
    monte_carlo_propagate,
    parse_quantity,
    peng_robinson_pressure,
    propagate_uncertainty,
    van_der_waals_pressure,
)
from sherif_chemistry_toolkit.core.legacy_replacements import (
    analyze_redox,
    balance_equation,
    calc_concentration_cell,
    calc_nernst,
    calc_standard_cell,
    species_element_counts,
)
from sherif_chemistry_toolkit.formula_parser import calculate_molar_mass, parse_formula_counts
from sherif_chemistry_toolkit.kinetics import (
    KINETICS_EXAMPLES,
    calculate_half_life,
    concentration_at_time,
    detect_reaction_order,
    infer_rate_law_from_trials,
    linear_regression,
)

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



class CoreRefactoredCalculatorsTests(unittest.TestCase):
    def test_all_38_calculators_run_without_tkinter(self):
        calc_ids = {c["id"] for s in SPECIALTIES.values() for c in s["calculators"]}
        self.assertEqual(len(calc_ids), 38)
        for calc_id, (values, expected) in REFERENCE_CASES.items():
            with self.subTest(calculator=calc_id):
                res = calculate(calc_id, values)
                self.assertIn(expected, res.text)

    def test_all_38_calculators_reject_invalid_inputs(self):
        for calc_id, values in INVALID_CASES.items():
            with self.subTest(calculator=calc_id):
                with self.assertRaises((ValueError, ZeroDivisionError, OverflowError)):
                    calculate_text(calc_id, values)

    def test_boundary_cases(self):
        for calc_id, (values, expected) in BOUNDARY_CASES.items():
            with self.subTest(calculator=calc_id):
                self.assertIn(expected, calculate_text(calc_id, values))

    def test_formula_parser_and_kinetics_headless(self):
        self.assertEqual(parse_formula_counts("CuSO4·5H2O"), {"Cu": 1, "S": 1, "O": 9, "H": 10})
        self.assertAlmostEqual(calculate_molar_mass("H2O").molar_mass_g_mol, 18.015, places=6)
        self.assertAlmostEqual(concentration_at_time(1, 1.0, 0.1, 10.0), math.exp(-1), places=12)
        self.assertAlmostEqual(calculate_half_life(1, 0.1).value, math.log(2) / 0.1, places=12)
        self.assertAlmostEqual(linear_regression([1, 2, 3], [2, 4, 6]).r_squared, 1.0)
        inferred = infer_rate_law_from_trials(KINETICS_EXAMPLES["rate_law"]["trials"], ["A", "B"])
        self.assertEqual(inferred.display_orders, {"A": 2.0, "B": 1.0})
        detected = detect_reaction_order(KINETICS_EXAMPLES["first_order"]["time_data"])
        self.assertEqual(detected.best_fit.order, 1)


class SmartUnitsTests(unittest.TestCase):
    def test_pressure_temperature_volume_energy_conversions(self):
        self.assertAlmostEqual(convert_unit(1.0, "atm", "kPa"), 101.325, places=6)
        self.assertAlmostEqual(convert_unit(25.0, "°C", "K"), 298.15, places=6)
        self.assertAlmostEqual(convert_unit(0.0, "C", "F"), 32.0, places=6)
        self.assertAlmostEqual(convert_unit(250.0, "mL", "L"), 0.25, places=6)
        self.assertAlmostEqual(convert_unit(1.0, "kcal", "kJ"), 4.184, places=6)
        val, unit = parse_quantity("2.0 atm", target_unit="bar")
        self.assertEqual(unit, "bar")
        self.assertAlmostEqual(val, 2.0265, places=4)
        self.assertIn("pressure", list_units())

    def test_rejects_incompatible_and_below_absolute_zero(self):
        with self.assertRaises(UnitError):
            convert_unit(1.0, "atm", "g")
        with self.assertRaises(UnitError):
            convert_unit(-300.0, "C", "K")
        with self.assertRaises(UnitError):
            convert_unit(1.0, "unknown_unit", "mL")


class UncertaintyEngineTests(unittest.TestCase):
    def test_analytical_sympy_propagation_matches_theory(self):
        # q = m * cp * (Tf - Ti)
        res = propagate_uncertainty(
            "m * cp * (Tf - Ti)",
            values={"m": 100.0, "cp": 4.184, "Tf": 30.0, "Ti": 20.0},
            uncertainties={"m": 0.1, "cp": 0.0, "Tf": 0.1, "Ti": 0.1},
        )
        self.assertAlmostEqual(res.value, 4184.0, places=6)
        # Expected u = sqrt((41.84*0.1)^2 + (418.4*0.1)^2 + (-418.4*0.1)^2)
        expected_u = math.sqrt((41.84 * 0.1) ** 2 + 2 * (418.4 * 0.1) ** 2)
        self.assertAlmostEqual(res.uncertainty, expected_u, places=5)
        self.assertAlmostEqual(sum(res.contributions_pct.values()), 100.0, places=5)
        self.assertGreater(res.contributions_pct["Tf"], res.contributions_pct["m"])

    def test_monte_carlo_agrees_with_analytical(self):
        ana = propagate_uncertainty("a / b", {"a": 10.0, "b": 2.0}, {"a": 0.2, "b": 0.04})
        mc = monte_carlo_propagate("a / b", {"a": 10.0, "b": 2.0}, {"a": 0.2, "b": 0.04}, samples=15000, seed=7)
        self.assertAlmostEqual(mc.value, ana.value, delta=0.02)
        self.assertAlmostEqual(mc.uncertainty, ana.uncertainty, delta=0.02)

    def test_format_with_uncertainty(self):
        self.assertEqual(format_with_uncertainty(12.3456, 0.0234, sig_figs=2), "12.346 ± 0.023")
        self.assertEqual(format_with_uncertainty(4184.2, 59.3, sig_figs=2), "4184 ± 59")


class NonIdealAndStatisticsTests(unittest.TestCase):
    def test_real_gas_eos_pressures_lower_than_ideal_for_co2(self):
        co2 = COMMON_GAS_CONSTANTS["CO2"]
        ideal_p = 1.0 * 0.082057366 * 300.0 / 1.0
        vdw_p = van_der_waals_pressure(1.0, 300.0, 1.0, co2.vdw_a, co2.vdw_b)
        pr_p = peng_robinson_pressure(1.0, 300.0, 1.0, co2.tc_k, co2.pc_atm, co2.omega)
        self.assertLess(vdw_p, ideal_p)
        self.assertLess(pr_p, ideal_p)
        with self.assertRaises(ValueError):
            van_der_waals_pressure(1.0, 300.0, 0.01, co2.vdw_a, co2.vdw_b)

    def test_ionic_strength_and_debye_huckel(self):
        # 0.01 M NaCl -> I = 0.01 M
        i_val = ionic_strength([(0.01, +1), (0.01, -1)])
        self.assertAlmostEqual(i_val, 0.01, places=8)
        gamma_lim = debye_huckel_gamma(i_val, +1, -1, extended=False)
        gamma_ext = debye_huckel_gamma(i_val, +1, -1, extended=True)
        self.assertAlmostEqual(gamma_lim, 10 ** (-0.0509), places=4)
        self.assertTrue(gamma_lim < gamma_ext < 1.0)

    def test_grubbs_outlier_test(self):
        res_out = grubbs_outlier_test([10.0, 10.1, 9.9, 10.05, 14.0])
        self.assertTrue(res_out.is_outlier)
        self.assertEqual(res_out.suspect_value, 14.0)
        res_clean = grubbs_outlier_test([10.0, 10.1, 9.9, 10.05, 10.02])
        self.assertFalse(res_clean.is_outlier)


class LegacyReplacementsTests(unittest.TestCase):
    def test_balancing_electrochemistry_and_redox(self):
        self.assertEqual(balance_equation("H2 + O2 -> H2O"), "2H2 + O2 = 2H2O")
        self.assertEqual(balance_equation("Fe + O2 -> Fe2O3"), "4Fe + 3O2 = 2Fe2O3")
        self.assertEqual(calc_standard_cell(0.34, -0.76), (1.1, True))
        self.assertAlmostEqual(calc_nernst(1.10, 2, 10), 1.07042, places=5)  # exact RT/(nF)*ln(Q) at 298.15 K
        self.assertAlmostEqual(calc_concentration_cell(2, 0.01, 1.0), 0.05916, places=4)  # exact RT/(nF)*ln(100)
        self.assertEqual(species_element_counts("MnO4-")[3], {"Mn": 1, "O": 4})
        redox = analyze_redox("MnO4- + Fe2+ = Mn2+ + Fe3+")
        self.assertEqual(redox["oxidizing_agent"], "MnO4-")
        self.assertEqual(redox["reducing_agent"], "Fe2+")


class PluginAndLabNotebookTests(unittest.TestCase):
    def test_loads_example_water_treatment_plugin(self):
        plugin_dir = Path(__file__).resolve().parent.parent / "plugins_example"
        registry, errors = load_plugins_from_directory(plugin_dir)
        self.assertEqual(errors, [])
        out = registry.run("water_total_hardness", {"Ca": 40.0, "Mg": 10.0})
        self.assertIn("141.06 mg/L as CaCO3", out)
        self.assertIn("Hard", out)

    def test_lab_notebook_crud_search_and_csv_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "lab.db"
            nb = LabNotebook(db_path)
            entry = nb.add_entry(
                title="NaOH Titration Run 1",
                category="Analytical",
                calculator_id="titration",
                inputs={"Mt": 0.1, "Vt": 20.0},
                result_text="0.08 mol/L",
                tags=["lab1", "titration"],
                notes="Sharp phenolphthalein endpoint",
            )
            self.assertEqual(len(nb.list_entries(query="phenolphthalein")), 1)
            self.assertEqual(len(nb.list_entries(category="analytical")), 1)
            csv_file = nb.export_csv(Path(tmp) / "export.csv")
            with csv_file.open(encoding="utf-8") as handle:
                rows = list(csv.reader(handle))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[1][2], "NaOH Titration Run 1")
            self.assertTrue(nb.delete_entry(entry.record_id))
            self.assertEqual(nb.list_entries(), [])


class CLITests(unittest.TestCase):
    def test_cli_commands_exit_zero(self):
        self.assertEqual(cli.main(["calc", "formula_mass", "formula=H2O"]), 0)
        self.assertEqual(cli.main(["convert", "1", "atm", "kPa"]), 0)
        self.assertEqual(cli.main(["balance", "H2 + O2 -> H2O"]), 0)
        self.assertEqual(cli.main(["real-gas", "CO2", "--n", "1", "--T", "300", "--V", "1"]), 0)
        self.assertEqual(cli.main(["grubbs", "10", "10.1", "9.9", "14"]), 0)


if __name__ == "__main__":
    unittest.main()
