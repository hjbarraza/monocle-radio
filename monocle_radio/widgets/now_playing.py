"""Now Playing card — playback status, metadata, cover art, progress."""

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Static

from .audiograph import Audiograph
from .cover_art import CoverArt


class NowPlayingCard(Widget):
    """Compact now-playing display with cover art."""

    DEFAULT_CSS = """
    NowPlayingCard {
        height: auto;
        max-height: 22;
        padding: 0 2 1 2;
        border-bottom: solid #1A1A1A;
    }
    NowPlayingCard.hidden {
        display: none;
    }
    NowPlayingCard #np-layout {
        height: auto;
    }
    NowPlayingCard #np-info {
        height: auto;
        width: 1fr;
    }
    NowPlayingCard #np-controls {
        height: auto;
        width: 18;
        padding-left: 2;
    }
    NowPlayingCard #np-title {
        height: 1;
    }
    NowPlayingCard #np-subtitle {
        height: 1;
    }
    NowPlayingCard #np-metadata {
        height: 1;
    }
    NowPlayingCard #np-progress {
        height: 1;
    }
    NowPlayingCard #np-volume {
        height: 1;
    }
    """

    # reactive state
    playing = reactive(False)
    is_live = reactive(False)
    show_name = reactive("")
    show_description = reactive("")
    episode_title = reactive("")
    episode_number = reactive("")
    episode_date = reactive("")
    media_title = reactive("")
    volume = reactive(75)
    position = reactive(0.0)
    duration = reactive(0.0)
    cover_url = reactive("")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._vol_timer = None

    def compose(self) -> ComposeResult:
        with Horizontal(id="np-layout"):
            yield CoverArt(id="np-cover")
            with Vertical(id="np-info"):
                yield Static(id="np-title")
                yield Static(id="np-subtitle")
                yield Static(id="np-metadata")
                yield Static(id="np-progress")
            with Vertical(id="np-controls"):
                yield Audiograph(id="np-audiograph")
                yield Static(id="np-volume")

    def watch_cover_url(self, url: str) -> None:
        try:
            self.query_one("#np-cover", CoverArt).url = url
        except Exception:
            pass

    def watch_playing(self, playing: bool) -> None:
        self._update_title()
        try:
            self.query_one("#np-audiograph", Audiograph).playing = playing
        except Exception:
            pass

    def watch_is_live(self, _: bool) -> None:
        self._update_title()

    def watch_show_name(self, name: str) -> None:
        self._update_title()
        if name:
            self.remove_class("hidden")
        else:
            self.add_class("hidden")

    def watch_episode_title(self, title: str) -> None:
        self._update_subtitle()

    def watch_episode_number(self, _: str) -> None:
        self._update_subtitle()

    def watch_episode_date(self, _: str) -> None:
        self._update_subtitle()

    def _update_subtitle(self) -> None:
        """Render episode title with number/date, or show description for live."""
        try:
            widget = self.query_one("#np-subtitle", Static)
            if self.episode_title:
                text = Text()
                # episode number prefix
                if self.episode_number:
                    text.append(f"#{self.episode_number} ", style="#555555")
                text.append(self.episode_title, style="#999999")
                # date suffix
                if self.episode_date:
                    text.append(f"  {self.episode_date}", style="#3A3A3A")
                widget.update(text)
            elif self.show_description:
                widget.update(Text(self.show_description, style="#555555"))
            else:
                widget.update("")
        except Exception:
            pass

    def watch_show_description(self, _: str) -> None:
        self._update_subtitle()

    def watch_media_title(self, title: str) -> None:
        try:
            widget = self.query_one("#np-metadata", Static)
            if title and title != self.show_name and title != self.episode_title:
                widget.update(Text(f'"{title}"', style="italic #666666"))
            else:
                widget.update("")
        except Exception:
            pass

    def watch_volume(self, vol: int) -> None:
        """Show volume prominently on change, dim after 2s."""
        try:
            self._show_volume(vol, highlight=True)
            # cancel previous timer
            if self._vol_timer:
                self._vol_timer.stop()
            self._vol_timer = self.set_timer(2.0, self._dim_volume)
        except Exception:
            pass

    def watch_position(self, _: float) -> None:
        self._update_progress()

    def watch_duration(self, _: float) -> None:
        self._update_progress()

    def _update_title(self) -> None:
        """Render status dot + show name as a single line."""
        try:
            text = Text()
            if self.playing:
                if self.is_live:
                    text.append("● ", style="#FF3B30")
                else:
                    text.append("● ", style="#30D158")
            else:
                text.append("○ ", style="#555555")
            text.append(self.show_name, style="bold #E8E8E8")
            self.query_one("#np-title", Static).update(text)
        except Exception:
            pass

    def _update_progress(self) -> None:
        try:
            widget = self.query_one("#np-progress", Static)
            if self.is_live or self.duration <= 0:
                widget.update("")
                return
            pct = max(0.0, min(1.0, self.position / self.duration))
            total = 30
            filled = int(pct * total)
            empty = total - filled
            text = Text()
            text.append(_format_time(self.position), style="#888888")
            text.append(" ")
            text.append("━" * filled, style="#FFC500")
            text.append("━" * empty, style="#2A2A2A")
            text.append(" ")
            text.append(_format_time(self.duration), style="#555555")
            widget.update(text)
        except Exception:
            pass

    def _show_volume(self, vol: int, highlight: bool = False) -> None:
        color = "#FFC500" if highlight else "#555555"
        try:
            self.query_one("#np-volume", Static).update(
                Text(f"♪ {vol}%", style=color)
            )
        except Exception:
            pass

    def _dim_volume(self) -> None:
        self._show_volume(self.volume, highlight=False)


def _format_time(secs: float) -> str:
    m, s = divmod(int(secs), 60)
    return f"{m:02d}:{s:02d}"
