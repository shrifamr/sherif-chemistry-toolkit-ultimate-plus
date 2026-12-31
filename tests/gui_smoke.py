"""Hidden-window Tkinter smoke test for core page construction/navigation."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import time
import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sherif_chemistry_toolkit.main_window import APP_DISPLAY_NAME, SherifChemistryToolkitUltimate


class HiddenSmokeWindow(SherifChemistryToolkitUltimate):
    """Keep the test window withdrawn while exercising actual Tk widgets."""

    def _present_window(self):
        try:
            super()._present_window()
        finally:
            self.root.withdraw()


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="sherif-toolkit-gui-smoke-") as temporary:
        app_data = Path(temporary) / "appdata"
        course_root = Path(temporary) / "empty-course-folder"
        course_root.mkdir()
        os.environ["LOCALAPPDATA"] = str(app_data)
        settings_file = app_data / "SherifChemistryToolkitUltimatePlus" / "settings.json"
        settings_file.parent.mkdir(parents=True)
        settings_file.write_text(
            json.dumps({"schema_version": 1, "course_directory": str(course_root)}),
            encoding="utf-8",
        )

        root = tk.Tk()
        root.withdraw()
        app = HiddenSmokeWindow(root)
        try:
            time.sleep(0.2)
            root.update_idletasks()
            root.update()
            if root.title() != APP_DISPLAY_NAME:
                raise AssertionError(f"Unexpected window title: {root.title()!r}")

            pages = ("overview", "organic", "analytical", "petroleum", "thermodynamics", "kinetics", "settings")
            for page_id in pages:
                app.show_page(page_id)
                root.update_idletasks()
                root.update()
                if app.current_page != page_id:
                    raise AssertionError(f"Navigation did not select {page_id!r}.")
                if page_id not in app.pages:
                    raise AssertionError(f"Page {page_id!r} was not constructed.")
            print(f"GUI smoke passed: {', '.join(pages)}; title={root.title()}")
        finally:
            root.destroy()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
