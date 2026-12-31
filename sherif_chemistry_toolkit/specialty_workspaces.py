"""Tkinter specialty workspace views (domain logic lives in core/)."""
from __future__ import annotations

import os
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import ttk

from .app_settings import get_course_directory
from .core.calculators import _calculate, _molar_mass
from .app_settings import get_app_data_directory
from .core.lab_notebook import LabNotebook
from .core.specialties_data import SPECIALTIES


COURSE_ROOT = Path.home() / "Desktop" / "INDUSTRIAL CHEMISTRY" / "Level 2"  # compatibility default
SUPPORTED_RESOURCE_SUFFIXES = frozenset({".pdf", ".ppt", ".pptx", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt", ".html", ".htm", ".png", ".jpg", ".jpeg"})
MAX_COURSE_FILES = 2000
MAX_COURSE_ENTRIES = 20_000


class SpecialtyWorkspace(tk.Frame):
    def __init__(self, parent, app, page_id: str):
        super().__init__(parent, bg="#0b1220")
        self.app = app
        self.page_id = page_id
        self.spec = SPECIALTIES[page_id]
        registry = getattr(app, "_specialty_workspace_instances", None)
        if isinstance(registry, dict):
            registry[page_id] = self
        self.calc_vars: dict[str, tk.StringVar] = {}
        self.calc_combo: ttk.Combobox | None = None
        self.form_frame: tk.Frame | None = None
        self.result_var = tk.StringVar(value="Choose a calculation and enter the requested values.")
        self._build()

    def _build(self):
        tk.Label(self, text=self.spec["title"], bg="#0b1220", fg="#f4f7fb", font=("Bahnschrift", 21, "bold"), anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        tk.Label(self, text=self.spec["subtitle"], bg="#0b1220", fg="#aab6c7", font=("Segoe UI", 10), anchor="w", wraplength=900, justify="left").pack(fill="x", padx=12, pady=(0, 8))
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        self.concepts_tab = tk.Frame(self.tabs, bg="#0b1220")
        self.calculator_tab = tk.Frame(self.tabs, bg="#0b1220")
        self.resources_tab = tk.Frame(self.tabs, bg="#0b1220")
        self.tabs.add(self.concepts_tab, text="Core Topics")
        self.tabs.add(self.calculator_tab, text="Calculators")
        self.references_tab = None
        if self.spec.get("references"):
            self.references_tab = tk.Frame(self.tabs, bg="#0b1220")
            self.tabs.add(self.references_tab, text="Quick Reference")
        self.tabs.add(self.resources_tab, text="My Course Files")
        self._build_concepts()
        self._build_calculator()
        if self.references_tab is not None:
            self._build_references()
        self._build_resources()

    def _card(self, parent, title: str, body: str, *, row: int):
        card = tk.Frame(parent, bg="#151f30", highlightbackground="#26364d", highlightthickness=1, padx=14, pady=10)
        card.grid(row=row, column=0, sticky="ew", padx=7, pady=5)
        tk.Label(card, text=title, bg="#151f30", fg="#71c8f4", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
        paragraph = tk.Label(card, text=body, bg="#151f30", fg="#e2e8f0", font=("Segoe UI", 9), justify="left", anchor="w", wraplength=560)
        paragraph.pack(fill="x", pady=(4, 0))
        card.bind("<Configure>", lambda event, label=paragraph: label.configure(wraplength=max(260, event.width - 32)))
        return card

    def _build_concepts(self):
        self.concepts_tab.grid_columnconfigure(0, weight=1)
        self.concepts_tab.grid_rowconfigure(0, weight=1)
        canvas = tk.Canvas(self.concepts_tab, bg="#0b1220", highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.concepts_tab, orient="vertical", command=canvas.yview)
        body = tk.Frame(canvas, bg="#0b1220")
        body.grid_columnconfigure(0, weight=1)
        window_id = canvas.create_window((0, 0), window=body, anchor="nw")
        body.bind("<Configure>", lambda _event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda event: canvas.itemconfigure(window_id, width=event.width))
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        for index, (title, explanation) in enumerate(self.spec["concepts"]):
            self._card(body, title, explanation, row=index)
        self._card(body, "Important working note", self.spec["note"], row=len(self.spec["concepts"]))

    def _build_calculator(self):
        self.calculator_tab.grid_columnconfigure(0, weight=1)
        outer = tk.Frame(self.calculator_tab, bg="#0b1220", padx=16, pady=16)
        outer.grid(row=0, column=0, sticky="new")
        tk.Label(outer, text="Select a calculation", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 10, "bold"), anchor="w").grid(row=0, column=0, sticky="w", pady=(0, 5))
        names = [item["name"] for item in self.spec["calculators"]]
        self.calc_combo = ttk.Combobox(outer, values=names, state="readonly", width=58)
        self.calc_combo.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        self.calc_combo.current(0)
        self.calc_combo.bind("<<ComboboxSelected>>", self._select_calculator)
        self.form_frame = tk.Frame(outer, bg="#0b1220")
        self.form_frame.grid(row=2, column=0, sticky="ew")
        tk.Label(outer, textvariable=self.result_var, bg="#151f30", fg="#9de5c0", font=("Segoe UI", 10, "bold"), anchor="w", justify="left", wraplength=820, padx=12, pady=10).grid(row=3, column=0, sticky="ew", pady=(12, 5))
        tk.Label(outer, text=self.spec["note"], bg="#0b1220", fg="#aab6c7", font=("Segoe UI", 9), anchor="w", justify="left", wraplength=880).grid(row=4, column=0, sticky="ew", pady=(8, 0))
        self._render_form()

    def _build_references(self):
        frame = self.references_tab
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(1, weight=1)
        search = tk.StringVar()
        search_row = tk.Frame(frame, bg="#0b1220", padx=12, pady=10)
        search_row.grid(row=0, column=0, sticky="ew")
        tk.Label(search_row, text="Find a reaction, method, or formula", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        ttk.Entry(search_row, textvariable=search).pack(side="left", fill="x", expand=True)
        body = tk.Frame(frame, bg="#0b1220")
        body.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)
        self.reference_items = list(self.spec["references"])
        self.visible_reference_items = list(self.reference_items)
        self.reference_list = tk.Listbox(body, bg="#151f30", fg="#e2e8f0", selectbackground="#167ca8", relief="flat", font=("Segoe UI", 9), activestyle="none")
        self.reference_list.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        detail_frame = tk.Frame(body, bg="#151f30", highlightbackground="#26364d", highlightthickness=1, padx=12, pady=12)
        detail_frame.grid(row=0, column=1, sticky="nsew")
        detail_frame.grid_columnconfigure(0, weight=1)
        detail_frame.grid_rowconfigure(1, weight=1)
        self.reference_title = tk.Label(detail_frame, text="Select a reference", bg="#151f30", fg="#71c8f4", font=("Segoe UI", 11, "bold"), anchor="w")
        self.reference_title.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        self.reference_detail = tk.Text(detail_frame, wrap="word", bg="#151f30", fg="#e2e8f0", relief="flat", font=("Segoe UI", 10), padx=2, pady=2)
        self.reference_detail.grid(row=1, column=0, sticky="nsew")
        self.reference_detail.insert("1.0", "Choose an item to view its summary.")
        self.reference_detail.configure(state="disabled")
        self.reference_list.bind("<<ListboxSelect>>", self._show_selected_reference)
        search.trace_add("write", lambda *_args: self._filter_references(search.get()))
        self._filter_references("")

    def _filter_references(self, query: str):
        self.visible_reference_items = [item for item in self.reference_items if query.casefold() in (item[0] + " " + item[1]).casefold()]
        self.reference_list.delete(0, "end")
        for title, _detail in self.visible_reference_items:
            self.reference_list.insert("end", title)
        if self.visible_reference_items:
            self.reference_list.selection_set(0)
            self._show_selected_reference()
        else:
            self.reference_title.configure(text="No matching reference")
            self.reference_detail.configure(state="normal")
            self.reference_detail.delete("1.0", "end")
            self.reference_detail.insert("1.0", "Try another search term.")
            self.reference_detail.configure(state="disabled")

    def _show_selected_reference(self, _event=None):
        selection = self.reference_list.curselection()
        if not selection:
            return
        title, detail = self.visible_reference_items[selection[0]]
        self.reference_title.configure(text=title)
        self.reference_detail.configure(state="normal")
        self.reference_detail.delete("1.0", "end")
        self.reference_detail.insert("1.0", detail)
        self.reference_detail.configure(state="disabled")

    def _select_calculator(self, _event=None):
        self.result_var.set("Enter the values and calculate.")
        self._render_form()

    def _render_form(self):
        if self.form_frame is None or self.calc_combo is None:
            return
        for child in self.form_frame.winfo_children():
            child.destroy()
        index = self.calc_combo.current()
        if index < 0:
            return
        calc = self.spec["calculators"][index]
        tk.Label(self.form_frame, text=calc["help"], bg="#0b1220", fg="#aab6c7", font=("Segoe UI", 9), justify="left", wraplength=840, anchor="w").grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        self.calc_vars = {}
        for row, (key, label) in enumerate(calc["inputs"], start=1):
            tk.Label(self.form_frame, text=label, bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 9), anchor="w").grid(row=row, column=0, sticky="w", padx=(0, 14), pady=3)
            variable = tk.StringVar()
            entry = ttk.Entry(self.form_frame, textvariable=variable, width=30)
            entry.grid(row=row, column=1, sticky="ew", pady=3)
            self.calc_vars[key] = variable
        self.form_frame.grid_columnconfigure(1, weight=1)
        button_row = len(calc["inputs"]) + 1
        ttk.Button(self.form_frame, text="Calculate", command=self._run_calculation).grid(row=button_row, column=0, sticky="w", pady=(9, 4))
        ttk.Button(self.form_frame, text="Save to Lab Notebook", command=self._save_last_to_notebook).grid(row=button_row, column=1, sticky="w", pady=(9, 4))

    def _run_calculation(self):
        index = self.calc_combo.current() if self.calc_combo else -1
        if index < 0:
            return
        calc = self.spec["calculators"][index]
        values = {key: variable.get().strip() for key, variable in self.calc_vars.items()}
        try:
            for key, _label in calc["inputs"]:
                if not values[key]:
                    raise ValueError("Complete every input field before calculating.")
            result = _calculate(calc["id"], values)
            input_lines = [
                f"{label}: {values[key]}"
                for key, label in calc["inputs"]
            ]
            report = (
                "Inputs\n" + "\n".join(input_lines)
                + "\n\nEquation / method\n" + calc["help"]
                + "\n\nResult\n" + result
                + "\n\nAssumptions\n" + self.spec["note"]
            )
            self._last_calc_entry = (calc, values, result)
            self.result_var.set(result)
            if hasattr(self.app, "set_output"):
                try:
                    self.app.set_output(self.app._with_export_signature(self.app._title_block(self.spec["title"] + " | " + calc["name"]) + "\n\n" + report))
                except (AttributeError, tk.TclError):
                    pass
        except (ValueError, ZeroDivisionError, OverflowError) as error:
            self.result_var.set(f"Check the inputs: {error}")

    def _save_last_to_notebook(self):
        saved = getattr(self, "_last_calc_entry", None)
        if not saved:
            self.result_var.set("Run a calculation first before saving to the Lab Notebook.")
            return
        calc, values, result = saved
        try:
            nb = LabNotebook(get_app_data_directory() / "lab_notebook.db")
            entry = nb.add_entry(
                title=f"{self.spec['title']} — {calc['name']}",
                category=self.spec["title"],
                calculator_id=calc["id"],
                inputs=values,
                result_text=result,
                tags=[self.page_id, calc["id"]],
            )
            self.result_var.set(f"{result}\n(Saved to Lab Notebook as #{entry.record_id})")
        except Exception as error:  # noqa: BLE001
            self.result_var.set(f"Could not save to Lab Notebook: {error}")

    def refresh_resources(self):
        """Reload the selected subject files after a folder setting changes."""
        for child in self.resources_tab.winfo_children():
            child.destroy()
        self._build_resources()

    def _build_resources(self):
        self.resources_tab.grid_columnconfigure(0, weight=1)
        self.resources_tab.grid_rowconfigure(1, weight=1)
        root = get_course_directory()
        self.course_root = root
        top = tk.Frame(self.resources_tab, bg="#0b1220", padx=14, pady=10)
        top.grid(row=0, column=0, sticky="ew")
        tk.Label(top, text=f"Materials from: {root}", bg="#0b1220", fg="#e2e8f0", font=("Segoe UI", 9, "bold"), anchor="w", justify="left", wraplength=560).pack(side="left", fill="x", expand=True)
        ttk.Button(top, text="Open subject folder", command=self._open_subject_folder).pack(side="right")
        list_frame = tk.Frame(self.resources_tab, bg="#0b1220")
        list_frame.grid(row=1, column=0, sticky="nsew", padx=12, pady=(0, 12))
        list_frame.grid_columnconfigure(0, weight=1)
        list_frame.grid_rowconfigure(0, weight=1)
        self.resource_list = tk.Listbox(list_frame, bg="#151f30", fg="#e2e8f0", selectbackground="#167ca8", relief="flat", font=("Segoe UI", 9), activestyle="none")
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.resource_list.yview)
        self.resource_list.configure(yscrollcommand=scrollbar.set)
        self.resource_list.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.resource_paths: list[Path] = []
        self.resource_limit_hit = False

        if root.is_dir():
            resolved_root = root.resolve()
            visited_entries = 0
            try:
                for folder in self.spec["folders"]:
                    directory = root / folder
                    if not directory.is_dir():
                        continue
                    try:
                        for item in directory.rglob("*"):
                            visited_entries += 1
                            if visited_entries > MAX_COURSE_ENTRIES:
                                self.resource_limit_hit = True
                                break
                            try:
                                if not item.is_file() or item.suffix.lower() not in SUPPORTED_RESOURCE_SUFFIXES:
                                    continue
                                resolved_item = item.resolve()
                                resolved_item.relative_to(resolved_root)
                            except (OSError, ValueError):
                                continue
                            self.resource_paths.append(item)
                            if len(self.resource_paths) >= MAX_COURSE_FILES:
                                self.resource_limit_hit = True
                                break
                        if self.resource_limit_hit:
                            break
                    except OSError:
                        continue
            except OSError as error:
                self.result_var.set(f"Could not scan the course folder: {error}")

        self.resource_paths.sort(key=lambda item: str(item).casefold())
        for path in self.resource_paths:
            self.resource_list.insert("end", f"{path.parent.name}  ·  {path.name}")
        if self.resource_limit_hit:
            self.resource_list.insert(
                "end",
                f"Resource scan stopped at a safety limit; showing no more than {MAX_COURSE_FILES:,} supported files.",
            )
        if not self.resource_paths:
            message = f"Course folder not found: {root}" if not root.is_dir() else "No supported documents found in this subject folder."
            self.resource_list.insert("end", message)
        self.resource_list.bind("<Double-Button-1>", lambda _event: self._open_selected_resource())
        controls = tk.Frame(self.resources_tab, bg="#0b1220", padx=12)
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        ttk.Button(controls, text="Open selected file", command=self._open_selected_resource).pack(side="left")
        tk.Label(controls, text="Double-click a document to open it in its installed viewer.", bg="#0b1220", fg="#aab6c7", font=("Segoe UI", 9)).pack(side="left", padx=12)
        if self.spec.get("links"):
            link_row = tk.Frame(self.resources_tab, bg="#0b1220", padx=12)
            link_row.grid(row=3, column=0, sticky="ew", pady=(0, 10))
            for label, url in self.spec["links"]:
                ttk.Button(link_row, text=label, command=lambda target=url: webbrowser.open(target)).pack(side="left", padx=(0, 8))

    def _open_selected_resource(self):
        selection = self.resource_list.curselection()
        if not selection or selection[0] >= len(self.resource_paths):
            return
        path = self.resource_paths[selection[0]]
        try:
            resolved_root = self.course_root.resolve(strict=True)
            resolved_path = path.resolve(strict=True)
            resolved_path.relative_to(resolved_root)
            if not resolved_path.is_file() or resolved_path.suffix.lower() not in SUPPORTED_RESOURCE_SUFFIXES:
                raise ValueError("Select a supported document inside the configured course folder.")
            startfile = getattr(os, "startfile", None)
            if startfile is None:
                raise OSError("Opening local documents through Windows file associations is available on Windows.")
            startfile(str(resolved_path))
        except (OSError, ValueError) as error:
            self.result_var.set(f"Could not open file: {error}")

    def _open_subject_folder(self):
        folder = self.course_root / self.spec["folders"][0]
        try:
            target = folder if folder.is_dir() else self.course_root
            startfile = getattr(os, "startfile", None)
            if startfile is None:
                raise OSError("Opening local folders through Windows Explorer is available on Windows.")
            startfile(str(target.resolve(strict=True)))
        except OSError as error:
            self.result_var.set(f"Could not open course folder: {error}")


__all__ = ["COURSE_ROOT", "MAX_COURSE_ENTRIES", "MAX_COURSE_FILES", "SPECIALTIES", "SUPPORTED_RESOURCE_SUFFIXES", "SpecialtyWorkspace"]
