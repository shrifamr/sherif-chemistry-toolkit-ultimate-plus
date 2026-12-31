"""Sherif Chemistry Toolkit package with lazy GUI imports so core runs headless."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

__version__ = "1.0.0"

if TYPE_CHECKING:
    from .main_window import SherifChemistryToolkitUltimate, launch_app


def __getattr__(name: str) -> Any:
    if name in {"SherifChemistryToolkitUltimate", "launch_app"}:
        from . import main_window

        return getattr(main_window, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["SherifChemistryToolkitUltimate", "launch_app", "__version__"]
