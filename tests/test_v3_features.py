"""Tests for v3 features: titration & P-V simulators, matplotlib PNG export, and HTML lab reports."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sherif_chemistry_toolkit.core import (
    LabNotebook,
    export_series_csv,
    save_pv_plot_png,
    save_titration_plot_png,
    simulate_pv_isotherm,
    simulate_titration_curve,
)


class SimulatorTests(unittest.TestCase):
    def test_strong_acid_titration_equivalence_at_ph_7(self):
        curve = simulate_titration_curve(0.1, 25.0, 0.1)
        self.assertAlmostEqual(curve.equivalence_volume_ml, 25.0, places=6)
        self.assertAlmostEqual(curve.equivalence_ph, 7.0, places=4)
        self.assertIsNone(curve.half_equivalence_ml)
        self.assertLess(curve.ph_values[0], 1.5)
        self.assertGreater(curve.ph_values[-1], 12.0)

    def test_weak_acid_titration_half_eq_matches_pka_and_eq_above_7(self):
        pka = 4.75
        curve = simulate_titration_curve(0.1, 25.0, 0.1, pka=pka, points=101)
        self.assertAlmostEqual(curve.equivalence_volume_ml, 25.0, places=6)
        self.assertAlmostEqual(curve.half_equivalence_ml, 12.5, places=6)
        self.assertGreater(curve.equivalence_ph, 8.0)
        # Find pH closest to half-equivalence volume (12.5 mL)
        idx = min(range(len(curve.volumes_ml)), key=lambda i: abs(curve.volumes_ml[i] - 12.5))
        self.assertAlmostEqual(curve.ph_values[idx], pka, delta=0.05)

    def test_pv_isotherm_real_vs_ideal_and_png_export(self):
        iso = simulate_pv_isotherm("CO2", 300.0, n_moles=1.0, v_min_l=0.4, v_max_l=2.0, points=25)
        self.assertEqual(len(iso.volumes_l), 25)
        self.assertLess(iso.vdw_atm[-1], iso.ideal_atm[-1])
        self.assertLess(iso.pr_atm[-1], iso.ideal_atm[-1])
        with tempfile.TemporaryDirectory() as tmp:
            titration_png = save_titration_plot_png(
                simulate_titration_curve(0.1, 25.0, 0.1, pka=4.75),
                Path(tmp) / "titration.png",
            )
            pv_png = save_pv_plot_png(iso, Path(tmp) / "pv.png")
            csv_path = export_series_csv(
                ["V_L", "Ideal_atm", "vdW_atm", "PR_atm"],
                list(zip(iso.volumes_l, iso.ideal_atm, iso.vdw_atm, iso.pr_atm)),
                Path(tmp) / "pv.csv",
            )
            self.assertGreater(titration_png.stat().st_size, 5_000)
            self.assertGreater(pv_png.stat().st_size, 5_000)
            self.assertGreater(csv_path.stat().st_size, 100)


class PrintableReportTests(unittest.TestCase):
    def test_html_report_escapes_content_and_renders_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            nb = LabNotebook(Path(tmp) / "lab.db")
            nb.add_entry(
                title="Buffer <Check> & Run",
                category="Analytical",
                calculator_id="buffer_ph",
                inputs={"pKa": 4.75, "base": 0.1, "acid": 0.1},
                result_text="Henderson–Hasselbalch pH = 4.75",
                notes="Verified with calibrated electrode",
                tags=["buffer", "week4"],
            )
            report_path = nb.export_html_report(Path(tmp) / "report.html")
            html_text = report_path.read_text(encoding="utf-8")
            self.assertIn("Buffer &lt;Check&gt; &amp; Run", html_text)
            self.assertIn("window.print()", html_text)
            self.assertIn("Henderson–Hasselbalch pH = 4.75", html_text)
            self.assertIn("week4", html_text)


if __name__ == "__main__":
    unittest.main()
