from __future__ import annotations

import math
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

from . import theme
from .kinetics import (
    KINETICS_EXAMPLES,
    KineticsInputError,
    MAX_SIMULATION_POINTS,
    calculate_half_life,
    concentration_at_time,
    detect_reaction_order,
    evaluate_rate_law,
    format_number,
    format_order,
    guide_text,
    infer_rate_law_from_trials,
    instantaneous_rate,
    model_to_rows,
    simulate_concentration,
    study_explanation_text,
)
from .widgets import StatCard


def _normalize_columns(columns: list[tuple[str, str]] | list[str]) -> list[tuple[str, str]]:
    normalized: list[tuple[str, str]] = []
    for column in columns:
        if isinstance(column, tuple):
            normalized.append(column)
        else:
            normalized.append((column, column))
    return normalized


def _configure_auto_wrap(label: tk.Label, padding: int = 18, minimum: int = 120) -> tk.Label:
    state = {"job": None}

    def apply_wrap() -> None:
        state["job"] = None
        width = label.winfo_width()
        if width > 1:
            target = max(width - padding, minimum)
            current = int(label.cget("wraplength") or 0)
            if abs(current - target) >= 6:
                label.configure(wraplength=target)

    def update_wrap(_event=None) -> None:
        job = state["job"]
        if job is not None:
            label.after_cancel(job)
        state["job"] = label.after(10, apply_wrap)

    label.bind("<Configure>", update_wrap, add="+")
    label.after_idle(apply_wrap)
    return label


class EntryGridTable(tk.Frame):
    def __init__(self, parent, columns: list[tuple[str, str]] | list[str], rows: int = 4):
        super().__init__(parent, bg=theme.CARD)
        self.columns = _normalize_columns(columns)
        self.rows: list[dict[str, tk.StringVar]] = []
        self._entry_width = 12
        for _ in range(rows):
            self.add_row()

    def set_columns(self, columns: list[tuple[str, str]] | list[str]) -> None:
        previous = self.get_rows()
        self.columns = _normalize_columns(columns)
        self.rows = []
        row_count = max(len(previous), 3)
        for _ in range(row_count):
            self.add_row(rebuild=False)
        self._rebuild()
        self.set_rows(previous)

    def add_row(self, rebuild: bool = True) -> None:
        self.rows.append({key: tk.StringVar() for key, _label in self.columns})
        if rebuild:
            self._rebuild()

    def remove_row(self) -> None:
        if len(self.rows) > 1:
            self.rows.pop()
            self._rebuild()

    def clear(self) -> None:
        for row in self.rows:
            for variable in row.values():
                variable.set("")

    def set_rows(self, rows: list[dict[str, object]]) -> None:
        while len(self.rows) < len(rows):
            self.add_row(rebuild=False)
        self._rebuild()
        self.clear()
        for row_index, row in enumerate(rows):
            for key, _label in self.columns:
                if key in row and row[key] is not None:
                    self.rows[row_index][key].set(str(row[key]))

    def get_rows(self) -> list[dict[str, str]]:
        items: list[dict[str, str]] = []
        for row in self.rows:
            cleaned = {key: variable.get().strip() for key, variable in row.items()}
            if any(cleaned.values()):
                items.append(cleaned)
        return items

    def _rebuild(self) -> None:
        for child in self.winfo_children():
            child.destroy()

        tk.Label(
            self,
            text="#",
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 10, "bold"),
        ).grid(row=0, column=0, padx=(0, 8), pady=(0, 8), sticky="w")

        for column_index, (_key, label) in enumerate(self.columns, start=1):
            tk.Label(
                self,
                text=label,
                bg=theme.CARD,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 10, "bold"),
            ).grid(row=0, column=column_index, padx=(0, 8), pady=(0, 8), sticky="w")
            self.grid_columnconfigure(column_index, weight=1)

        for row_index, row in enumerate(self.rows, start=1):
            tk.Label(
                self,
                text=str(row_index),
                bg=theme.CARD,
                fg=theme.TEXT,
                font=(theme.BODY_FONT, 10),
            ).grid(row=row_index, column=0, padx=(0, 8), pady=4, sticky="w")
            for column_index, (key, _label) in enumerate(self.columns, start=1):
                entry = theme.make_entry(self, textvariable=row[key])
                entry.configure(width=self._entry_width)
                entry.grid(row=row_index, column=column_index, padx=(0, 8), pady=4, sticky="ew")


