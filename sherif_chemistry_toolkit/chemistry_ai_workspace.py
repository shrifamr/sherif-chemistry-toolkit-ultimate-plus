from __future__ import annotations

import tkinter as tk
from tkinter.scrolledtext import ScrolledText

from . import theme
from .chemistry_router import ChemistryRouter
from .output_formatter import format_route_report, format_solver_output
from .widgets import StatCard


CHEMISTRY_AI_EXAMPLES = [
    ("Balance Fe + O2 -> Fe2O3", "Balance this reaction: Fe + O2 = Fe2O3"),
    ("E cell for Zn/Cu cell", "Calculate E cell for Zn | Zn2+ || Cu2+ | Cu"),
    ("pH of 0.01 M HCl", "Find pH of 0.01 M HCl"),
    ("Convert 5 g H2 to moles", "Convert 5 grams of H2 to moles"),
    ("Limiting reagent H2/O2", "Find limiting reagent between 2 mol H2 and 1 mol O2"),
    ("First-order half-life", "What is half-life for a first-order reaction with k = 5.7e-4 s^-1?"),
    ("Order from [A]-time data", "Time: 0, 10, 20, 30 ; [A]: 1.0, 0.8, 0.64, 0.51"),
    ("Rate law from trial table", "A: 0.10, 0.20, 0.10 ; B: 0.10, 0.10, 0.20 ; rate: 0.00050, 0.00200, 0.00100"),
    ("AgCl precipitation test", "Will AgCl precipitate if Ag+ = 1e-3 M and Cl- = 1e-3 M?"),
    ("Kinetics vs thermodynamics", "Explain the difference between kinetics and thermodynamics"),
]


def _configure_auto_wrap(label: tk.Label, padding: int = 18, minimum: int = 160) -> tk.Label:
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


def _shorten_prompt(text: str, limit: int = 42) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."


