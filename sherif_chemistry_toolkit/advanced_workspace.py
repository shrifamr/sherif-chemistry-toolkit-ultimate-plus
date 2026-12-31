"""Tkinter workspace integrating Units, Uncertainty, Non-Ideal EOS, Simulators, Plugins, and Lab Notebook."""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk

from .app_settings import get_app_data_directory
from .core import (
    COMMON_GAS_CONSTANTS,
    LabNotebook,
    convert_unit,
    grubbs_outlier_test,
    list_units,
    load_plugins_from_directory,
    peng_robinson_pressure,
    propagate_uncertainty,
    save_pv_plot_png,
    save_titration_plot_png,
    simulate_pv_isotherm,
    simulate_titration_curve,
    van_der_waals_pressure,
)

BG = "#0b1220"
CARD = "#151f30"
FG = "#e2e8f0"
MUTED = "#aab6c7"
ACCENT = "#71c8f4"
SUCCESS = "#9de5c0"


def default_notebook_path() -> Path:
    return get_app_data_directory() / "lab_notebook.db"


class AdvancedLabWorkspace(tk.Frame):
    """Unified GUI workspace for the v2/v3 scientific engines."""

    def __init__(self, parent, app=None, *, db_path: Path | None = None, plugins_dir: Path | None = None):
        super().__init__(parent, bg=BG)
        self.app = app
        self.notebook = LabNotebook(db_path or default_notebook_path())
        self.plugins_dir = plugins_dir or (Path(__file__).resolve().parent.parent / "plugins_example")
        self.plugin_registry, self.plugin_errors = load_plugins_from_directory(self.plugins_dir)
        self._build()

    def _build(self) -> None:
        tk.Label(
            self,
            text="Advanced Lab & Scientific Studio",
            bg=BG,
            fg="#f4f7fb",
            font=("Bahnschrift", 20, "bold"),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(
            self,
            text="Smart Units, Uncertainty Propagation, Real-Gas EOS, Simulators, Plugins & SQLite Lab Notebook.",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", padx=12, pady=(0, 8))

        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        self._build_units_tab(tabs)
        self._build_uncertainty_tab(tabs)
        self._build_nonideal_tab(tabs)
        self._build_simulators_tab(tabs)
        self._build_notebook_tab(tabs)
        self._build_plugins_tab(tabs)

    def _build_units_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Smart Units")
        val_var = tk.StringVar(value="1")
        from_var = tk.StringVar(value="atm")
        to_var = tk.StringVar(value="kPa")
        out_var = tk.StringVar(value="Enter a value and compatible units.")
        all_units = sorted({u for items in list_units().values() for u in items})

        for row, (label, var, widget_type) in enumerate(
            (("Value", val_var, "entry"), ("From unit", from_var, "combo"), ("To unit", to_var, "combo"))
        ):
            tk.Label(frame, text=label, bg=BG, fg=FG).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
            if widget_type == "entry":
                ttk.Entry(frame, textvariable=var, width=28).grid(row=row, column=1, sticky="ew", pady=4)
            else:
                ttk.Combobox(frame, textvariable=var, values=all_units, width=25).grid(row=row, column=1, sticky="ew", pady=4)

        def run_convert() -> None:
            try:
                out = convert_unit(float(val_var.get()), from_var.get(), to_var.get())
                out_var.set(f"{val_var.get()} {from_var.get()} = {out:.8g} {to_var.get()}")
            except Exception as exc:  # noqa: BLE001
                out_var.set(f"Error: {exc}")

        ttk.Button(frame, text="Convert", command=run_convert).grid(row=3, column=0, sticky="w", pady=10)
        tk.Label(frame, textvariable=out_var, bg=CARD, fg=SUCCESS, font=("Segoe UI", 10, "bold"), padx=12, pady=10, anchor="w").grid(row=4, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        frame.grid_columnconfigure(1, weight=1)

    def _build_uncertainty_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Uncertainty")
        expr_var = tk.StringVar(value="m * cp * (Tf - Ti)")
        val_var = tk.StringVar(value='{"m": 100, "cp": 4.184, "Tf": 30, "Ti": 20}')
        unc_var = tk.StringVar(value='{"m": 0.1, "cp": 0, "Tf": 0.1, "Ti": 0.1}')
        out_var = tk.StringVar(value="Enter an expression plus JSON values and uncertainties.")

        for row, (label, var) in enumerate(
            (("Expression", expr_var), ("Values (JSON)", val_var), ("Uncertainties (JSON)", unc_var))
        ):
            tk.Label(frame, text=label, bg=BG, fg=FG).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
            ttk.Entry(frame, textvariable=var, width=56).grid(row=row, column=1, sticky="ew", pady=4)

        def run_prop() -> None:
            try:
                res = propagate_uncertainty(expr_var.get(), json.loads(val_var.get()), json.loads(unc_var.get()))
                lines = [f"Result: {res.formatted}"]
                if res.relative_uncertainty_pct is not None:
                    lines.append(f"Relative uncertainty: {res.relative_uncertainty_pct:.4g}%")
                for k, pct in res.contributions_pct.items():
                    lines.append(f"  {k}: {pct:.2f}% of total variance")
                out_var.set("\n".join(lines))
            except Exception as exc:  # noqa: BLE001
                out_var.set(f"Error: {exc}")

        ttk.Button(frame, text="Propagate (SymPy)", command=run_prop).grid(row=3, column=0, sticky="w", pady=10)
        tk.Label(frame, textvariable=out_var, bg=CARD, fg=SUCCESS, font=("Segoe UI", 10), padx=12, pady=10, justify="left", anchor="w").grid(row=4, column=0, columnspan=2, sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

    def _build_nonideal_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Real Gas & Outliers")
        gas_var = tk.StringVar(value="CO2")
        n_var, t_var, v_var = tk.StringVar(value="1"), tk.StringVar(value="300"), tk.StringVar(value="1")
        out_var = tk.StringVar(value="Compare Ideal vs. van der Waals vs. Peng–Robinson pressure.")
        rep_var = tk.StringVar(value="10.0, 10.1, 9.9, 10.05, 14.0")
        grubbs_out = tk.StringVar(value="Enter comma-separated replicate measurements (n=3..20).")

        ttk.Label(frame, text="Gas").grid(row=0, column=0, sticky="w", pady=3)
        ttk.Combobox(frame, textvariable=gas_var, values=sorted(COMMON_GAS_CONSTANTS), state="readonly").grid(row=0, column=1, sticky="ew", pady=3)
        for row, (label, var) in enumerate((("Moles (n)", n_var), ("Temperature (K)", t_var), ("Volume (L)", v_var)), start=1):
            tk.Label(frame, text=label, bg=BG, fg=FG).grid(row=row, column=0, sticky="w", pady=3)
            ttk.Entry(frame, textvariable=var).grid(row=row, column=1, sticky="ew", pady=3)

        def run_gas() -> None:
            try:
                p = COMMON_GAS_CONSTANTS[gas_var.get()]
                n, t, v = float(n_var.get()), float(t_var.get()), float(v_var.get())
                p_ideal = n * 0.082057366 * t / v
                p_vdw = van_der_waals_pressure(n, t, v, p.vdw_a, p.vdw_b)
                p_pr = peng_robinson_pressure(n, t, v, p.tc_k, p.pc_atm, p.omega)
                out_var.set(f"Ideal: {p_ideal:.4f} atm  |  van der Waals: {p_vdw:.4f} atm  |  Peng–Robinson: {p_pr:.4f} atm")
            except Exception as exc:  # noqa: BLE001
                out_var.set(f"Error: {exc}")

        def run_grubbs() -> None:
            try:
                nums = [float(x.strip()) for x in rep_var.get().split(",") if x.strip()]
                r = grubbs_outlier_test(nums)
                verdict = "OUTLIER" if r.is_outlier else "not an outlier"
                grubbs_out.set(f"Suspect {r.suspect_value:g} → {verdict} (G={r.g_statistic:.4f}, G_crit={r.g_critical:.4f})")
            except Exception as exc:  # noqa: BLE001
                grubbs_out.set(f"Error: {exc}")

        ttk.Button(frame, text="Calculate Real-Gas Pressure", command=run_gas).grid(row=4, column=0, sticky="w", pady=8)
        tk.Label(frame, textvariable=out_var, bg=CARD, fg=SUCCESS, padx=10, pady=8, anchor="w").grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 14))
        tk.Label(frame, text="Grubbs' Outlier Test (replicates)", bg=BG, fg=ACCENT, font=("Segoe UI", 10, "bold")).grid(row=6, column=0, columnspan=2, sticky="w", pady=(6, 3))
        ttk.Entry(frame, textvariable=rep_var).grid(row=7, column=0, columnspan=2, sticky="ew", pady=3)
        ttk.Button(frame, text="Run Grubbs' Test", command=run_grubbs).grid(row=8, column=0, sticky="w", pady=6)
        tk.Label(frame, textvariable=grubbs_out, bg=CARD, fg=SUCCESS, padx=10, pady=8, anchor="w").grid(row=9, column=0, columnspan=2, sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

    def _build_simulators_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Simulators")
        status_var = tk.StringVar(value="Generate publication-ready titration or P–V isotherm PNG plots.")

        def export_titration() -> None:
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")], initialfile="titration_curve.png")
            if not path:
                return
            try:
                curve = simulate_titration_curve(0.1, 25.0, 0.1, pka=4.75)
                save_titration_plot_png(curve, path)
                status_var.set(f"Saved titration plot to {path} (eq={curve.equivalence_volume_ml:.2f} mL, pH={curve.equivalence_ph:.2f})")
            except Exception as exc:  # noqa: BLE001
                status_var.set(f"Error: {exc}")

        def export_pv() -> None:
            path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")], initialfile="pv_isotherm.png")
            if not path:
                return
            try:
                iso = simulate_pv_isotherm("CO2", 300.0)
                save_pv_plot_png(iso, path)
                status_var.set(f"Saved CO2 P–V isotherm plot to {path}")
            except Exception as exc:  # noqa: BLE001
                status_var.set(f"Error: {exc}")

        ttk.Button(frame, text="Export Weak-Acid Titration Curve (PNG)", command=export_titration).pack(anchor="w", pady=6)
        ttk.Button(frame, text="Export CO₂ P–V Isotherm Comparison (PNG)", command=export_pv).pack(anchor="w", pady=6)
        tk.Label(frame, textvariable=status_var, bg=CARD, fg=SUCCESS, padx=12, pady=10, wraplength=760, justify="left", anchor="w").pack(fill="x", pady=(12, 0))

    def _build_notebook_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Lab Notebook")
        status_var = tk.StringVar(value="")
        listbox = tk.Listbox(frame, bg=CARD, fg=FG, selectbackground="#167ca8", relief="flat", font=("Segoe UI", 9))
        listbox.pack(fill="both", expand=True, pady=(0, 8))

        def refresh() -> None:
            listbox.delete(0, "end")
            entries = self.notebook.list_entries()
            for item in entries:
                listbox.insert("end", f"#{item.record_id} | {item.category} | {item.title} — {item.result_text.splitlines()[0]}")
            status_var.set(f"{len(entries)} saved lab entries.")

        def export_html() -> None:
            path = filedialog.asksaveasfilename(defaultextension=".html", filetypes=[("HTML Report", "*.html")], initialfile="lab_report.html")
            if path:
                self.notebook.export_html_report(path)
                status_var.set(f"Exported printable HTML report: {path}")

        def export_csv() -> None:
            path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV File", "*.csv")], initialfile="lab_notebook.csv")
            if path:
                self.notebook.export_csv(path)
                status_var.set(f"Exported CSV: {path}")

        controls = tk.Frame(frame, bg=BG)
        controls.pack(fill="x")
        ttk.Button(controls, text="Refresh", command=refresh).pack(side="left", padx=(0, 6))
        ttk.Button(controls, text="Export Printable HTML/PDF", command=export_html).pack(side="left", padx=(0, 6))
        ttk.Button(controls, text="Export CSV", command=export_csv).pack(side="left")
        tk.Label(frame, textvariable=status_var, bg=BG, fg=MUTED, anchor="w").pack(fill="x", pady=(6, 0))
        refresh()

    def _build_plugins_tab(self, tabs: ttk.Notebook) -> None:
        frame = tk.Frame(tabs, bg=BG, padx=16, pady=16)
        tabs.add(frame, text="Plugins")
        plugins = self.plugin_registry.list_plugins()
        listbox = tk.Listbox(frame, bg=CARD, fg=FG, relief="flat", font=("Segoe UI", 9))
        listbox.pack(fill="both", expand=True)
        for p in plugins:
            listbox.insert("end", f"[{p.category}] {p.name} (id={p.plugin_id}, v{p.version}) — {p.description}")
        if not plugins:
            listbox.insert("end", f"No plugins loaded from {self.plugins_dir}")
        for err in self.plugin_errors:
            listbox.insert("end", f"Plugin load error: {err}")


__all__ = ["AdvancedLabWorkspace", "default_notebook_path"]
