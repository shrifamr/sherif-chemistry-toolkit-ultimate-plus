from __future__ import annotations

import importlib.machinery
import importlib.util
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__, theme
from .chemistry_core import analyze_redox, balance_equation
from .formula_parser import parse_formula_counts
from .app_settings import get_course_directory, get_settings_path, set_course_directory
from .kinetics import guide_text
from .kinetics_workspace import KineticsWorkspace
from .periodic_enhancements import cyanide_detail_lines, extended_periodic_detail_lines, is_cyanide_query
from .specialty_workspaces import SpecialtyWorkspace, SPECIALTIES
from .widgets import SidebarButton


APP_DISPLAY_NAME = "Sherif Chemistry Toolkit Ultimate Plus"
APP_BUILD_LABEL = f"v{__version__} | Windows x64"


def _load_legacy_module():
    module_name = "sherif_chemistry_toolkit._legacy_main_window"
    if module_name in sys.modules:
        return sys.modules[module_name]
    package_dir = Path(__file__).resolve().parent
    legacy_path = package_dir / "main_window.pyc"
    loader = importlib.machinery.SourcelessFileLoader(module_name, str(legacy_path))
    spec = importlib.util.spec_from_loader(module_name, loader)
    if spec is None:
        raise ImportError(f"Unable to load legacy main window from {legacy_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    loader.exec_module(module)
    return module


_legacy = _load_legacy_module()
_LegacyMainWindow = _legacy.SherifChemistryToolkitUltimate
_legacy_safe_zoom = _LegacyMainWindow.__init__.__globals__["safe_zoom"]


def _safe_zoom_when_visible(window):
    """Keep legacy maximize logic from showing a withdrawn startup window."""
    try:
        if window.state() == "withdrawn":
            return
    except Exception:
        return
    _legacy_safe_zoom(window)


_LegacyMainWindow.__init__.__globals__["safe_zoom"] = _safe_zoom_when_visible


def _extend_page_meta(original: dict[str, tuple[str, str]]) -> dict[str, tuple[str, str]]:
    updated: dict[str, tuple[str, str]] = dict(original)
    updated.setdefault("kinetics", ("Kinetics", "Analyze reaction rates, rate laws, half-life, and concentration-time behavior."))
    updated.update({key: (value["title"], value["subtitle"]) for key, value in SPECIALTIES.items()})
    updated["overview"] = (
        "Dashboard",
        "A single place to start calculations, review activity, and move between chemistry workspaces.",
    )
    updated["reaction"] = (
        "Reactions & Stoichiometry",
        "Balance equations, inspect redox changes, and work through reaction analysis.",
    )
    updated["acid_base"] = (
        "Solutions & Equilibrium",
        "Analyze acids, bases, pH, pOH, buffers, and solution behavior.",
    )
    updated["electrochem"] = (
        "Electrochemistry",
        "Calculate cell potentials, oxidation states, Nernst behavior, and concentration cells.",
    )
    updated["settings"] = (
        "Settings",
        "Review the local workspace and the real calculation history used by this installation.",
    )
    return updated


def _join_text_parts(*parts) -> str:
    flattened: list[str] = []

    def append_part(part) -> None:
        if part is None:
            return
        if isinstance(part, (list, tuple)):
            for item in part:
                append_part(item)
            return
        flattened.append(str(part))

    for part in parts:
        append_part(part)
    return "\n".join(flattened)


class SherifChemistryToolkitUltimate(_LegacyMainWindow):
    PAGE_META = _extend_page_meta(_LegacyMainWindow.PAGE_META)
    INLINE_PAGES = {"overview", "kinetics", *SPECIALTIES}
    NAVIGATION = (
        ("overview", "Dashboard", None),
        ("reaction", "Reactions & Stoichiometry", None),
        ("stoichiometry", "Stoichiometry", "reaction"),
        ("acid_base", "Solutions & Equilibrium", None),
        ("solubility", "Solubility, Ksp & Precipitation", "acid_base"),
        ("electrochem", "Electrochemistry", None),
        ("kinetics", "Kinetics", None),
        ("periodic", "Periodic Table", None),
        ("organic", "Organic Chemistry", None),
        ("analytical", "Analytical Chemistry", None),
        ("petroleum", "Petroleum Chemistry", None),
        ("thermodynamics", "Thermodynamics", None),
        ("mathematics", "Mathematics III", None),
        ("supply_chain", "Supply Chain", None),
        ("safety", "Industrial Safety", None),
        ("study", "Study Center", None),
        ("design", "Design Studio", None),
        ("settings", "Settings", None),
    )
    TOP_NAV = (
        ("overview", "Dashboard", "\ue80f"),
        ("reaction", "Reaction", "\ue8ef"),
        ("acid_base", "Solutions", "\ue8f1"),
        ("electrochem", "Electrochemistry", "\ue945"),
        ("kinetics", "Kinetics", "\ue823"),
        ("periodic", "Periodic Table", "\ue80a"),
        ("labs", "Labs", "\ue7c1"),
        ("study", "Study", "\ue736"),
        ("settings", "Settings", "\ue713"),
    )
    LAB_MENU = (
        ("Stoichiometry", "stoichiometry"),
        ("Solubility, Ksp & Precipitation", "solubility"),
        ("Organic Chemistry", "organic"),
        ("Analytical Chemistry", "analytical"),
        ("Petroleum Chemistry", "petroleum"),
        ("Thermodynamics", "thermodynamics"),
        ("Mathematics III", "mathematics"),
        ("Supply Chain", "supply_chain"),
        ("Industrial Safety", "safety"),
        ("Design Studio", "design"),
    )

    def __init__(self, root, workspace_page=None, initial_input=None):
        self._custom_pages_built: set[str] = set()
        self._specialty_workspace_instances: dict[str, SpecialtyWorkspace] = {}
        self._navigation_buttons: dict[str, tk.Button] = {}
        super().__init__(root, workspace_page=workspace_page, initial_input=initial_input)
        self.root.title(APP_DISPLAY_NAME)
        self.root.after(150, self._apply_product_title)
        if workspace_page is None:
            self.show_page("reaction")
            self._refresh_navigation_state()

    def _apply_product_title(self):
        try:
            self.root.title(APP_DISPLAY_NAME)
        except tk.TclError:
            return

    def build_shell(self):
        """Build a compact top-navigation shell around the existing chemistry pages."""
        if getattr(self, "workspace_page", None):
            super().build_shell()
            return

        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        shell = tk.Frame(self.root, bg=theme.BG)
        shell.grid(row=0, column=0, sticky="nsew")
        shell.grid_rowconfigure(0, weight=1)
        shell.grid_columnconfigure(0, weight=1)

        content_shell = tk.Frame(shell, bg=theme.BG)
        content_shell.grid(row=0, column=0, sticky="nsew")
        content_shell.grid_rowconfigure(3, weight=1)
        content_shell.grid_columnconfigure(0, weight=1)

        self._build_app_header(content_shell)
        self._build_top_navigation(content_shell)

        self.page_header = tk.Frame(content_shell, bg=theme.BG)
        self.page_header.grid(row=2, column=0, sticky="ew", padx=30, pady=(18, 9))
        self.page_header.grid_columnconfigure(0, weight=1)
        tk.Label(
            self.page_header,
            textvariable=self.page_title_var,
            bg=theme.BG,
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 22, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        tk.Label(
            self.page_header,
            textvariable=self.page_subtitle_var,
            bg=theme.BG,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            anchor="w",
            justify="left",
            wraplength=1100,
        ).grid(row=1, column=0, sticky="ew", pady=(4, 0))

        work_area = tk.Frame(content_shell, bg=theme.BG)
        work_area.grid(row=3, column=0, sticky="nsew", padx=30, pady=(0, 20))
        work_area.grid_rowconfigure(0, weight=1)
        work_area.grid_columnconfigure(0, weight=3, minsize=580)
        work_area.grid_columnconfigure(1, weight=2, minsize=300)

        self.work_area = work_area
        self.page_stack = tk.Frame(work_area, bg=theme.BG)
        self.page_stack.grid(row=0, column=0, sticky="nsew", padx=(0, 16))
        self.page_stack.grid_rowconfigure(0, weight=1)
        self.page_stack.grid_columnconfigure(0, weight=1)
        self.console_panel = self._build_output_panel(work_area)
        self.console_panel.grid(row=0, column=1, sticky="nsew")
        self.build_pages()

    def _build_app_header(self, parent):
        header = tk.Frame(parent, bg=theme.PANEL, height=64, highlightthickness=1, highlightbackground=theme.EDGE)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)

        mark_path = theme.resource_path("sherif_chemistry_toolkit", "assets", "chemistry_toolkit_flask_mark.png")
        try:
            self._app_mark_image = tk.PhotoImage(file=str(mark_path))
            scale = max(1, (max(self._app_mark_image.width(), self._app_mark_image.height()) + 41) // 42)
            if scale > 1:
                self._app_mark_image = self._app_mark_image.subsample(scale, scale)
            tk.Label(header, image=self._app_mark_image, bg=theme.PANEL).grid(row=0, column=0, padx=(22, 12), pady=10)
        except tk.TclError:
            tk.Label(header, text="CT", bg=theme.SOFT, fg=theme.ACCENT, font=(theme.DISPLAY_FONT, 13, "bold"), padx=8, pady=7).grid(row=0, column=0, padx=(22, 12), pady=10)

        tk.Label(
            header,
            text="Chemistry Toolkit",
            bg=theme.PANEL,
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 17, "bold"),
            anchor="w",
        ).grid(row=0, column=1, sticky="w")

        search = tk.Frame(
            header,
            bg=theme.CARD_ALT,
            highlightthickness=1,
            highlightbackground=theme.EDGE,
            highlightcolor=theme.ACCENT,
        )
        search.grid(row=0, column=2, sticky="ew", padx=(30, 20), pady=12)
        search.grid_columnconfigure(1, weight=1)
        tk.Label(
            search,
            text="\ue721",
            bg=theme.CARD_ALT,
            fg=theme.SUBTEXT,
            font=("Segoe MDL2 Assets", 13),
        ).grid(row=0, column=0, padx=(12, 6), pady=9)
        self.nav_search_var = tk.StringVar(value="Find a chemistry tool")
        self._search_placeholder = True
        self._nav_search_entry = tk.Entry(
            search,
            textvariable=self.nav_search_var,
            bg=theme.CARD_ALT,
            fg=theme.SUBTEXT,
            insertbackground=theme.ACCENT,
            relief="flat",
            bd=0,
            font=(theme.BODY_FONT, 10),
        )
        self._nav_search_entry.grid(row=0, column=1, sticky="ew", padx=(0, 12), pady=8)
        self._nav_search_entry.bind("<FocusIn>", self._clear_search_placeholder)
        self._nav_search_entry.bind("<FocusOut>", self._restore_search_placeholder)
        self._nav_search_entry.bind("<Return>", self._activate_search_match)
        self.root.bind_all("<Control-k>", lambda _event: self._focus_tool_search())

        status = tk.Frame(header, bg=theme.PANEL)
        status.grid(row=0, column=3, sticky="e", padx=(0, 22))
        tk.Frame(status, bg=theme.ACCENT, width=8, height=8).pack(side="left", padx=(0, 8))
        tk.Label(status, text="LOCAL  /  READY", bg=theme.PANEL, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 8, "bold")).pack(side="left")

    def _build_top_navigation(self, parent):
        nav_shell = tk.Frame(parent, bg=theme.PANEL2, height=54, highlightthickness=1, highlightbackground=theme.EDGE)
        nav_shell.grid(row=1, column=0, sticky="ew")
        nav_shell.grid_propagate(False)
        nav_shell.grid_columnconfigure(0, weight=1)
        nav_row = tk.Frame(nav_shell, bg=theme.PANEL2)
        nav_row.pack(fill="both", expand=True, padx=18, pady=3)
        self._navigation_buttons = {}
        self._navigation_button_parts = {}
        self._navigation_targets = {}
        for column in range(len(self.TOP_NAV)):
            nav_row.grid_columnconfigure(column, weight=1, uniform="topnav")
        labs_menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=theme.PANEL,
            fg=theme.TEXT,
            activebackground=theme.SOFT,
            activeforeground=theme.TITLE,
            relief="flat",
            bd=1,
            font=(theme.BODY_FONT, 9),
        )
        for label, page_id in self.LAB_MENU:
            labs_menu.add_command(label=label, command=lambda target=page_id: self.handle_sidebar_action(target))
        self.labs_menu = labs_menu

        for column, (page_id, label, icon) in enumerate(self.TOP_NAV):
            targets = {page_id}
            if page_id == "labs":
                targets = {target for _menu_label, target in self.LAB_MENU}
            item = tk.Frame(
                nav_row,
                bg=theme.PANEL2,
                cursor="hand2",
                takefocus=True,
                highlightthickness=1,
                highlightbackground=theme.PANEL2,
                highlightcolor=theme.ACCENT,
            )
            item.configure(width=118, height=46)
            item.grid(row=0, column=column, sticky="nsew", padx=2)
            item.grid_propagate(False)
            glyph = tk.Label(item, text=icon, bg=theme.PANEL2, fg=theme.SUBTEXT, font=("Segoe MDL2 Assets", 14))
            glyph.pack(side="left", padx=(9, 6), pady=(7, 9))
            caption = tk.Label(item, text=label, bg=theme.PANEL2, fg=theme.TEXT, font=(theme.BODY_FONT, 9, "bold"))
            caption.pack(side="left", fill="x", expand=True, pady=(7, 9))
            indicator = tk.Frame(item, bg=theme.PANEL2, height=2)
            indicator.pack(side="bottom", fill="x")
            self._navigation_buttons[page_id] = item
            self._navigation_button_parts[page_id] = (glyph, caption, indicator)
            self._navigation_targets[page_id] = targets
            action = self._open_labs_menu if page_id == "labs" else lambda target=page_id: self.handle_sidebar_action(target)
            for widget in (item, glyph, caption):
                widget.bind("<Button-1>", lambda _event, callback=action: callback())
                widget.bind("<Return>", lambda _event, callback=action: callback())
                widget.bind("<space>", lambda _event, callback=action: callback())
        self._refresh_navigation_state()

    def _open_labs_menu(self):
        item = self._navigation_buttons.get("labs")
        if item is None:
            return
        try:
            self.labs_menu.tk_popup(item.winfo_rootx(), item.winfo_rooty() + item.winfo_height())
        finally:
            self.labs_menu.grab_release()

    def _clear_search_placeholder(self, _event=None):
        if self._search_placeholder:
            self.nav_search_var.set("")
            self._nav_search_entry.configure(fg=theme.TEXT)
            self._search_placeholder = False

    def _restore_search_placeholder(self, _event=None):
        if not self.nav_search_var.get().strip():
            self.nav_search_var.set("Find a chemistry tool")
            self._nav_search_entry.configure(fg=theme.SUBTEXT)
            self._search_placeholder = True

    def _focus_tool_search(self):
        self._nav_search_entry.focus_set()
        self._clear_search_placeholder()

    def _activate_search_match(self, _event=None):
        query = self.nav_search_var.get().strip().casefold()
        if not query or self._search_placeholder:
            return "break"
        exact = [(page_id, label) for page_id, label, _parent in self.NAVIGATION if query == label.casefold()]
        matches = exact or [(page_id, label) for page_id, label, _parent in self.NAVIGATION if query in label.casefold()]
        if matches:
            self.handle_sidebar_action(matches[0][0])
            self.nav_search_var.set("Find a chemistry tool")
            self._search_placeholder = True
            self._nav_search_entry.configure(fg=theme.SUBTEXT)
            self.root.focus_set()
        else:
            self.console_status_var.set(f"No tool found for ‘{query}’.")
        return "break"

    def _build_workstation_sidebar(self, parent):
        brand = tk.Frame(parent, bg=theme.PANEL2)
        brand.pack(fill="x", padx=18, pady=(20, 16))
        tk.Label(
            brand,
            text="SHERIF",
            bg=theme.PANEL2,
            fg=theme.TITLE,
            font=("Bahnschrift", 18, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            brand,
            text="Chemistry Studio",
            bg=theme.PANEL2,
            fg=theme.TEXT,
            font=(theme.BODY_FONT, 10, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(1, 0))
        tk.Label(
            brand,
            text="Scientific workstation",
            bg=theme.PANEL2,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            anchor="w",
        ).pack(fill="x", pady=(3, 0))

        navigation_shell = tk.Frame(parent, bg=theme.PANEL2)
        navigation_shell.pack(fill="both", expand=True, padx=(12, 6))
        navigation_shell.grid_rowconfigure(0, weight=1)
        navigation_shell.grid_columnconfigure(0, weight=1)
        navigation_canvas = tk.Canvas(navigation_shell, bg=theme.PANEL2, highlightthickness=0, bd=0)
        navigation_scrollbar = ttk.Scrollbar(navigation_shell, orient="vertical", command=navigation_canvas.yview)
        navigation = tk.Frame(navigation_canvas, bg=theme.PANEL2)
        navigation_window = navigation_canvas.create_window((0, 0), window=navigation, anchor="nw")
        navigation_canvas.configure(yscrollcommand=navigation_scrollbar.set)
        navigation.grid_columnconfigure(0, weight=1)
        navigation.bind("<Configure>", lambda _event: navigation_canvas.configure(scrollregion=navigation_canvas.bbox("all")))
        navigation_canvas.bind("<Configure>", lambda event: navigation_canvas.itemconfigure(navigation_window, width=event.width))
        navigation_canvas.grid(row=0, column=0, sticky="nsew")
        navigation_scrollbar.grid(row=0, column=1, sticky="ns")
        navigation_canvas.bind("<MouseWheel>", lambda event: navigation_canvas.yview_scroll(int(-event.delta / 120), "units"))
        navigation.bind("<MouseWheel>", lambda event: navigation_canvas.yview_scroll(int(-event.delta / 120), "units"))
        for page_id, label, parent_page in self.NAVIGATION:
            self._make_navigation_button(navigation, page_id, label, parent_page)

        footer = tk.Label(
            parent,
            text="Local calculations and history",
            bg=theme.PANEL2,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 8),
            anchor="w",
        )
        footer.pack(fill="x", padx=18, pady=(8, 18))

    def _make_navigation_button(self, parent, page_id, label, parent_page):
        is_module = parent_page is not None
        button = tk.Button(
            parent,
            text=("    " if is_module else "") + label,
            command=lambda value=page_id: self.handle_sidebar_action(value),
            anchor="w",
            justify="left",
            bg=theme.PANEL2,
            fg=theme.SUBTEXT if is_module else theme.TEXT,
            activebackground=theme.ACCENT,
            activeforeground="white",
            relief="flat",
            bd=0,
            padx=12,
            pady=7 if is_module else 9,
            cursor="hand2",
            font=(theme.BODY_FONT, 9 if is_module else 10, "normal" if is_module else "bold"),
            highlightthickness=1,
            highlightbackground=theme.PANEL2,
        )
        button.pack(fill="x", pady=(0, 2))
        self._navigation_buttons[page_id] = button

    def _refresh_navigation_state(self):
        current = getattr(self, "current_page", "overview")
        for page_id, button in getattr(self, "_navigation_buttons", {}).items():
            active = current in getattr(self, "_navigation_targets", {}).get(page_id, {page_id})
            background = theme.SOFT if active else theme.PANEL2
            button.configure(bg=background, highlightbackground=theme.EDGE if active else theme.PANEL2)
            parts = getattr(self, "_navigation_button_parts", {}).get(page_id)
            if parts:
                glyph, caption, indicator = parts
                glyph.configure(bg=background, fg=theme.ACCENT if active else theme.SUBTEXT)
                caption.configure(bg=background, fg=theme.TITLE if active else theme.TEXT)
                indicator.configure(bg=theme.ACCENT if active else theme.PANEL2)

    def _configure_page_layout(self, page_id):
        if not hasattr(self, "work_area"):
            return
        if page_id == "reaction":
            self.page_header.grid_remove()
            self.console_panel.grid_remove()
            self.page_stack.grid_configure(row=0, column=0, columnspan=2, sticky="nsew", padx=0)
            self.work_area.grid_columnconfigure(0, weight=1, minsize=0)
            self.work_area.grid_columnconfigure(1, weight=0, minsize=0)
        else:
            self.page_header.grid()
            self.console_panel.grid()
            self.page_stack.grid_configure(row=0, column=0, columnspan=1, sticky="nsew", padx=(0, 16))
            self.work_area.grid_columnconfigure(0, weight=3, minsize=580)
            self.work_area.grid_columnconfigure(1, weight=2, minsize=300)

    def build_sidebar(self, parent):
        super().build_sidebar(parent)
        self._ensure_kinetics_sidebar_button()

    def _ensure_kinetics_sidebar_button(self):
        if not getattr(self, "page_buttons", None):
            return

        button_frame = next(iter(self.page_buttons.values())).master
        if "kinetics" not in self.page_buttons:
            self.page_buttons["kinetics"] = SidebarButton(
                button_frame,
                text="Kinetics",
                command=lambda: self.handle_sidebar_action("kinetics"),
            )

        order = [
            "overview",
            "reaction",
            "electrochem",
            "kinetics",
            "acid_base",
            "solubility",
            "stoichiometry",
            "periodic",
            "organic",
            "analytical",
            "petroleum",
            "thermodynamics",
            "mathematics",
            "supply_chain",
            "safety",
            "design",
            "study",
        ]
        for column in range(3):
            button_frame.grid_columnconfigure(column, weight=1, uniform="top_nav")
        for index, page_id in enumerate(order):
            button = self.page_buttons.get(page_id)
            if button is None:
                continue
            button.grid(row=index // 3, column=index % 3, padx=3, pady=3, sticky="ew")

    def build_pages(self):
        super().build_pages()
        self._replace_page_shell("reaction")
        self.build_reaction_page(self.pages["reaction"])
        for page_id in SPECIALTIES:
            self._replace_page_shell(page_id)
        self.build_settings_page(self.pages["settings"].content)

    def _build_workspace_page(self, parent):
        if getattr(self, "workspace_page", None) == "kinetics":
            self.build_kinetics_page(parent)
            return
        page_id = getattr(self, "workspace_page", None)
        if page_id in SPECIALTIES:
            self.build_specialty_page(parent, page_id)
            return
        super()._build_workspace_page(parent)

    def build_kinetics_page(self, parent):
        workspace = KineticsWorkspace(parent, self)
        workspace.pack(fill="both", expand=True)

    def build_specialty_page(self, parent, page_id):
        workspace = SpecialtyWorkspace(parent, self, page_id)
        workspace.pack(fill="both", expand=True)

    def _ensure_custom_page_built(self, page_id):
        if page_id in self._custom_pages_built:
            return
        page = getattr(self, "pages", {}).get(page_id)
        if page is None:
            return
        parent = self._page_parent(page)
        if page_id in SPECIALTIES and not parent.winfo_children():
            self.build_specialty_page(parent, page_id)
        elif page_id == "kinetics" and not parent.winfo_children():
            self.build_kinetics_page(parent)
        self._refresh_scrollable_page(page)
        self._custom_pages_built.add(page_id)

    def _page_parent(self, page):
        return getattr(page, "content", page)

    def _replace_page_shell(self, page_id):
        page = getattr(self, "pages", {}).get(page_id)
        if page is None or not hasattr(page, "content"):
            return
        parent = page.master
        page.destroy()
        replacement = tk.Frame(parent, bg=theme.BG, padx=12, pady=12)
        replacement.grid(row=0, column=0, sticky="nsew")
        self.pages[page_id] = replacement

    def _refresh_scrollable_page(self, page, *, reset_scroll: bool = False):
        canvas = getattr(page, "canvas", None)
        if canvas is None:
            return
        def apply_refresh():
            try:
                width = canvas.winfo_width()
                if width > 1 and hasattr(page, "_sync_width"):
                    page._sync_width(SimpleNamespace(width=width))
                if hasattr(page, "_sync_scroll_region"):
                    page._sync_scroll_region()
                if reset_scroll:
                    canvas.yview_moveto(0)
            except tk.TclError:
                return

        canvas.after_idle(apply_refresh)

    def build_reaction_page(self, parent):
        """Build the selected split-pane reaction workbench using the existing engine."""
        page = tk.Frame(parent, bg=theme.BG, padx=0, pady=0)
        page.pack(fill="both", expand=True)
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(1, weight=1)

        banner = tk.Frame(page, bg="#193b36", height=78)
        banner.grid(row=0, column=0, sticky="ew", pady=(8, 18))
        banner.grid_propagate(False)
        banner.grid_columnconfigure(1, weight=1)
        tk.Frame(banner, bg=theme.ACCENT, width=7).grid(row=0, column=0, sticky="ns", padx=(0, 18))
        tk.Label(
            banner,
            text="Reaction workbench",
            bg="#193b36",
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 22, "bold"),
            anchor="w",
        ).grid(row=0, column=1, sticky="ew", pady=17)

        workbench = tk.Frame(page, bg=theme.BG)
        workbench.grid(row=1, column=0, sticky="nsew")
        workbench.grid_rowconfigure(0, weight=1)
        workbench.grid_columnconfigure(0, weight=1, uniform="reaction-pane", minsize=420)
        workbench.grid_columnconfigure(1, weight=0, minsize=1)
        workbench.grid_columnconfigure(2, weight=1, uniform="reaction-pane", minsize=440)

        input_pane = tk.Frame(workbench, bg=theme.BG)
        input_pane.grid(row=0, column=0, sticky="nsew", padx=(0, 28))
        input_pane.grid_columnconfigure(0, weight=1)
        tk.Label(
            input_pane,
            text="Reactants and products",
            bg=theme.BG,
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 17, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(18, 10))
        tk.Frame(input_pane, bg=theme.EDGE, height=1).grid(row=1, column=0, sticky="ew")

        self.reaction_input_var = tk.StringVar(value="Fe + O₂ → Fe₂O₃")
        self.master_entry = theme.make_entry(
            input_pane,
            textvariable=self.reaction_input_var,
            font=(theme.CODE_FONT, 18),
        )
        self.master_entry.grid(row=2, column=0, sticky="ew", pady=(24, 18), ipady=10)
        self.master_entry.bind("<Return>", lambda _event: self._update_workbench_result(add_history=True))

        self.reaction_medium_var = tk.StringVar(value="Neutral")
        self.step_var = tk.BooleanVar(value=False)
        self.auto_balance_var = tk.BooleanVar(value=True)

        self._reaction_options_open = False
        options_toggle = tk.Button(
            input_pane,
            text="More options  +",
            command=self._toggle_reaction_options,
            bg=theme.BG,
            fg=theme.SUBTEXT,
            activebackground=theme.BG,
            activeforeground=theme.ACCENT,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=(theme.BODY_FONT, 9, "bold"),
            anchor="w",
        )
        options_toggle.grid(row=3, column=0, sticky="w", pady=(0, 13))
        self._reaction_options_toggle = options_toggle

        self.reaction_options_frame = tk.Frame(input_pane, bg=theme.BG)
        self.reaction_options_frame.grid_columnconfigure(1, weight=1)
        self.reaction_medium_combo = ttk.Combobox(
            self.reaction_options_frame,
            textvariable=self.reaction_medium_var,
            values=("Neutral", "Acidic", "Basic"),
            state="readonly",
            style="Studio.TCombobox",
            width=12,
        )
        tk.Label(
            self.reaction_options_frame,
            text="Balancing medium",
            bg=theme.BG,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9, "bold"),
        ).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 7))
        self.reaction_medium_combo.grid(row=0, column=1, sticky="w", pady=(0, 7))
        tk.Checkbutton(
            self.reaction_options_frame,
            text="Auto-balance before analysis",
            variable=self.auto_balance_var,
            bg=theme.BG,
            fg=theme.TEXT,
            activebackground=theme.BG,
            activeforeground=theme.TEXT,
            selectcolor=theme.CARD_ALT,
            font=(theme.BODY_FONT, 9),
            cursor="hand2",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=3)
        tk.Checkbutton(
            self.reaction_options_frame,
            text="Step-by-step explanation",
            variable=self.step_var,
            bg=theme.BG,
            fg=theme.TEXT,
            activebackground=theme.BG,
            activeforeground=theme.TEXT,
            selectcolor=theme.CARD_ALT,
            font=(theme.BODY_FONT, 9),
            cursor="hand2",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=3)
        self.reaction_options_frame.grid_remove()

        action_row = tk.Frame(input_pane, bg=theme.BG)
        action_row.grid(row=4, column=0, sticky="w", pady=(0, 14))
        theme.make_button(action_row, "Balance reaction", lambda: self._update_workbench_result(add_history=True), variant="success").pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Analyze", self._analyze_workbench_reaction, variant="secondary", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(action_row, "Example", self._load_workbench_example, variant="ghost", compact=True).pack(side="left")
        self._reaction_action_row = action_row

        tools_row = tk.Frame(input_pane, bg=theme.BG)
        tools_row.grid(row=5, column=0, sticky="w", pady=(3, 0))
        theme.make_button(tools_row, "Copy result", self._copy_workbench_result, variant="ghost", compact=True).pack(side="left", padx=(0, 8))
        theme.make_button(tools_row, "Open full report", self.open_output_window, variant="ghost", compact=True).pack(side="left")
        self._reaction_tools_row = tools_row
        self.workbench_status_var = tk.StringVar(value="Example ready")
        self._reaction_status_label = tk.Label(
            input_pane,
            textvariable=self.workbench_status_var,
            bg=theme.BG,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 9),
            anchor="w",
        )
        self._reaction_status_label.grid(row=6, column=0, sticky="w", pady=(14, 0))

        tk.Frame(workbench, bg=theme.EDGE, width=1).grid(row=0, column=1, sticky="ns", pady=(18, 10))

        result_pane = tk.Frame(workbench, bg=theme.BG)
        result_pane.grid(row=0, column=2, sticky="nsew", padx=(28, 0))
        result_pane.grid_columnconfigure(0, weight=1)
        result_pane.grid_rowconfigure(2, weight=1)
        tk.Label(
            result_pane,
            text="Balanced equation",
            bg=theme.BG,
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 17, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", pady=(18, 10))
        tk.Frame(result_pane, bg=theme.EDGE, height=1).grid(row=1, column=0, sticky="ew")
        self.reaction_result_var = tk.StringVar(value="")
        result_surface = tk.Frame(result_pane, bg="#1b302d", highlightthickness=1, highlightbackground="#33544d")
        result_surface.grid(row=2, column=0, sticky="ew", pady=(23, 27))
        result_surface.grid_columnconfigure(0, weight=0, minsize=7)
        tk.Frame(result_surface, bg=theme.ACCENT, width=7).grid(row=0, column=0, sticky="nsw")
        result_label = tk.Label(
            result_surface,
            textvariable=self.reaction_result_var,
            bg="#1b302d",
            fg=theme.TITLE,
            font=(theme.CODE_FONT, 23),
            anchor="w",
            justify="left",
            padx=20,
            pady=23,
        )
        result_label.grid(row=0, column=1, sticky="ew")
        result_surface.grid_columnconfigure(1, weight=1)
        result_surface.bind("<Configure>", lambda event: result_label.configure(wraplength=max(300, event.width - 45)))

        table_header = tk.Frame(result_pane, bg=theme.BG)
        table_header.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        table_header.grid_columnconfigure(0, weight=1)
        self.atom_status_var = tk.StringVar(value="")
        tk.Label(
            table_header,
            text="Element check",
            bg=theme.BG,
            fg=theme.TITLE,
            font=(theme.DISPLAY_FONT, 12, "bold"),
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            table_header,
            textvariable=self.atom_status_var,
            bg=theme.BG,
            fg=theme.ACCENT,
            font=(theme.BODY_FONT, 9, "bold"),
        ).grid(row=0, column=1, sticky="e")
        self.atom_table_frame = tk.Frame(result_pane, bg=theme.BG)
        self.atom_table_frame.grid(row=4, column=0, sticky="new")
        self.atom_table_frame.grid_columnconfigure(0, weight=1)
        self.atom_table_frame.grid_columnconfigure(1, weight=1)
        self.atom_table_frame.grid_columnconfigure(2, weight=1)

        recent = tk.Frame(page, bg=theme.BG)
        recent.grid(row=2, column=0, sticky="ew", pady=(18, 0))
        recent.grid_columnconfigure(0, weight=1)
        tk.Frame(recent, bg=theme.EDGE, height=1).grid(row=0, column=0, sticky="ew", pady=(0, 13))
        recent_heading = tk.Frame(recent, bg=theme.BG)
        recent_heading.grid(row=1, column=0, sticky="ew", pady=(0, 3))
        recent_heading.grid_columnconfigure(0, weight=1)
        tk.Label(recent_heading, text="Recent tasks", bg=theme.BG, fg=theme.TITLE, font=(theme.DISPLAY_FONT, 15, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(recent_heading, text="From local history", bg=theme.BG, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 9)).grid(row=0, column=1, sticky="e")
        self.recent_tasks_frame = tk.Frame(recent, bg=theme.BG)
        self.recent_tasks_frame.grid(row=2, column=0, sticky="ew")
        self._refresh_recent_tasks()

        self._update_workbench_result(add_history=False, show_error=False)

    def _toggle_reaction_options(self):
        self._reaction_options_open = not self._reaction_options_open
        if self._reaction_options_open:
            self.reaction_options_frame.grid(row=4, column=0, sticky="ew", pady=(0, 12))
            self._reaction_options_toggle.configure(text="Fewer options  −")
            self._reaction_action_row.grid_configure(row=5)
            self._reaction_tools_row.grid_configure(row=6)
            self._reaction_status_label.grid_configure(row=7)
        else:
            self.reaction_options_frame.grid_remove()
            self._reaction_options_toggle.configure(text="More options  +")
            self._reaction_action_row.grid_configure(row=4)
            self._reaction_tools_row.grid_configure(row=5)
            self._reaction_status_label.grid_configure(row=6)

    def _side_atom_totals(self, side):
        totals = {}
        for species in re.split(r"\s+\+\s+", side.strip()):
            species = species.strip()
            if not species:
                continue
            coefficient_match = re.match(r"^(\d+)\s*(.+)$", species)
            coefficient = int(coefficient_match.group(1)) if coefficient_match else 1
            formula = coefficient_match.group(2) if coefficient_match else species
            formula = re.sub(r"\((?:aq|s|l|g)\)\s*$", "", formula, flags=re.IGNORECASE).replace(" ", "")
            if re.search(r"\^\d*[+-]$", formula):
                formula = re.sub(r"\^\d*[+-]$", "", formula)
            elif re.search(r"\]\d+[+-]$", formula) or re.fullmatch(r"[A-Z][a-z]?\d+[+-]", formula):
                formula = re.sub(r"\d+[+-]$", "", formula)
            else:
                formula = formula.rstrip("+-")
            for element, count in parse_formula_counts(formula).items():
                totals[element] = totals.get(element, 0) + coefficient * count
        return totals

    def _pretty_equation(self, equation):
        subscripts = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
        superscripts = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")
        sides = re.split(r"\s*(?:->|→|=)\s*", str(equation).strip(), maxsplit=1)
        if len(sides) != 2:
            return str(equation).translate(subscripts)

        def pretty_formula(formula):
            formula = formula.strip()
            explicit_charge = re.search(r"\^(\d*)([+-])$", formula)
            if explicit_charge:
                base = formula[:explicit_charge.start()].translate(subscripts)
                charge = explicit_charge.group(1) + explicit_charge.group(2)
                return base + charge.translate(superscripts)
            group_charge = re.search(r"\](\d+)([+-])$", formula)
            if group_charge:
                base = formula[:group_charge.start() + 1].translate(subscripts)
                charge = group_charge.group(1) + group_charge.group(2)
                return base + charge.translate(superscripts)
            monatomic_charge = re.fullmatch(r"([A-Z][a-z]?)(\d+)([+-])", formula)
            if monatomic_charge:
                base = monatomic_charge.group(1).translate(subscripts)
                charge = monatomic_charge.group(2) + monatomic_charge.group(3)
                return base + charge.translate(superscripts)
            if formula.endswith(("+", "-")):
                return formula[:-1].translate(subscripts) + formula[-1].translate(superscripts)
            return formula.translate(subscripts)

        def pretty_side(side):
            rendered = []
            for species in re.split(r"\s+\+\s+", side.strip()):
                coefficient_match = re.match(r"^(\d+)\s*(.+)$", species.strip())
                if coefficient_match:
                    coefficient = coefficient_match.group(1)
                    formula = coefficient_match.group(2)
                else:
                    coefficient = ""
                    formula = species.strip()
                rendered.append(coefficient + pretty_formula(formula))
            return " + ".join(rendered)

        return f"{pretty_side(sides[0])} → {pretty_side(sides[1])}"

    def _reaction_atom_totals(self, equation):
        sides = re.split(r"\s*(?:->|→|=)\s*", equation, maxsplit=1)
        if len(sides) != 2:
            return None
        try:
            return self._side_atom_totals(sides[0]), self._side_atom_totals(sides[1])
        except (ValueError, TypeError):
            return None

    def _render_atom_table(self, totals):
        for child in self.atom_table_frame.winfo_children():
            child.destroy()
        headings = ("Element", "Reactants", "Products")
        for column, label in enumerate(headings):
            tk.Label(
                self.atom_table_frame,
                text=label,
                bg=theme.SOFT,
                fg=theme.TITLE,
                font=(theme.BODY_FONT, 9, "bold"),
                anchor="w" if column == 0 else "center",
                padx=12,
                pady=8,
            ).grid(row=0, column=column, sticky="ew", padx=(0, 1))
        if totals is None:
            tk.Label(
                self.atom_table_frame,
                text="Atom totals are not available for this formula notation.",
                bg=theme.BG,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 9),
                anchor="w",
            ).grid(row=1, column=0, columnspan=3, sticky="ew", pady=(10, 0))
            self.atom_status_var.set("")
            return
        reactants, products = totals
        elements = sorted(set(reactants) | set(products))
        is_balanced = all(reactants.get(element, 0) == products.get(element, 0) for element in elements)
        for row_index, element in enumerate(elements, start=1):
            row_bg = theme.BG if row_index % 2 else theme.PANEL
            values = (element, str(reactants.get(element, 0)), str(products.get(element, 0)))
            for column, value in enumerate(values):
                tk.Label(
                    self.atom_table_frame,
                    text=value,
                    bg=row_bg,
                    fg=theme.TEXT,
                    font=(theme.CODE_FONT, 10) if column else (theme.BODY_FONT, 10, "bold"),
                    anchor="w" if column == 0 else "center",
                    padx=12,
                    pady=7,
                ).grid(row=row_index, column=column, sticky="ew", padx=(0, 1))
        self.atom_status_var.set("Atom totals match" if is_balanced else "Atom totals differ")
        if not is_balanced:
            self.atom_status_var.set("Check the equation")

    def _update_workbench_result(self, *, add_history=False, show_error=True, update_report=True):
        raw_equation = self.reaction_input_var.get().strip()
        if not raw_equation:
            self.reaction_result_var.set("Enter a reaction to begin.")
            self.atom_status_var.set("")
            self._render_atom_table(None)
            if show_error:
                messagebox.showwarning("Missing reaction", "Enter a reaction equation first.", parent=self.root)
            return None
        equation = raw_equation.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")).replace("→", "->")
        medium = self.reaction_medium_var.get().strip().lower()
        try:
            balanced = balance_equation(equation, medium=medium)
            analysis = analyze_redox(balanced)
            normalized = str(analysis.get("normalized") or balanced).replace(" = ", " -> ")
            atom_totals = self._reaction_atom_totals(normalized)
        except Exception as error:
            self.reaction_result_var.set("Unable to balance this reaction.")
            self._render_atom_table(None)
            self.workbench_status_var.set("Could not balance reaction")
            if show_error:
                messagebox.showerror("Balancing error", str(error), parent=self.root)
            return None

        self._current_balanced_equation = normalized
        display_equation = self._pretty_equation(normalized)
        self.reaction_result_var.set(display_equation)
        self._render_atom_table(atom_totals)
        self.workbench_status_var.set("Balanced successfully")
        if update_report:
            reactants, products = atom_totals if atom_totals is not None else ({}, {})
            element_lines = [f"{element}: {reactants.get(element, 0)} / {products.get(element, 0)}" for element in sorted(set(reactants) | set(products))]
            report = self._with_export_signature(
                _join_text_parts(
                    self._title_block("Reaction Balancer"),
                    self._kv("Original", raw_equation),
                    self._kv("Balanced", normalized),
                    self._section_block("Element check"),
                    element_lines or "Atom-count summary is unavailable for this notation.",
                )
            )
            self.set_output(report)
            self.master_entry.focus_set()
        if add_history:
            self.add_to_history(normalized)
            self._refresh_recent_tasks()
        return normalized

    def _analyze_workbench_reaction(self):
        normalized = self._update_workbench_result(add_history=False, update_report=False)
        if normalized:
            original = self.reaction_input_var.get()
            self.reaction_input_var.set(original.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")).replace("→", "->"))
            self.handle_master_reaction()
            self.reaction_input_var.set(original)
            self._refresh_recent_tasks()

    def _copy_workbench_result(self):
        value = self.reaction_result_var.get().strip()
        if not value or value == "Enter a reaction to begin.":
            self.console_status_var.set("Nothing to copy yet.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.console_status_var.set("Balanced equation copied.")

    def _load_workbench_example(self):
        self.load_next_example()
        self._update_workbench_result(add_history=False, show_error=False)

    def _refresh_recent_tasks(self):
        frame = getattr(self, "recent_tasks_frame", None)
        if frame is None:
            return
        for child in frame.winfo_children():
            child.destroy()
        recent = list(reversed(getattr(self, "history", [])))[:3]
        if not recent:
            tk.Label(
                frame,
                text="Balanced reactions will appear here after your first calculation.",
                bg=theme.BG,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 9),
                anchor="w",
                pady=8,
            ).pack(fill="x")
            return
        for index, item in enumerate(recent):
            equation = str(item.get("equation", ""))
            stamp = str(item.get("time", ""))
            display = self._pretty_equation(equation)
            row = tk.Frame(frame, bg=theme.BG, cursor="hand2")
            row.pack(fill="x")
            row.grid_columnconfigure(0, weight=1)
            label = tk.Label(row, text=display, bg=theme.BG, fg=theme.TEXT, font=(theme.CODE_FONT, 10), anchor="w", pady=7)
            label.grid(row=0, column=0, sticky="ew")
            time_label = tk.Label(row, text=stamp, bg=theme.BG, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 8), anchor="e")
            time_label.grid(row=0, column=1, sticky="e", padx=(16, 0))
            for widget in (row, label, time_label):
                widget.bind("<Button-1>", lambda _event, value=equation: self._load_recent_reaction(value))
            if index < len(recent) - 1:
                tk.Frame(frame, bg=theme.EDGE, height=1).pack(fill="x")

    def _load_recent_reaction(self, equation):
        self.reaction_input_var.set(self._pretty_equation(equation))
        self._update_workbench_result(add_history=False, show_error=False)

    def show_page(self, page_id):
        self._ensure_custom_page_built(page_id)
        result = super().show_page(page_id)
        self._configure_page_layout(page_id)
        page = getattr(self, "pages", {}).get(page_id)
        if page is not None:
            self._refresh_scrollable_page(page, reset_scroll=True)
        if getattr(self, "workspace_page", None) is None:
            self._refresh_navigation_state()
        return result

    def handle_sidebar_action(self, page_id):
        self.show_page(page_id)
        if page_id == "kinetics":
            self.set_output(
                self._with_export_signature(
                    _join_text_parts(
                        self._title_block("Kinetics | Workspace Ready"),
                        self._section_block("Study focus"),
                        "Analyze reaction rates, determine reaction order, compute half-life, and study concentration-time behavior in this workspace.",
                    )
                )
            )

    def build_settings_page(self, parent):
        card = theme.make_card(parent, pady=16)
        card.pack(fill="x", pady=(0, 16))
        theme.section_header(
            card,
            "Workspace data",
            "Calculation history and course-folder settings stay on this computer.",
        ).pack(fill="x", pady=(0, 12))

        history_path = Path.home() / "sherif_chemistry_studio_history.json"
        history_count = len(getattr(self, "history", []))
        for label, value in (
            ("Version", APP_BUILD_LABEL),
            ("Saved calculation history", f"{history_count} item{'s' if history_count != 1 else ''}"),
            ("History file", str(history_path)),
            ("Application mode", "Local desktop chemistry workstation"),
        ):
            row = tk.Frame(card, bg=theme.CARD)
            row.pack(fill="x", pady=3)
            tk.Label(row, text=label, bg=theme.CARD, fg=theme.SUBTEXT, font=(theme.BODY_FONT, 9), anchor="w").pack(side="left")
            tk.Label(row, text=value, bg=theme.CARD, fg=theme.TEXT, font=(theme.BODY_FONT, 9), anchor="e", justify="right", wraplength=460).pack(side="right", fill="x", expand=True, padx=(14, 0))

        course_card = theme.make_card(parent, pady=16)
        course_card.pack(fill="x", pady=(0, 16))
        theme.section_header(
            course_card,
            "Course materials",
            "Choose the folder that contains your subject folders. The app lists and opens files in place; it does not copy them into the project.",
        ).pack(fill="x", pady=(0, 12))
        self.course_directory_var = tk.StringVar(value=str(get_course_directory()))
        course_row = tk.Frame(course_card, bg=theme.CARD)
        course_row.pack(fill="x")
        ttk.Entry(course_row, textvariable=self.course_directory_var, state="readonly").pack(side="left", fill="x", expand=True, padx=(0, 10))
        ttk.Button(course_row, text="Choose folder…", command=self._choose_course_directory).pack(side="left")
        settings_path = tk.Label(
            course_card,
            text=f"Settings file: {get_settings_path()}",
            bg=theme.CARD,
            fg=theme.SUBTEXT,
            font=(theme.BODY_FONT, 8),
            anchor="w",
            justify="left",
            wraplength=800,
        )
        settings_path.pack(fill="x", pady=(8, 0))

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x", pady=(14, 0))
        theme.make_button(actions, "Open Study Center", lambda: self.show_page("study"), variant="secondary", compact=True).pack(side="left")

    def _choose_course_directory(self):
        current = get_course_directory()
        initial = current if current.is_dir() else Path.home()
        selected = filedialog.askdirectory(
            parent=self.root,
            title="Choose your Industrial Chemistry course folder",
            initialdir=str(initial),
            mustexist=True,
        )
        if not selected:
            return
        try:
            saved = set_course_directory(selected)
        except (OSError, ValueError) as error:
            messagebox.showerror("Course folder not saved", str(error), parent=self.root)
            return
        self.course_directory_var.set(str(saved))
        self._refresh_specialty_resources()
        if hasattr(self, "set_output"):
            self.set_output(f"Course materials folder saved locally:\\n{saved}")

    def _refresh_specialty_resources(self):
        for workspace in getattr(self, "_specialty_workspace_instances", {}).values():
            try:
                workspace.refresh_resources()
            except tk.TclError:
                continue

    def prime_inline_page(self, page_id):
        if getattr(self, "workspace_page", None) is not None:
            return
        if page_id not in getattr(self, "pages", {}):
            return
        self._ensure_custom_page_built(page_id)

    def open_workspace(self, page_id, initial_input=None):
        workspace = tk.Toplevel(self.root)
        child_app = SherifChemistryToolkitUltimate(workspace, workspace_page=page_id, initial_input=initial_input)
        if page_id == "kinetics":
            child_app.set_output(
                child_app._with_export_signature(
                    _join_text_parts(
                        child_app._title_block("Kinetics | Workspace Ready"),
                        child_app._section_block("Study focus"),
                        "Analyze reaction rates, determine reaction order, compute half-life, and study concentration-time behavior in a professional kinetics workspace.",
                    )
                )
            )
        return child_app

    def build_overview_page(self, parent):
        super().build_overview_page(parent)
        dashboard_card = theme.make_card(parent, pady=16)
        dashboard_card.pack(fill="x", pady=(0, 16))
        theme.section_header(
            dashboard_card,
            "Recent activity",
            "Shown from the existing local history file. No placeholder activity is generated.",
        ).pack(fill="x", pady=(0, 10))
        recent = list(reversed(getattr(self, "history", [])))[:5]
        if recent:
            for item in recent:
                equation = str(item.get("equation", ""))
                timestamp = str(item.get("time", ""))
                tk.Label(
                    dashboard_card,
                    text=f"{timestamp}  |  {equation}",
                    bg=theme.CARD,
                    fg=theme.TEXT,
                    font=(theme.BODY_FONT, 9),
                    anchor="w",
                    justify="left",
                    wraplength=860,
                ).pack(fill="x", pady=2)
        else:
            tk.Label(
                dashboard_card,
                text="No saved calculations yet. Completed reaction analyses will appear here.",
                bg=theme.CARD,
                fg=theme.SUBTEXT,
                font=(theme.BODY_FONT, 9),
                anchor="w",
            ).pack(fill="x")
        specialty_card = theme.make_card(parent, pady=16)
        specialty_card.pack(fill="x", pady=(0, 16))
        theme.section_header(
            specialty_card,
            "Industrial Chemistry Workspaces",
            "Course focused references and local calculators for the four Level 2 subjects.",
        ).pack(fill="x", pady=(0, 10))
        specialty_actions = tk.Frame(specialty_card, bg=theme.CARD)
        specialty_actions.pack(fill="x")
        for index, (page_id, data) in enumerate(SPECIALTIES.items()):
            theme.make_button(
                specialty_actions,
                data["title"],
                lambda target=page_id: self.show_page(target),
                variant="secondary",
                compact=True,
            ).grid(row=index // 4, column=index % 4, padx=(0, 8), pady=3, sticky="ew")
        for column in range(4):
            specialty_actions.grid_columnconfigure(column, weight=1, uniform="specialties")

        card = theme.make_card(parent, pady=16)
        card.pack(fill="x", pady=(0, 16))
        theme.section_header(
            card,
            "Kinetics Spotlight",
            "Add kinetics analysis to your chemistry workflow without leaving the Sherif Chemistry Studio experience.",
        ).pack(fill="x", pady=(0, 10))
        tk.Label(
            card,
            text="Analyze reaction rates, determine reaction order, compute half-life, and study concentration-time behavior in a professional kinetics workspace.",
            bg=theme.CARD,
            fg=theme.TEXT,
            font=(theme.BODY_FONT, 10),
            wraplength=920,
            justify="left",
        ).pack(anchor="w", pady=(0, 10))

        badge_row = tk.Frame(card, bg=theme.CARD)
        badge_row.pack(fill="x", pady=(0, 10))
        for text, color in (
            ("Rate Law", theme.ACCENT),
            ("Order Detection", theme.SUCCESS),
            ("Half-Life", theme.WARN),
            ("Simulation", theme.TITLE),
        ):
            theme.make_badge(badge_row, text, color=color).pack(side="left", padx=(0, 8))

        actions = tk.Frame(card, bg=theme.CARD)
        actions.pack(fill="x")
        theme.make_button(actions, "Open Kinetics Workspace", lambda: self.handle_sidebar_action("kinetics")).pack(side="left", padx=(0, 8))
        theme.make_button(actions, "Kinetics Guide", self.show_kinetics_guide, variant="secondary", compact=True).pack(side="left")

    def show_kinetics_guide(self):
        self.set_output(
            self._with_export_signature(
                _join_text_parts(self._title_block("Kinetics | Quick Guide"), guide_text())
            )
        )

    def _periodic_detail_lines(self, details):
        return extended_periodic_detail_lines(details)

    def handle_periodic_search(self):
        query = self.periodic_search_entry.get().strip()
        if is_cyanide_query(query):
            lines = cyanide_detail_lines()
            if hasattr(self, "periodic_detail_var"):
                self.periodic_detail_var.set("\n".join(lines))
            self.set_output(
                self._with_export_signature(
                    _join_text_parts(
                        self._title_block("Periodic Table | Cyanide Note"),
                        lines,
                    )
                )
            )
            self.console_status_var.set("Loaded cyanide safety note: CN-")
            return
        return super().handle_periodic_search()


_legacy.SherifChemistryToolkitUltimate = SherifChemistryToolkitUltimate
_legacy.PAGE_META = SherifChemistryToolkitUltimate.PAGE_META


def launch_app():
    root = tk.Tk()
    root.withdraw()
    app = SherifChemistryToolkitUltimate(root)
    try:
        app.prime_inline_page("organic")
        root.update_idletasks()
    except tk.TclError:
        pass
    root.deiconify()
    _safe_zoom_when_visible(root)
    root.mainloop()


__all__ = ["SherifChemistryToolkitUltimate", "launch_app"]