class ChemistryAIWorkspace(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=theme.BG)
        self.app = app
        self.router = ChemistryRouter()
        self.status_var = tk.StringVar(value="Ready to analyze natural-language chemistry questions.")
        self.domain_var = tk.StringVar(value="Awaiting analysis")
        self.intent_var = tk.StringVar(value="Awaiting intent")
        self.confidence_var = tk.StringVar(value="Awaiting confidence")
        self.reason_var = tk.StringVar(value="No routing reason yet.")
        self.history_count_var = tk.StringVar(value="0 recent queries")
        self.example_index = 0
        self.recent_queries: list[str] = []
        self.question_text: ScrolledText | None = None
        self.examples_list: tk.Listbox | None = None
        self.history_list: tk.Listbox | None = None
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        header = self._build_header_card(self)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        stats = self._build_summary_cards(self)
        stats.grid(row=1, column=0, sticky="ew", pady=(0, 10))

        work_row = tk.Frame(self, bg=theme.BG)
        work_row.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        work_row.grid_columnconfigure(0, weight=3)
        work_row.grid_columnconfigure(1, weight=2)

        question_slot = tk.Frame(work_row, bg=theme.BG)
        question_slot.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        route_slot = tk.Frame(work_row, bg=theme.BG)
        route_slot.grid(row=0, column=1, sticky="nsew")
        question_slot.grid_columnconfigure(0, weight=1)
        question_slot.grid_rowconfigure(0, weight=1)
        route_slot.grid_columnconfigure(0, weight=1)
        route_slot.grid_rowconfigure(0, weight=1)

        question_card = self._build_question_card(question_slot)
        question_card.grid(row=0, column=0, sticky="nsew")

        route_card = self._build_route_card(route_slot)
        route_card.grid(row=0, column=0, sticky="nsew")

        lower_row = self._build_examples_history_row(self)
        lower_row.grid(row=3, column=0, sticky="nsew")

        self.after_idle(self._focus_input)

    def _focus_input(self) -> None:
        if self.question_text is None:
            return
        try:
            self.question_text.focus_set()
        except tk.TclError:
            return

    def _section_header(self, parent, title: str, subtitle: str):
        header = theme.section_header(parent, title, subtitle)
        labels = [child for child in header.winfo_children() if isinstance(child, tk.Label)]
        if len(labels) >= 2:
            labels[1].configure(justify="left", anchor="w")
            _configure_auto_wrap(labels[1], padding=18, minimum=160)
        return header

    def _body_label(self, parent, *, text: str | None = None, textvariable=None, fg: str = theme.TEXT, font=None, pady=(0, 0)):
        label = tk.Label(
            parent,
            text=text,
            textvariable=textvariable,
            bg=theme.CARD,
            fg=fg,
            font=font or (theme.BODY_FONT, 10),
            justify="left",
            anchor="w",
        )
        return _configure_auto_wrap(label)

    def _emit_output(self, title: str, body: str, *, sign: bool = True) -> None:
        parts: list[str] = []

        def append_part(part) -> None:
            if part is None:
                return
            if isinstance(part, (list, tuple)):
                for item in part:
                    append_part(item)
                return
            parts.append(str(part))

        append_part(self.app._title_block(title))
        append_part(body)
        text = "\n".join(parts)
        if sign:
            text = self.app._with_export_signature(text)
        self.app.set_output(text)

    def _build_header_card(self, parent):
        card = theme.make_card(parent, pady=14)
        card.pack_forget()
        card.grid_columnconfigure(0, weight=1)

        header = self._section_header(
            card,
            "Chemistry AI",
            "Ask any chemistry question and let the system detect, solve, and explain it professionally.",
        )
        header.pack(fill="x", pady=(0, 8))

        intro = tk.Label(
            card,
            text="Ask anything in chemistry and let the system classify the topic, route the request, solve it with the internal engines, and return a polished academic answer.",
            bg=theme.CARD,
            fg=theme.TEXT,
            font=(theme.BODY_FONT, 10),
            justify="left",
            anchor="w",
        )
        intro.pack(fill="x", pady=(0, 8))
        _configure_auto_wrap(intro, padding=18, minimum=180)

        badge_row = tk.Frame(card, bg=theme.CARD)
        badge_row.pack(fill="x", pady=(0, 6))
        for text, color in (
            ("Natural Language", theme.ACCENT),
            ("Auto Routing", theme.SUCCESS),
            ("Academic Output", theme.WARN),
            ("Built-In Premium", theme.TITLE),
        ):
            theme.make_badge(badge_row, text, color=color).pack(side="left", padx=(0, 6))

        status = self._body_label(
            card,
            textvariable=self.status_var,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 10, "italic"),
        )
        status.pack(fill="x")
        return card

    def _build_summary_cards(self, parent):
        row = tk.Frame(parent, bg=theme.BG)
        for column in range(4):
            row.grid_columnconfigure(column, weight=1, uniform="chem_ai_stats")
        StatCard(row, "Domain", self.domain_var, accent=theme.ACCENT, value_wraplength=150).grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        StatCard(row, "Intent", self.intent_var, accent=theme.SUCCESS, value_wraplength=150).grid(row=0, column=1, sticky="nsew", padx=(0, 8))
        StatCard(row, "Confidence", self.confidence_var, accent=theme.WARN, value_wraplength=150).grid(row=0, column=2, sticky="nsew", padx=(0, 8))
        StatCard(row, "History", self.history_count_var, accent=theme.TITLE, value_wraplength=150).grid(row=0, column=3, sticky="nsew")
        return row

    def _build_question_card(self, parent):
        card = theme.make_card(parent, pady=14)
        card.pack_forget()
        header = self._section_header(
            card,
            "Ask Anything in Chemistry",
            "Type a natural chemistry question, equation, cell notation, or compact data text. Chemistry AI will classify, route, solve, and explain it.",
        )
        header.pack(fill="x", pady=(0, 8))

        self.question_text = ScrolledText(card, height=5, wrap="word", font=(theme.BODY_FONT, 11))
        theme.style_scrolled_text(self.question_text)
        self.question_text.pack(fill="both", expand=True, pady=(0, 10))

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Analyze", self.analyze_question).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Explain", self.explain_question, variant="secondary").pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Route Info", self.show_route_info, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Load Example", self.load_selected_example, compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Clear", self.clear_question, variant="ghost", compact=True).pack(side="left")
        return card

    def _build_route_card(self, parent):
        card = theme.make_card(parent, pady=14)
        card.pack_forget()
        header = self._section_header(
            card,
            "Routing Insight",
            "Chemistry AI shows why it selected a domain so the solving path stays transparent and trustworthy.",
        )
        header.pack(fill="x", pady=(0, 8))

        reason_title = tk.Label(
            card,
            text="Routing reason",
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 10, "bold"),
            anchor="w",
            justify="left",
        )
        reason_title.pack(fill="x", pady=(0, 4))

        reason_body = self._body_label(card, textvariable=self.reason_var, fg=theme.TEXT)
        reason_body.pack(fill="x", pady=(0, 10))

        note = tk.Label(
            card,
            text="Use Explain for a deeper academic answer or Route Info to inspect the parsing logic directly.",
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 10),
            justify="left",
            anchor="w",
        )
        note.pack(fill="x")
        _configure_auto_wrap(note, padding=18, minimum=150)
        return card

    def _style_listbox(self, widget: tk.Listbox) -> None:
        widget.configure(
            bg=theme.CARD_ALT,
            fg=theme.TEXT,
            selectbackground=theme.ACCENT,
            selectforeground=theme.TEXT,
            highlightthickness=1,
            highlightbackground=theme.EDGE,
            bd=0,
            relief="flat",
            activestyle="none",
            font=(theme.BODY_FONT, 10),
        )

    def _build_list_with_scrollbar(self, parent, *, height: int):
        holder = tk.Frame(parent, bg=theme.CARD)
        holder.pack(fill="both", expand=True)
        scrollbar = tk.Scrollbar(holder, orient="vertical")
        listbox = tk.Listbox(holder, height=height, exportselection=False, yscrollcommand=scrollbar.set)
        self._style_listbox(listbox)
        listbox.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=listbox.yview)
        scrollbar.pack(side="right", fill="y")
        return listbox

    def _build_examples_history_row(self, parent):
        row = tk.Frame(parent, bg=theme.BG)
        row.grid_columnconfigure(0, weight=3)
        row.grid_columnconfigure(1, weight=2)
        row.grid_rowconfigure(0, weight=1)

        examples_slot = tk.Frame(row, bg=theme.BG)
        examples_slot.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        history_slot = tk.Frame(row, bg=theme.BG)
        history_slot.grid(row=0, column=1, sticky="nsew")
        examples_slot.grid_columnconfigure(0, weight=1)
        examples_slot.grid_rowconfigure(0, weight=1)
        history_slot.grid_columnconfigure(0, weight=1)
        history_slot.grid_rowconfigure(0, weight=1)

        examples_card = theme.make_card(examples_slot, pady=14)
        examples_card.pack_forget()
        examples_card.grid(row=0, column=0, sticky="nsew")
        examples_header = self._section_header(
            examples_card,
            "Quick Examples",
            "Select a sample chemistry prompt, then press Load Example or Analyze.",
        )
        examples_header.pack(fill="x", pady=(0, 8))
        self.examples_list = self._build_list_with_scrollbar(examples_card, height=8)
        for display_text, _full_prompt in CHEMISTRY_AI_EXAMPLES:
            self.examples_list.insert("end", display_text)
        self.examples_list.selection_set(0)
        self.examples_list.bind("<Double-Button-1>", lambda _event: self.load_selected_example())

        history_card = theme.make_card(history_slot, pady=14)
        history_card.pack_forget()
        history_card.grid(row=0, column=0, sticky="nsew")
        history_header = self._section_header(
            history_card,
            "Recent Queries",
            "Reload recent prompts quickly during study, teaching, or live demonstrations.",
        )
        history_header.pack(fill="x", pady=(0, 8))
        self.history_list = self._build_list_with_scrollbar(history_card, height=8)
        self.history_list.bind("<Double-Button-1>", lambda _event: self.load_selected_history())
        self._refresh_history_list()
        return row

    def _get_question(self) -> str:
        if self.question_text is None:
            return ""
        return self.question_text.get("1.0", "end").strip()

    def _set_question(self, text: str) -> None:
        if self.question_text is None:
            return
        self.question_text.delete("1.0", "end")
        self.question_text.insert("1.0", text)

    def _update_route_display(self, classification) -> None:
        self.domain_var.set(classification.domain)
        self.intent_var.set(classification.intent.replace("_", " ").title())
        self.confidence_var.set(f"{classification.confidence:.0%}")
        self.reason_var.set(classification.reason)

    def _remember_query(self, question: str) -> None:
        cleaned = question.strip()
        if not cleaned:
            return
        if cleaned in self.recent_queries:
            self.recent_queries.remove(cleaned)
        self.recent_queries.insert(0, cleaned)
        self.recent_queries = self.recent_queries[:8]
        self._refresh_history_list()

    def _refresh_history_list(self) -> None:
        if self.history_list is None:
            return
        self.history_list.delete(0, "end")
        for item in self.recent_queries:
            self.history_list.insert("end", _shorten_prompt(item))
        count = len(self.recent_queries)
        self.history_count_var.set(f"{count} recent quer{'y' if count == 1 else 'ies'}")

    def load_selected_example(self) -> None:
        if self.examples_list is None:
            return
        selection = self.examples_list.curselection()
        if selection:
            index = selection[0]
        else:
            index = self.example_index % len(CHEMISTRY_AI_EXAMPLES)
            self.examples_list.selection_clear(0, "end")
            self.examples_list.selection_set(index)
        self.example_index = (index + 1) % len(CHEMISTRY_AI_EXAMPLES)
        _display_text, example = CHEMISTRY_AI_EXAMPLES[index]
        self._set_question(example)
        self.status_var.set("Example query loaded into Chemistry AI.")
        self._focus_input()

    def load_selected_history(self) -> None:
        if self.history_list is None:
            return
        selection = self.history_list.curselection()
        if not selection:
            return
        self._set_question(self.recent_queries[selection[0]])
        self.status_var.set("Recent query reloaded into Chemistry AI.")
        self._focus_input()

    def clear_question(self) -> None:
        self._set_question("")
        self.domain_var.set("Awaiting analysis")
        self.intent_var.set("Awaiting intent")
        self.confidence_var.set("Awaiting confidence")
        self.reason_var.set("No routing reason yet.")
        self.status_var.set("Chemistry AI input cleared.")
        self._focus_input()

    def analyze_question(self) -> None:
        question = self._get_question()
        classification, _parsed, response = self.router.solve(question, explain=False)
        self._update_route_display(classification)
        self._remember_query(question)
        self._emit_output("Chemistry AI | Universal Chemistry Solver", format_solver_output(response))
        self.status_var.set("Chemistry AI analyzed the question and sent a structured answer to the Professional Output Panel.")

    def explain_question(self) -> None:
        question = self._get_question()
        classification, _parsed, response = self.router.solve(question, explain=True)
        self._update_route_display(classification)
        self._remember_query(question)
        self._emit_output("Chemistry AI | Explanation Mode", format_solver_output(response))
        self.status_var.set("Chemistry AI generated a deeper chemistry explanation in the Professional Output Panel.")

    def show_route_info(self) -> None:
        question = self._get_question()
        classification, parsed = self.router.analyze_route(question)
        self._update_route_display(classification)
        self._emit_output("Chemistry AI | Route Inspection", format_route_report(question, classification, parsed), sign=False)
        self.status_var.set("Chemistry AI displayed the routing report and parsed signals.")


__all__ = ["CHEMISTRY_AI_EXAMPLES", "ChemistryAIWorkspace"]