class CanvasLineChart(tk.Frame):
    def __init__(self, parent, title: str, height: int = 220):
        super().__init__(parent, bg=theme.CARD)
        self.title_label = tk.Label(
            self,
            text=title,
            bg=theme.CARD,
            fg=theme.TEXT,
            font=(theme.BODY_FONT, 11, "bold"),
        )
        self.title_label.pack(anchor="w", pady=(0, 8))
        self.canvas = tk.Canvas(
            self,
            bg=theme.CANVAS_BG,
            height=height,
            highlightthickness=1,
            highlightbackground=theme.EDGE,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True)
        self.caption_var = tk.StringVar(value="Awaiting data.")
        self.caption_label = tk.Label(
            self,
            textvariable=self.caption_var,
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            justify="left",
            anchor="w",
        )
        self.caption_label.pack(fill="x", anchor="w", pady=(8, 0))
        _configure_auto_wrap(self.caption_label, padding=12, minimum=140)
        self._points: list[tuple[float, float]] = []
        self._x_label = "t"
        self._y_label = "[A]"
        self._line_color = theme.ACCENT
        self._marker: tuple[float, float] | None = None
        self.canvas.bind("<Configure>", lambda _event: self._redraw())

    def set_plot(
        self,
        points: list[tuple[float, float]],
        x_label: str,
        y_label: str,
        line_color: str | None = None,
        marker: tuple[float, float] | None = None,
        caption: str = "",
    ) -> None:
        self._points = [(x_value, y_value) for x_value, y_value in points if math.isfinite(x_value) and math.isfinite(y_value)]
        self._x_label = x_label
        self._y_label = y_label
        self._marker = marker
        if line_color:
            self._line_color = line_color
        self.caption_var.set(caption or ("Ready to plot." if self._points else "Awaiting data."))
        self._redraw()

    def _redraw(self) -> None:
        self.canvas.delete("all")
        width = max(self.canvas.winfo_width(), 200)
        height = max(self.canvas.winfo_height(), 180)
        pad_left = 58 if width >= 420 else 48 if width >= 300 else 40
        pad_right = 18
        pad_top = 18
        pad_bottom = 38
        plot_left = pad_left
        plot_right = width - pad_right
        plot_top = pad_top
        plot_bottom = height - pad_bottom

        if plot_right - plot_left < 90 or plot_bottom - plot_top < 80:
            self.canvas.create_text(
                width / 2,
                height / 2,
                text="Expand the chart area to render the plot",
                fill=theme.CANVAS_LINE,
                font=(theme.BODY_FONT, 9),
            )
            return

        self.canvas.create_rectangle(plot_left, plot_top, plot_right, plot_bottom, outline=theme.EDGE, width=1)
        self.canvas.create_text(
            (plot_left + plot_right) / 2,
            height - 12,
            text=self._x_label,
            fill=theme.CANVAS_LINE,
            font=(theme.BODY_FONT, 9, "bold"),
        )
        self.canvas.create_text(
            18,
            (plot_top + plot_bottom) / 2,
            text=self._y_label,
            fill=theme.CANVAS_LINE,
            font=(theme.BODY_FONT, 9, "bold"),
            angle=90,
        )

        if len(self._points) < 2:
            self.canvas.create_text(
                (plot_left + plot_right) / 2,
                (plot_top + plot_bottom) / 2,
                text="Need at least two valid points",
                fill=theme.CANVAS_LINE,
                font=(theme.BODY_FONT, 10),
            )
            return

        xs = [point[0] for point in self._points]
        ys = [point[1] for point in self._points]
        min_x = min(xs)
        max_x = max(xs)
        min_y = min(ys)
        max_y = max(ys)
        if abs(max_x - min_x) < 1e-12:
            max_x = min_x + 1.0
        if abs(max_y - min_y) < 1e-12:
            max_y = min_y + 1.0
        y_padding = 0.08 * (max_y - min_y)
        min_y -= y_padding
        max_y += y_padding

        tick_count = 5 if width >= 420 else 4 if width >= 300 else 3
        for tick_index in range(tick_count):
            fraction = tick_index / float(tick_count - 1)
            x_value = min_x + (max_x - min_x) * fraction
            y_value = min_y + (max_y - min_y) * fraction
            canvas_x = plot_left + (plot_right - plot_left) * fraction
            canvas_y = plot_bottom - (plot_bottom - plot_top) * fraction
            self.canvas.create_line(plot_left, canvas_y, plot_right, canvas_y, fill="#d6deec", dash=(2, 4))
            self.canvas.create_line(canvas_x, plot_top, canvas_x, plot_bottom, fill="#e6edf7", dash=(2, 4))
            self.canvas.create_text(
                plot_left - 8,
                canvas_y,
                text=format_number(y_value, digits=3),
                fill=theme.CANVAS_LINE,
                font=(theme.BODY_FONT, 8),
                anchor="e",
            )
            self.canvas.create_text(
                canvas_x,
                plot_bottom + 12,
                text=format_number(x_value, digits=3),
                fill=theme.CANVAS_LINE,
                font=(theme.BODY_FONT, 8),
            )

        def project(point: tuple[float, float]) -> tuple[float, float]:
            x_value, y_value = point
            x_pos = plot_left + ((x_value - min_x) / (max_x - min_x)) * (plot_right - plot_left)
            y_pos = plot_bottom - ((y_value - min_y) / (max_y - min_y)) * (plot_bottom - plot_top)
            return x_pos, y_pos

        projected: list[float] = []
        for point in self._points:
            x_pos, y_pos = project(point)
            projected.extend((x_pos, y_pos))
            self.canvas.create_oval(x_pos - 3, y_pos - 3, x_pos + 3, y_pos + 3, fill=self._line_color, outline="")
        self.canvas.create_line(*projected, fill=self._line_color, width=2, smooth=False)

        if self._marker is not None:
            marker_x, marker_y = project(self._marker)
            self.canvas.create_oval(marker_x - 5, marker_y - 5, marker_x + 5, marker_y + 5, fill=theme.WARN, outline=theme.CANVAS_LINE)


