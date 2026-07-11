"""Central screen lifecycle control for menu-page transitions."""

from __future__ import annotations

from dataclasses import dataclass

from rich.console import Console


@dataclass
class ScreenController:
    console: Console
    ansi_enabled: bool = True
    clear_count: int = 0

    def begin_screen(self) -> None:
        """Start a menu page and record the clear semantic for tests."""
        self.clear_count += 1
        if self.ansi_enabled:
            self.console.clear()
