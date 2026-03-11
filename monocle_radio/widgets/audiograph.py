"""Animated spectrum visualization — ambient, minimal."""

import math

from rich.text import Text
from textual.reactive import reactive
from textual.widget import Widget

BAR_CHARS = "▁▂▃▄▅▆▇█"


class Audiograph(Widget):
    """8-bar ambient spectrum. Subtle motion when playing, flat when paused."""

    DEFAULT_CSS = """
    Audiograph {
        height: 1;
        width: auto;
    }
    """

    playing = reactive(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._frame = 0

    def on_mount(self) -> None:
        self.auto_refresh = 1 / 6  # 6 fps — relaxed, organic

    def render(self) -> Text:
        self._frame += 1
        bars = 8
        text = Text()

        for i in range(bars):
            if not self.playing:
                text.append("▁", style="#1A1A1A")
                continue

            # sine wave + jitter for organic motion
            phase = self._frame * 0.25 + i * 0.6
            height = (math.sin(phase) + 1) / 2
            jitter = math.sin(self._frame * 0.5 + i * 1.7) * 0.2
            height = max(0.0, min(1.0, height + jitter))
            idx = int(height * (len(BAR_CHARS) - 1))

            # monochrome — warm grays, no gold
            if idx >= 5:
                color = "#6A6A6A"
            elif idx >= 3:
                color = "#4A4A4A"
            else:
                color = "#2A2A2A"

            text.append(BAR_CHARS[idx], style=color)

        return text
