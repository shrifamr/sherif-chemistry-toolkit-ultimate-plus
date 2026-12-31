"""Extensible plugin registry so contributors can add custom chemistry calculators."""
from __future__ import annotations

import importlib.util
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable


@dataclass(frozen=True)
class CalculatorPlugin:
    plugin_id: str
    name: str
    category: str
    description: str
    inputs: tuple[tuple[str, str], ...]
    compute: Callable[[dict[str, float]], str]
    assumptions: str = ""
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        if not self.plugin_id.strip():
            raise ValueError("plugin_id cannot be empty.")
        if not self.inputs:
            raise ValueError(f"Plugin '{self.plugin_id}' must declare at least one input.")
        if not callable(self.compute):
            raise ValueError(f"Plugin '{self.plugin_id}' compute must be callable.")


@dataclass
class PluginRegistry:
    _plugins: dict[str, CalculatorPlugin] = field(default_factory=dict)

    def register(self, plugin: CalculatorPlugin) -> None:
        if plugin.plugin_id in self._plugins:
            raise ValueError(f"Duplicate plugin_id: '{plugin.plugin_id}'.")
        self._plugins[plugin.plugin_id] = plugin

    def get(self, plugin_id: str) -> CalculatorPlugin:
        if plugin_id not in self._plugins:
            raise KeyError(f"Unknown plugin: '{plugin_id}'.")
        return self._plugins[plugin_id]

    def list_plugins(self, category: str | None = None) -> list[CalculatorPlugin]:
        items = list(self._plugins.values())
        if category is not None:
            items = [p for p in items if p.category.casefold() == category.casefold()]
        return sorted(items, key=lambda p: (p.category, p.plugin_id))

    def run(self, plugin_id: str, values: dict[str, float]) -> str:
        plugin = self.get(plugin_id)
        required = {key for key, _label in plugin.inputs}
        missing = required - set(values)
        if missing:
            raise ValueError(f"Missing inputs for '{plugin_id}': {', '.join(sorted(missing))}")
        return plugin.compute(values)


def load_plugins_from_directory(directory: Path) -> tuple[PluginRegistry, list[str]]:
    """Discover and load Python plugins exposing a REGISTER_PLUGINS list or tuple.

    Returns (registry, errors) so a single faulty plugin never crashes the app.
    """
    registry = PluginRegistry()
    errors: list[str] = []
    if not directory.is_dir():
        return registry, errors

    for path in sorted(directory.glob("*.py")):
        if path.name.startswith("_"):
            continue
        spec = importlib.util.spec_from_file_location(f"sct_plugin_{path.stem}", path)
        if spec is None or spec.loader is None:
            errors.append(f"{path.name}: could not create import spec")
            continue
        module = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(module)
            plugins = getattr(module, "REGISTER_PLUGINS", ())
            for plugin in plugins:
                registry.register(plugin)
        except Exception as exc:  # noqa: BLE001 — isolate third-party plugin errors
            errors.append(f"{path.name}: {exc}")
    return registry, errors