class KineticsWorkspace(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG)
        self.app = app
        self.status_var = tk.StringVar(value="Ready for kinetics analysis.")
        self.best_order_var = tk.StringVar(value="Awaiting order fit")
        self.rate_law_var = tk.StringVar(value="Awaiting rate law")
        self.half_life_var = tk.StringVar(value="Awaiting half-life")
        self.chart_summary_var = tk.StringVar(
            value="Run Analyze Order or Simulate to populate organized kinetics charts."
        )

        self.rate_k_var = tk.StringVar(value="0.5000")
        self.rate_name_vars = [tk.StringVar(value="A"), tk.StringVar(value="B"), tk.StringVar(value="C")]
        self.rate_conc_vars = [tk.StringVar(value="0.2000"), tk.StringVar(value="0.1000"), tk.StringVar(value="")]
        self.rate_order_vars = [tk.StringVar(value="2"), tk.StringVar(value="1"), tk.StringVar(value="")]

        self.half_order_var = tk.StringVar(value="1")
        self.half_k_var = tk.StringVar(value="0.0200")
        self.half_a0_var = tk.StringVar(value="0.8000")

        self.sim_order_var = tk.StringVar(value="1")
        self.sim_k_var = tk.StringVar(value="0.0200")
        self.sim_a0_var = tk.StringVar(value="0.8000")
        self.sim_time_end_var = tk.StringVar(value="60")
        self.sim_points_var = tk.StringVar(value="13")
        self.sim_probe_time_var = tk.StringVar(value="20")

        self.rate_law_table: EntryGridTable | None = None
        self.order_table: EntryGridTable | None = None
        self.sim_table: ScrolledText | None = None
        self.chart_concentration: CanvasLineChart | None = None
        self.chart_log: CanvasLineChart | None = None
        self.chart_inverse: CanvasLineChart | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        self._build_header_card()
        self._build_stat_cards()
        self._build_overview_card()
        self._build_rate_law_card()
        self._build_order_detector_card()
        self._build_half_life_card()
        self._build_simulator_card()
        self._build_chart_card()
        self._build_study_card()

    def _style_section_header(self, header: tk.Frame) -> tk.Frame:
        labels = [child for child in header.winfo_children() if isinstance(child, tk.Label)]
        if len(labels) >= 2:
            labels[1].configure(justify="left", anchor="w")
            _configure_auto_wrap(labels[1], padding=18, minimum=160)
        return header

    def _make_body_label(
        self,
        parent,
        text: str | None = None,
        *,
        textvariable: tk.StringVar | None = None,
        bg: str = theme.CARD,
        fg: str = theme.TEXT,
        font: tuple | None = None,
        pady: tuple[int, int] | int = 0,
        minimum_wrap: int = 160,
    ) -> tk.Label:
        label = tk.Label(
            parent,
            text=text,
            textvariable=textvariable,
            bg=bg,
            fg=fg,
            font=font or (theme.BODY_FONT, 10),
            justify="left",
            anchor="w",
        )
        label.pack(fill="x", anchor="w", pady=pady)
        return _configure_auto_wrap(label, padding=18, minimum=minimum_wrap)

    def _make_bullet_item(self, parent, text: str) -> None:
        row = tk.Frame(parent, bg=theme.CARD)
        row.pack(fill="x", pady=2)
        tk.Label(
            row,
            text="\u2022",
            bg=theme.CARD,
            fg=theme.TITLE,
            font=(theme.BODY_FONT, 11, "bold"),
        ).pack(side="left", anchor="n", padx=(0, 8))
        label = tk.Label(
            row,
            text=text,
            bg=theme.CARD,
            fg=theme.TEXT,
            font=(theme.BODY_FONT, 10),
            justify="left",
            anchor="w",
        )
        label.pack(side="left", fill="x", expand=True)
        _configure_auto_wrap(label, padding=10, minimum=160)

    def _build_header_card(self) -> None:
        card = theme.make_card(self, pady=18)
        card.pack(fill="x", pady=(0, 16))
        header = self._style_section_header(
            theme.section_header(
                card,
                "Kinetics",
                "Analyze reaction rates, determine reaction order, compute half-life, and study concentration-time behavior in a professional kinetics workspace.",
            )
        )
        header.pack(fill="x", pady=(0, 14))

        badge_row = tk.Frame(card, bg=theme.CARD)
        badge_row.pack(fill="x", pady=(0, 12))
        for text, color in (
            ("Rate Law", theme.ACCENT),
            ("Order Fitting", theme.SUCCESS),
            ("Half-Life", theme.WARN),
            ("Charts", theme.TITLE),
        ):
            badge = theme.make_badge(badge_row, text, color=color)
            badge.pack(side="left", padx=(0, 8))

        action_row = tk.Frame(card, bg=theme.CARD)
        action_row.pack(fill="x")
        theme.make_button(action_row, "First-Order Example", self.load_first_order_example, compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Second-Order Example", self.load_second_order_example, compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Rate-Law Example", self.load_rate_law_example, compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Explain", self.show_explanation, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Kinetics Guide", self.show_guide, variant="ghost", compact=True).pack(side="left")

        self._make_body_label(
            card,
            textvariable=self.status_var,
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 10, "italic"),
            pady=(12, 0),
        )

    def _build_stat_cards(self) -> None:
        row = tk.Frame(self, bg=theme.BG)
        row.pack(fill="x", pady=(0, 16))
        row.grid_columnconfigure(0, weight=1)
        row.grid_columnconfigure(1, weight=1)
        best_card = StatCard(row, "Best Order", self.best_order_var, accent=theme.SUCCESS, value_wraplength=220)
        best_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=(0, 10))
        rate_card = StatCard(row, "Rate Law", self.rate_law_var, accent=theme.ACCENT, value_wraplength=260)
        rate_card.grid(row=0, column=1, sticky="nsew", pady=(0, 10))
        half_card = StatCard(row, "Half-Life", self.half_life_var, accent=theme.WARN, value_wraplength=420)
        half_card.grid(row=1, column=0, columnspan=2, sticky="nsew")

    def _build_overview_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="x", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Topic Overview",
                "Kinetics focuses on how fast reactions proceed and what controls their speed under real conditions.",
            )
        ).pack(fill="x", pady=(0, 10))

        overview_lines = [
            "Chemical kinetics studies the speed of chemical change and the pathway by which reactants become products.",
            "Thermodynamics tells us whether a process is energetically favorable, while kinetics tells us how quickly it actually happens.",
            "Reaction rate tracks the concentration change per unit time and depends strongly on concentration, temperature, catalysts, surface area, and gas pressure.",
            "Higher temperature increases collision energy, catalysts lower activation energy, and greater surface area or pressure can increase effective collision frequency.",
        ]
        for line in overview_lines:
            self._make_bullet_item(card, line)

    def _build_rate_law_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="x", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Rate Law Solver",
                "Evaluate the rate when the orders are known, or infer the rate law from multiple experimental trials.",
            )
        ).pack(fill="x", pady=(0, 10))

        names_frame = tk.Frame(card, bg=theme.CARD)
        names_frame.pack(fill="x", pady=(0, 12))
        tk.Label(names_frame, text="Rate constant k", bg=theme.CARD, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 10, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        theme.make_entry(names_frame, textvariable=self.rate_k_var).grid(row=1, column=0, sticky="ew", padx=(0, 16))
        for index, name_var in enumerate(self.rate_name_vars):
            column = index + 1
            tk.Label(
                names_frame,
                text=f"Reactant {index + 1} name",
                bg=theme.CARD,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 10, "bold"),
            ).grid(row=0, column=column, sticky="w", padx=(0, 8))
            theme.make_entry(names_frame, textvariable=name_var).grid(row=1, column=column, sticky="ew", padx=(0, 12))
            names_frame.grid_columnconfigure(column, weight=1)

        known_frame = tk.Frame(card, bg=theme.CARD)
        known_frame.pack(fill="x", pady=(0, 14))
        for index in range(3):
            group = tk.Frame(known_frame, bg=theme.CARD_ALT, padx=10, pady=10)
            group.pack(side="left", fill="both", expand=True, padx=(0, 10) if index < 2 else 0)
            tk.Label(group, text=f"Known input {index + 1}", bg=theme.CARD_ALT, fg=theme.TEXT, font=(theme.BODY_FONT, 10, "bold")).pack(anchor="w")
            tk.Label(group, text="Concentration", bg=theme.CARD_ALT, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 9)).pack(anchor="w", pady=(8, 4))
            theme.make_entry(group, textvariable=self.rate_conc_vars[index]).pack(fill="x")
            tk.Label(group, text="Reaction order", bg=theme.CARD_ALT, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 9)).pack(anchor="w", pady=(8, 4))
            theme.make_entry(group, textvariable=self.rate_order_vars[index]).pack(fill="x")

        self._make_body_label(
            card,
            text="Experimental trials: enter concentration columns and an observed rate. If three or more full trials are present, the solver will infer the rate law from data.",
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            pady=(0, 8),
        )
        self.rate_law_table = EntryGridTable(
            card,
            columns=[
                ("slot1", "[A]"),
                ("slot2", "[B]"),
                ("slot3", "[C]"),
                ("rate", "Observed rate"),
            ],
            rows=4,
        )
        self.rate_law_table.pack(fill="x", pady=(0, 10))

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Solve Rate Law", self.solve_rate_law).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Load Example", self.load_rate_law_example, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Add Row", self.add_rate_law_row, variant="ghost", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Remove Row", self.remove_rate_law_row, variant="ghost", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear Inputs", self.clear_rate_law_inputs, variant="ghost", compact=True).pack(side="left")

    def _build_order_detector_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="x", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Reaction Order Detector",
                "Compare the linearity of [A] vs t, ln[A] vs t, and 1/[A] vs t using regression and R².",
            )
        ).pack(fill="x", pady=(0, 10))
        self.order_table = EntryGridTable(
            card,
            columns=[("time", "Time"), ("concentration", "[A]")],
            rows=7,
        )
        self.order_table.pack(fill="x", pady=(0, 10))

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Analyze Order", self.analyze_order).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Load Example", self.load_first_order_example, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Second-Order Example", self.load_second_order_example, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Add Row", self.add_order_row, variant="ghost", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Remove Row", self.remove_order_row, variant="ghost", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear Inputs", self.clear_order_inputs, variant="ghost", compact=True).pack(side="left")

    def _build_half_life_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="x", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Half-Life Calculator",
                "Compute t1/2 for zero-, first-, and second-order kinetics with the correct dependence on the initial concentration.",
            )
        ).pack(fill="x", pady=(0, 10))

        grid = tk.Frame(card, bg=theme.CARD)
        grid.pack(fill="x", pady=(0, 10))
        labels = (
            ("Reaction order", self.half_order_var, "spin"),
            ("Rate constant k", self.half_k_var, "entry"),
            ("Initial concentration [A]0", self.half_a0_var, "entry"),
        )
        for index, (label, variable, kind) in enumerate(labels):
            tk.Label(grid, text=label, bg=theme.CARD, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 10, "bold")).grid(row=0, column=index, sticky="w", padx=(0, 12))
            if kind == "spin":
                widget = theme.make_spinbox(grid, 0, 2, textvariable=variable, width=8)
            else:
                widget = theme.make_entry(grid, textvariable=variable)
            widget.grid(row=1, column=index, sticky="ew", padx=(0, 12))
            grid.grid_columnconfigure(index, weight=1)

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Calculate Half-Life", self.calculate_half_life_action).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Load Example", self.load_first_order_example, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear Inputs", self.clear_half_life_inputs, variant="ghost", compact=True).pack(side="left")

    def _build_simulator_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="both", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Concentration-Time Simulator",
                "Generate concentration tables, study transformed plots, and estimate instantaneous rate from the tangent slope.",
            )
        ).pack(fill="x", pady=(0, 10))

        controls = tk.Frame(card, bg=theme.CARD)
        controls.pack(fill="x", pady=(0, 10))
        fields = (
            ("Reaction order", self.sim_order_var, "spin"),
            ("Initial concentration [A]0", self.sim_a0_var, "entry"),
            ("Rate constant k", self.sim_k_var, "entry"),
            ("Time range", self.sim_time_end_var, "entry"),
            ("Points", self.sim_points_var, "entry"),
            ("Instantaneous-rate time", self.sim_probe_time_var, "entry"),
        )
        for index, (label, variable, kind) in enumerate(fields):
            row_index = (index // 3) * 2
            column_index = index % 3
            tk.Label(
                controls,
                text=label,
                bg=theme.CARD,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 10, "bold"),
            ).grid(row=row_index, column=column_index, sticky="w", padx=(0, 10))
            if kind == "spin":
                widget = theme.make_spinbox(controls, 0, 2, textvariable=variable, width=8)
            else:
                widget = theme.make_entry(controls, textvariable=variable)
            widget.grid(row=row_index + 1, column=column_index, sticky="ew", padx=(0, 10), pady=(0, 10))
            controls.grid_columnconfigure(column_index, weight=1)

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x", pady=(0, 10))
        theme.make_button(actions, "Simulate", self.simulate).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Load Example", self.load_first_order_example, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear Inputs", self.clear_sim_inputs, variant="ghost", compact=True).pack(side="left")

        self.sim_table = ScrolledText(card, height=12, wrap="none", font=("Consolas", 10))
        theme.style_scrolled_text(self.sim_table)
        self.sim_table.pack(fill="both", expand=True)
        self.sim_table.insert("1.0", "Simulation table will appear here after running the model.")
        self.sim_table.configure(state="disabled")

    def _build_chart_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="both", pady=(0, 16))
        self._style_section_header(
            theme.section_header(
                card,
                "Kinetics Charts",
                "Professional plots for concentration and the integrated-rate-law transforms used to identify reaction order.",
            )
        ).pack(fill="x", pady=(0, 10))
        self._make_body_label(
            card,
            textvariable=self.chart_summary_var,
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            pady=(0, 10),
        )

        self.chart_concentration = CanvasLineChart(card, "[A] vs t", height=230)
        self.chart_concentration.pack(fill="x", pady=(0, 12))
        self.chart_log = CanvasLineChart(card, "ln[A] vs t", height=215)
        self.chart_log.pack(fill="x", pady=(0, 12))
        self.chart_inverse = CanvasLineChart(card, "1/[A] vs t", height=215)
        self.chart_inverse.pack(fill="x")

    def _build_study_card(self) -> None:
        card = theme.make_card(self, pady=16)
        card.pack(fill="x")
        self._style_section_header(
            theme.section_header(
                card,
                "Study Explanation Mode",
                "Student-friendly explanations for why rates change, how graph linearization works, and why rate law order is experimentally determined.",
            )
        ).pack(fill="x", pady=(0, 10))
        self._make_body_label(
            card,
            text="Use Explain for a readable kinetics narrative, or Kinetics Guide for a concise revision sheet that prints directly into the Professional Output Panel.",
            bg=theme.CARD,
            fg=theme.TEXT,
            pady=(0, 10),
        )
        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Explain", self.show_explanation).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Kinetics Guide", self.show_guide, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear Inputs", self.clear_all_inputs, variant="ghost", compact=True).pack(side="left")

    def add_rate_law_row(self) -> None:
        if self.rate_law_table is not None:
            self.rate_law_table.add_row()

    def remove_rate_law_row(self) -> None:
        if self.rate_law_table is not None:
            self.rate_law_table.remove_row()

    def add_order_row(self) -> None:
        if self.order_table is not None:
            self.order_table.add_row()

    def remove_order_row(self) -> None:
        if self.order_table is not None:
            self.order_table.remove_row()

    def clear_rate_law_inputs(self) -> None:
        self.rate_k_var.set("")
        for default_name, name_var in zip(("A", "B", "C"), self.rate_name_vars):
            name_var.set(default_name)
        for variable in self.rate_conc_vars + self.rate_order_vars:
            variable.set("")
        if self.rate_law_table is not None:
            self.rate_law_table.clear()
        self.rate_law_var.set("Awaiting rate law")
        self.status_var.set("Rate-law inputs cleared.")

    def clear_order_inputs(self) -> None:
        if self.order_table is not None:
            self.order_table.clear()
        self.best_order_var.set("Awaiting order fit")
        self.status_var.set("Order-detection inputs cleared.")

    def clear_half_life_inputs(self) -> None:
        self.half_order_var.set("1")
        self.half_k_var.set("")
        self.half_a0_var.set("")
        self.half_life_var.set("Awaiting half-life")
        self.status_var.set("Half-life inputs cleared.")

    def clear_sim_inputs(self) -> None:
        self.sim_order_var.set("1")
        self.sim_a0_var.set("")
        self.sim_k_var.set("")
        self.sim_time_end_var.set("")
        self.sim_points_var.set("13")
        self.sim_probe_time_var.set("")
        self._set_simulation_table("Simulation table will appear here after running the model.")
        self._clear_charts()
        self.status_var.set("Simulation inputs cleared.")

    def clear_all_inputs(self) -> None:
        self.clear_rate_law_inputs()
        self.clear_order_inputs()
        self.clear_half_life_inputs()
        self.clear_sim_inputs()
        self.status_var.set("Kinetics inputs cleared across all sections.")

    def load_first_order_example(self) -> None:
        example = KINETICS_EXAMPLES["first_order"]
        self._load_time_dataset(example)
        self.status_var.set("First-order kinetics example loaded into the detector, half-life, and simulator sections.")

    def load_second_order_example(self) -> None:
        example = KINETICS_EXAMPLES["second_order"]
        self._load_time_dataset(example)
        self.status_var.set("Second-order kinetics example loaded into the detector, half-life, and simulator sections.")

    def load_rate_law_example(self) -> None:
        example = KINETICS_EXAMPLES["rate_law"]
        known_mode = example["known_mode"]
        self.rate_k_var.set(format_number(known_mode["k"], digits=4))
        self.rate_name_vars[0].set("A")
        self.rate_name_vars[1].set("B")
        self.rate_name_vars[2].set("C")
        self.rate_conc_vars[0].set(format_number(known_mode["A"], digits=4))
        self.rate_conc_vars[1].set(format_number(known_mode["B"], digits=4))
        self.rate_conc_vars[2].set("")
        self.rate_order_vars[0].set(format_order(known_mode["order_A"]))
        self.rate_order_vars[1].set(format_order(known_mode["order_B"]))
        self.rate_order_vars[2].set("")
        if self.rate_law_table is not None:
            trial_rows = [
                {
                    "slot1": row.get("A", ""),
                    "slot2": row.get("B", ""),
                    "slot3": row.get("C", ""),
                    "rate": row.get("rate", ""),
                }
                for row in example["trials"]
            ]
            self.rate_law_table.set_rows(trial_rows)
        self.status_var.set("Rate-law example loaded into the solver.")

    def _load_time_dataset(self, example: dict[str, object]) -> None:
        rows = [{"time": time_value, "concentration": concentration} for time_value, concentration in example["time_data"]]
        if self.order_table is not None:
            self.order_table.set_rows(rows)
        self.half_order_var.set(str(example["order"]))
        self.half_k_var.set(format_number(example["k"], digits=4))
        self.half_a0_var.set(format_number(example["initial_concentration"], digits=4))
        self.sim_order_var.set(str(example["order"]))
        self.sim_k_var.set(format_number(example["k"], digits=4))
        self.sim_a0_var.set(format_number(example["initial_concentration"], digits=4))
        self.sim_time_end_var.set(format_number(example["time_end"], digits=3))
        self.sim_points_var.set(str(len(example["time_data"])))
        midpoint = example["time_data"][min(2, len(example["time_data"]) - 1)][0]
        self.sim_probe_time_var.set(format_number(midpoint, digits=3))

    def _parse_float(
        self,
        raw_value: str,
        label: str,
        *,
        positive: bool = False,
        allow_zero: bool = True,
        non_negative: bool = False,
    ) -> float:
        value_text = raw_value.strip()
        if not value_text:
            raise KineticsInputError(f"Enter {label}.")
        try:
            value = float(value_text)
        except ValueError as exc:
            raise KineticsInputError(f"{label} must be numeric.") from exc
        if not math.isfinite(value):
            raise KineticsInputError(f"{label} must be a finite number.")
        if positive and value <= 0:
            raise KineticsInputError(f"{label} must be positive.")
        if non_negative and value < 0:
            raise KineticsInputError(f"{label} cannot be negative.")
        if not allow_zero and abs(value) < 1e-12:
            raise KineticsInputError(f"{label} cannot be zero.")
        return value

    def _parse_order(self, raw_value: str, label: str = "reaction order") -> int:
        value = self._parse_float(raw_value, label)
        if not value.is_integer():
            raise KineticsInputError(f"{label.capitalize()} must be a whole number.")
        order = int(value)
        if order not in (0, 1, 2):
            raise KineticsInputError("Only zero-, first-, and second-order options are supported in this section.")
        return order

    def _slot_name(self, index: int) -> str:
        fallback = chr(ord("A") + index)
        name = self.rate_name_vars[index].get().strip()
        return name or fallback

    def _set_simulation_table(self, text: str) -> None:
        if self.sim_table is None:
            return
        self.sim_table.configure(state="normal")
        self.sim_table.delete("1.0", "end")
        self.sim_table.insert("1.0", text)
        self.sim_table.configure(state="disabled")

    def _render_text_table(self, headers: list[str], rows: list[list[str]]) -> str:
        widths = [len(header) for header in headers]
        for row in rows:
            for index, value in enumerate(row):
                widths[index] = max(widths[index], len(value))
        header_line = " | ".join(header.ljust(widths[index]) for index, header in enumerate(headers))
        divider_line = "-+-".join("-" * width for width in widths)
        body_lines = [" | ".join(value.ljust(widths[index]) for index, value in enumerate(row)) for row in rows]
        return "\n".join([header_line, divider_line] + body_lines)

    def _clear_charts(self) -> None:
        self.chart_summary_var.set("Run Analyze Order or Simulate to populate organized kinetics charts.")
        if self.chart_concentration is not None:
            self.chart_concentration.set_plot([], "t", "[A]", caption="Awaiting data.")
        if self.chart_log is not None:
            self.chart_log.set_plot([], "t", "ln[A]", caption="Awaiting data.")
        if self.chart_inverse is not None:
            self.chart_inverse.set_plot([], "t", "1/[A]", caption="Awaiting data.")

    def _plot_time_series(
        self,
        points: list[tuple[float, float]],
        *,
        marker_time: float | None = None,
        marker_concentration: float | None = None,
    ) -> None:
        concentration_points = [(time_value, concentration) for time_value, concentration in points]
        log_points = [(time_value, math.log(concentration)) for time_value, concentration in points if concentration > 0]
        inverse_points = [(time_value, 1.0 / concentration) for time_value, concentration in points if concentration > 0]

        concentration_marker = None
        log_marker = None
        inverse_marker = None
        if marker_time is not None and marker_concentration is not None and marker_concentration > 0:
            concentration_marker = (marker_time, marker_concentration)
            log_marker = (marker_time, math.log(marker_concentration))
            inverse_marker = (marker_time, 1.0 / marker_concentration)

        chart_message = "Concentration and transformed plots are ready for inspection."
        if log_points and inverse_points:
            chart_message += " Compare which transformed plot looks most linear to support the reaction-order decision."
        self.chart_summary_var.set(chart_message)

        if self.chart_concentration is not None:
            self.chart_concentration.set_plot(
                concentration_points,
                "t",
                "[A]",
                line_color=theme.ACCENT,
                marker=concentration_marker,
                caption="Use the slope to visualize how concentration changes with time.",
            )
        if self.chart_log is not None:
            self.chart_log.set_plot(
                log_points,
                "t",
                "ln[A]",
                line_color=theme.SUCCESS,
                marker=log_marker,
                caption="A straight line here suggests first-order behavior.",
            )
        if self.chart_inverse is not None:
            self.chart_inverse.set_plot(
                inverse_points,
                "t",
                "1/[A]",
                line_color=theme.WARN,
                marker=inverse_marker,
                caption="A straight line here suggests second-order behavior.",
            )

    def _emit_output(self, title: str, body_lines: list[str], *, sign: bool = True) -> None:
        flattened: list[str] = []

        def append_part(part) -> None:
            if part is None:
                return
            if isinstance(part, (list, tuple)):
                for item in part:
                    append_part(item)
                return
            flattened.append(str(part))

        append_part(self.app._title_block(title))
        for part in body_lines:
            append_part(part)
        text = "\n".join(flattened)
        if sign:
            text = self.app._with_export_signature(text)
        self.app.set_output(text)

    def _emit_error(self, title: str, message: str) -> None:
        self.status_var.set(message)
        self._emit_output(
            title,
            [
                self.app._section_block("Validation message"),
                message,
                "",
                "Please review the kinetics inputs and try again.",
            ],
            sign=False,
        )

    def solve_rate_law(self) -> None:
        try:
            slot_keys = ("slot1", "slot2", "slot3")
            trial_rows = self.rate_law_table.get_rows() if self.rate_law_table is not None else []
            active_trial_slots = [slot for slot in slot_keys if any(row.get(slot, "") for row in trial_rows)]

            if len(trial_rows) >= 3 and active_trial_slots:
                slot_name_map = {slot: self._slot_name(index) for index, slot in enumerate(slot_keys)}
                trials: list[dict[str, float]] = []
                for row_index, row in enumerate(trial_rows, start=1):
                    trial: dict[str, float] = {}
                    for slot in active_trial_slots:
                        reactant = slot_name_map[slot]
                        trial[reactant] = self._parse_float(
                            row.get(slot, ""),
                            f"trial {row_index} concentration for {reactant}",
                            positive=True,
                        )
                    trial["rate"] = self._parse_float(row.get("rate", ""), f"trial {row_index} observed rate", positive=True)
                    trials.append(trial)

                result = infer_rate_law_from_trials(trials, [slot_name_map[slot] for slot in active_trial_slots])
                predicted_rates: list[float] = []
                for trial in trials:
                    fitted_rate = result.rate_constant
                    for reactant in result.reactants:
                        fitted_rate *= trial[reactant] ** result.display_orders[reactant]
                    predicted_rates.append(fitted_rate)

                self.rate_law_var.set(result.expression)
                body_lines = [
                    self.app._section_block("Determined rate law"),
                    self.app._kv("Rate law expression", result.expression),
                    self.app._kv("Overall order", format_order(result.overall_order)),
                    self.app._kv("Rate constant k", format_number(result.rate_constant)),
                    self.app._kv("Regression quality (R^2)", f"{result.log_r_squared:.5f}"),
                    "",
                    self.app._section_block("Orders by reactant"),
                ]
                for reactant in result.reactants:
                    body_lines.append(
                        self.app._kv(
                            f"Order in {reactant}",
                            f"{format_order(result.display_orders[reactant])} (raw fit {format_order(result.raw_orders[reactant])})",
                        )
                    )
                body_lines.extend(["", self.app._section_block("Observed vs fitted rates")])
                for row_index, (trial, fitted_rate) in enumerate(zip(trials, predicted_rates), start=1):
                    trial_bits = ", ".join(f"[{reactant}] = {format_number(trial[reactant])}" for reactant in result.reactants)
                    body_lines.append(
                        f"Trial {row_index}: {trial_bits} | observed rate = {format_number(trial['rate'])} | model rate = {format_number(fitted_rate)}"
                    )
                body_lines.extend(
                    [
                        "",
                        self.app._section_block("Interpretation"),
                        "The most consistent log-linear fit identifies the experimental orders, and the fitted k summarizes the reaction rate scale for the observed data.",
                    ]
                )
                self._emit_output("Kinetics | Rate Law Solver", body_lines)
                self.status_var.set("Rate law inferred successfully from experimental trials.")
                return

            k_value = self._parse_float(self.rate_k_var.get(), "the rate constant k", positive=True)
            concentrations: dict[str, float] = {}
            orders: dict[str, float] = {}
            for index in range(3):
                concentration_text = self.rate_conc_vars[index].get().strip()
                order_text = self.rate_order_vars[index].get().strip()
                if not concentration_text and not order_text:
                    continue
                reactant = self._slot_name(index)
                concentrations[reactant] = self._parse_float(concentration_text, f"the concentration for {reactant}", positive=True)
                orders[reactant] = self._parse_float(order_text, f"the order for {reactant}")
            result = evaluate_rate_law(k_value, concentrations, orders)
            self.rate_law_var.set(result.expression)
            body_lines = [
                self.app._section_block("Known-order evaluation"),
                self.app._kv("Rate law expression", result.expression),
                self.app._kv("Overall order", format_order(result.overall_order)),
                self.app._kv("Substitution", result.substituted_expression),
                self.app._kv("Calculated rate", format_number(result.rate_value)),
                "",
                self.app._section_block("Input summary"),
            ]
            for reactant in result.active_reactants:
                body_lines.append(
                    f"{reactant}: concentration = {format_number(concentrations[reactant])}, order = {format_order(orders[reactant])}"
                )
            body_lines.extend(
                [
                    "",
                    self.app._section_block("Interpretation"),
                    "With known orders, the rate law directly predicts how strongly each reactant concentration contributes to the observed rate.",
                ]
            )
            self._emit_output("Kinetics | Rate Law Solver", body_lines)
            self.status_var.set("Rate law evaluated successfully from known orders.")
        except KineticsInputError as exc:
            self._emit_error("Kinetics | Rate Law Solver", str(exc))

    def analyze_order(self) -> None:
        try:
            if self.order_table is None:
                raise KineticsInputError("The concentration-time table is not available.")
            rows = self.order_table.get_rows()
            time_data: list[tuple[float, float]] = []
            for row_index, row in enumerate(rows, start=1):
                time_value = self._parse_float(row.get("time", ""), f"time value in row {row_index}", non_negative=True)
                concentration = self._parse_float(
                    row.get("concentration", ""),
                    f"concentration value in row {row_index}",
                    non_negative=True,
                )
                time_data.append((time_value, concentration))
            time_data.sort(key=lambda item: item[0])

            result = detect_reaction_order(time_data)
            best_fit = result.best_fit
            self.best_order_var.set(f"{best_fit.name} | R^2 = {best_fit.regression.r_squared:.4f}")
            if best_fit.physically_reasonable:
                inferred_k = abs(best_fit.inferred_k)
                self.sim_order_var.set(str(best_fit.order))
                self.sim_k_var.set(format_number(inferred_k, digits=4))
                self.half_order_var.set(str(best_fit.order))
                self.half_k_var.set(format_number(inferred_k, digits=4))
                if math.isfinite(best_fit.inferred_initial_value) and best_fit.inferred_initial_value > 0:
                    self.sim_a0_var.set(format_number(best_fit.inferred_initial_value, digits=4))
                    self.half_a0_var.set(format_number(best_fit.inferred_initial_value, digits=4))

            transformed_rows: list[list[str]] = []
            for time_value, concentration in time_data:
                ln_value = "" if concentration <= 0 else format_number(math.log(concentration), digits=5)
                inverse_value = "" if concentration <= 0 else format_number(1.0 / concentration, digits=5)
                transformed_rows.append(
                    [
                        format_number(time_value, digits=3),
                        format_number(concentration, digits=5),
                        ln_value,
                        inverse_value,
                    ]
                )
            self._plot_time_series(time_data)
            self.chart_summary_var.set(
                f"Best-fit order: {best_fit.name}. The most linear transformed plot is {best_fit.transform_label} with R^2 = {best_fit.regression.r_squared:.4f}."
            )

            body_lines = [
                self.app._section_block("Best-fit order"),
                self.app._kv("Most linear plot", best_fit.transform_label),
                self.app._kv("Selected model", best_fit.name),
                self.app._kv("Integrated law", best_fit.formula),
                self.app._kv("Slope", format_number(best_fit.regression.slope)),
                self.app._kv("Intercept", format_number(best_fit.regression.intercept)),
                self.app._kv("R^2", f"{best_fit.regression.r_squared:.5f}"),
                self.app._kv("Inferred k", format_number(best_fit.inferred_k)),
                "",
                self.app._section_block("Comparison of candidate models"),
            ]
            for order in sorted(result.fits):
                fit = result.fits[order]
                body_lines.append(
                    f"{fit.name}: {fit.transform_label}, slope = {format_number(fit.regression.slope)}, intercept = {format_number(fit.regression.intercept)}, R^2 = {fit.regression.r_squared:.5f}, inferred k = {format_number(fit.inferred_k)}"
                )
            body_lines.extend(
                [
                    "",
                    self.app._section_block("Transformed datasets"),
                    self._render_text_table(["t", "[A]", "ln[A]", "1/[A]"], transformed_rows),
                    "",
                    self.app._section_block("Interpretation"),
                    "The order with the strongest linear fit is the most plausible model. Its slope gives k after applying the correct sign convention for the chosen integrated rate law.",
                ]
            )
            self._emit_output("Kinetics | Reaction Order Detector", body_lines)
            self.status_var.set("Reaction order analyzed successfully.")
        except KineticsInputError as exc:
            self._emit_error("Kinetics | Reaction Order Detector", str(exc))

    def calculate_half_life_action(self) -> None:
        try:
            order = self._parse_order(self.half_order_var.get())
            k_value = self._parse_float(self.half_k_var.get(), "the rate constant k", positive=True)
            initial_concentration = None
            if self.half_a0_var.get().strip():
                initial_concentration = self._parse_float(
                    self.half_a0_var.get(),
                    "the initial concentration [A]0",
                    positive=True,
                )
            result = calculate_half_life(order, k_value, initial_concentration)
            self.half_life_var.set(f"{format_number(result.value)} time units")
            body_lines = [
                self.app._section_block("Half-life calculation"),
                self.app._kv("Reaction order", str(result.order)),
                self.app._kv("Formula used", result.formula),
                self.app._kv("Substitution", result.substitution),
                self.app._kv("Half-life", f"{format_number(result.value)} time units"),
                "",
                self.app._section_block("Interpretation"),
                result.dependency_note,
            ]
            self._emit_output("Kinetics | Half-Life Calculator", body_lines)
            self.status_var.set("Half-life calculated successfully.")
        except KineticsInputError as exc:
            self._emit_error("Kinetics | Half-Life Calculator", str(exc))

    def simulate(self) -> None:
        try:
            order = self._parse_order(self.sim_order_var.get())
            initial_concentration = self._parse_float(
                self.sim_a0_var.get(),
                "the initial concentration [A]0",
                positive=True,
            )
            k_value = self._parse_float(self.sim_k_var.get(), "the rate constant k", positive=True)
            time_end = self._parse_float(self.sim_time_end_var.get(), "the time range", positive=True)
            points_number = self._parse_float(self.sim_points_var.get(), "the number of simulation points", positive=True)
            if not points_number.is_integer():
                raise KineticsInputError("The number of simulation points must be a whole number.")
            points_value = int(points_number)
            if not 2 <= points_value <= MAX_SIMULATION_POINTS:
                raise KineticsInputError(f"Use between 2 and {MAX_SIMULATION_POINTS:,} simulation points.")

            probe_time = None
            if self.sim_probe_time_var.get().strip():
                probe_time = self._parse_float(
                    self.sim_probe_time_var.get(),
                    "the instantaneous-rate time",
                    non_negative=True,
                )
                if probe_time > time_end:
                    raise KineticsInputError("The instantaneous-rate time must stay within the selected simulation range.")

            simulation = simulate_concentration(order, initial_concentration, k_value, time_end, points=points_value)
            transform_label = {0: "[A]", 1: "ln[A]", 2: "1/[A]"}[order]
            table_rows = model_to_rows(simulation)
            table_text = self._render_text_table(["t", "[A]", transform_label], table_rows)
            self._set_simulation_table(table_text)

            marker_concentration = None
            body_lines = [
                self.app._section_block("Simulation model"),
                self.app._kv("Reaction order", str(order)),
                self.app._kv("Initial concentration [A]0", format_number(initial_concentration)),
                self.app._kv("Rate constant k", format_number(k_value)),
                self.app._kv("Time range", format_number(time_end)),
                self.app._kv("Points", str(points_value)),
            ]
            if order == 0:
                body_lines.append(self.app._kv("Integrated law", "[A]t = [A]0 - kt"))
            elif order == 1:
                body_lines.append(self.app._kv("Integrated law", "[A]t = [A]0 e^(-kt)"))
            else:
                body_lines.append(self.app._kv("Integrated law", "1/[A]t = 1/[A]0 + kt"))

            if probe_time is not None:
                marker_concentration = concentration_at_time(order, initial_concentration, k_value, probe_time)
                disappearance_rate, tangent_slope = instantaneous_rate(order, k_value, initial_concentration, probe_time)
                body_lines.extend(
                    [
                        "",
                        self.app._section_block("Instantaneous rate at the selected time"),
                        self.app._kv("Time point", format_number(probe_time)),
                        self.app._kv("Concentration at that time", format_number(marker_concentration)),
                        self.app._kv("Instantaneous rate", format_number(disappearance_rate)),
                        self.app._kv("Tangent slope", format_number(tangent_slope)),
                        "The instantaneous rate is linked to the slope of the tangent line on the concentration-time graph. As the reactant concentration falls, the slope usually becomes less steep and the reaction slows down.",
                    ]
                )

            preview_rows = table_rows[: min(10, len(table_rows))]
            body_lines.extend(
                [
                    "",
                    self.app._section_block("Table preview"),
                    self._render_text_table(["t", "[A]", transform_label], preview_rows),
                ]
            )
            if len(table_rows) > len(preview_rows):
                body_lines.append(f"... {len(table_rows) - len(preview_rows)} additional rows are shown in the workspace simulation table.")
            body_lines.extend(
                [
                    "",
                    self.app._section_block("Interpretation"),
                    "Rate is related to slope. Early in the reaction the concentration is higher, so the slope magnitude is usually larger; later the curve flattens as effective collisions become less frequent.",
                ]
            )
            self._emit_output("Kinetics | Concentration-Time Simulator", body_lines)

            plot_points = [(point.time, point.concentration) for point in simulation]
            self._plot_time_series(plot_points, marker_time=probe_time, marker_concentration=marker_concentration)
            rate_expression = {0: "rate = k", 1: "rate = k[A]", 2: "rate = k[A]^2"}[order]
            self.rate_law_var.set(rate_expression)
            self.status_var.set("Kinetics simulation completed successfully.")
        except KineticsInputError as exc:
            self._emit_error("Kinetics | Concentration-Time Simulator", str(exc))

    def show_explanation(self) -> None:
        self.status_var.set("Study explanation printed to the Professional Output Panel.")
        self._emit_output("Kinetics | Study Explanation", [study_explanation_text()], sign=False)

    def show_guide(self) -> None:
        self.status_var.set("Kinetics guide printed to the Professional Output Panel.")
        self._emit_output("Kinetics | Kinetics Guide", [guide_text()], sign=False)


__all__ = ["KineticsWorkspace"]
