"""Cover art widget — fetches and renders album art in the terminal."""

from __future__ import annotations

from io import BytesIO
from typing import Optional

from rich.text import Text
from textual import work
from textual.reactive import reactive
from textual.widget import Widget

# image cache: url -> rendered Text
_cache: dict[str, Text] = {}


class CoverArt(Widget):
    """Displays cover art from a URL using Unicode half-block characters."""

    DEFAULT_CSS = """
    CoverArt {
        width: 42;
        height: 20;
        margin-right: 2;
    }
    """

    url = reactive("", layout=True)

    def watch_url(self, new_url: str) -> None:
        if not new_url:
            return
        if new_url in _cache:
            self.refresh()
            return
        self._fetch_art(new_url)

    @work(thread=True, exclusive=True)
    def _fetch_art(self, url: str) -> None:
        """Fetch image and render as half-block characters in a background thread."""
        try:
            import httpx
            from PIL import Image

            resp = httpx.get(url, timeout=5, follow_redirects=True)
            img = Image.open(BytesIO(resp.content)).convert("RGB")

            # render at 24 cols x 12 rows (each row = 2 pixel rows via half-block)
            width, height = 24, 12
            pixel_w, pixel_h = width, height * 2
            img = img.resize((pixel_w, pixel_h), Image.LANCZOS)

            text = _render_half_blocks(img, pixel_w, pixel_h)
            _cache[url] = text
            self.app.call_from_thread(self.refresh)
        except Exception:
            pass  # silently fail — cover art is decorative

    def render(self) -> Text:
        if self.url and self.url in _cache:
            return _cache[self.url]
        return Text("")


def _render_half_blocks(img, width: int, height: int) -> Text:
    """Convert a PIL Image to Rich Text using Unicode half-block characters.
    Each terminal cell shows 2 vertical pixels using ▀ (fg=top, bg=bottom)."""
    from rich.style import Style
    from rich.color import Color

    text = Text()
    pixels = img.load()

    for y in range(0, height, 2):
        for x in range(width):
            tr, tg, tb = pixels[x, y]
            # bottom pixel (may not exist if height is odd)
            if y + 1 < height:
                br, bg, bb = pixels[x, y + 1]
            else:
                br, bg, bb = 0, 0, 0

            style = Style(
                color=Color.from_rgb(tr, tg, tb),
                bgcolor=Color.from_rgb(br, bg, bb),
            )
            text.append("▀", style=style)

        if y + 2 < height:
            text.append("\n")

    return text
