"""User-scoped settings for local course-material paths."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


APP_DIRECTORY_NAME = "SherifChemistryToolkitUltimatePlus"
DEFAULT_COURSE_DIRECTORY = Path.home() / "Desktop" / "INDUSTRIAL CHEMISTRY" / "Level 2"


def get_app_data_directory() -> Path:
    """Return a per-user writable settings directory without creating it."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / APP_DIRECTORY_NAME
        return Path.home() / "AppData" / "Local" / APP_DIRECTORY_NAME
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else Path.home() / ".config") / APP_DIRECTORY_NAME


def get_settings_path() -> Path:
    return get_app_data_directory() / "settings.json"


def load_settings(settings_file: Path | None = None) -> dict[str, Any]:
    """Read a small JSON settings document; malformed data falls back safely."""
    target = settings_file or get_settings_path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def get_course_directory(settings_file: Path | None = None) -> Path:
    """Return the configured course directory or the conventional Desktop default."""
    value = load_settings(settings_file).get("course_directory")
    if isinstance(value, str) and value.strip():
        return Path(os.path.expandvars(value)).expanduser()
    return DEFAULT_COURSE_DIRECTORY


def set_course_directory(path: str | Path, settings_file: Path | None = None) -> Path:
    """Persist an existing course folder with an atomic same-directory replace."""
    selected = Path(path).expanduser().resolve(strict=True)
    if not selected.is_dir():
        raise ValueError("Choose an existing folder for course materials.")
    target = settings_file or get_settings_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(
        {"schema_version": 1, "course_directory": str(selected)},
        ensure_ascii=False,
        indent=2,
    )
    fd, temporary_name = tempfile.mkstemp(
        prefix=".settings-",
        suffix=".tmp",
        dir=str(target.parent),
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
    return selected


__all__ = [
    "APP_DIRECTORY_NAME",
    "DEFAULT_COURSE_DIRECTORY",
    "get_app_data_directory",
    "get_course_directory",
    "get_settings_path",
    "load_settings",
    "set_course_directory",
]
