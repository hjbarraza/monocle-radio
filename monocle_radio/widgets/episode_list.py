"""Episode browser panel — ListView of episodes for a selected show."""

from __future__ import annotations

from rich.text import Text
from textual import on, work
from textual.app import ComposeResult
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, ListItem, ListView, Static

from ..shows import Episode, Show, fetch_episodes


class EpisodeItem(ListItem):
    """A single episode row."""

    DEFAULT_CSS = """
    EpisodeItem {
        height: auto;
        padding: 0 2;
    }
    EpisodeItem:hover {
        background: #141414;
    }
    """

    def __init__(self, episode: Episode, index: int = 0, **kwargs):
        super().__init__(**kwargs)
        self.episode = episode
        self.index = index

    def compose(self) -> ComposeResult:
        # line 1: number + title
        text = Text(overflow="ellipsis", no_wrap=True)
        num = self.episode.number or f"{self.index + 1}"
        text.append(f"{num:>3s} ", style="#4A4A4A")
        text.append(self.episode.title, style="#E0E0E0")
        yield Label(text, classes="ep-title")
        # line 2: date (if available)
        if self.episode.date:
            meta = Text(overflow="ellipsis", no_wrap=True)
            meta.append("    ", style="")  # indent to align with title
            meta.append(self.episode.date, style="#3A3A3A")
            yield Label(meta, classes="ep-meta")


class EpisodeList(Widget, can_focus=False):
    """Right panel: episodes for the selected show."""

    DEFAULT_CSS = """
    EpisodeList {
        width: 1fr;
        border-left: solid #1A1A1A;
        padding: 0;
    }
    EpisodeList #el-label {
        height: 1;
        padding: 0 3;
        color: #555555;
    }
    EpisodeList:focus-within #el-label {
        color: #FFC500;
    }
    EpisodeList ListView {
        height: 1fr;
        background: transparent;
    }
    EpisodeList ListView:focus {
        background: transparent;
    }
    EpisodeList ListView > ListItem.--highlight {
        background: #1A1A1A;
    }
    EpisodeList #ep-placeholder {
        padding: 2 3;
        color: #444444;
    }
    EpisodeList #ep-loading {
        padding: 1 3;
        color: #777777;
    }
    """

    now_playing = reactive("")

    class EpisodeSelected(Message):
        def __init__(self, episode: Episode, show: Show) -> None:
            self.episode = episode
            self.show = show
            super().__init__()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._current_show: Show | None = None

    def compose(self) -> ComposeResult:
        yield Static("EPISODES", id="el-label")
        yield Static("Select a show", id="ep-placeholder")

    def _clear_content(self) -> None:
        """Remove all children except the label."""
        for child in list(self.children):
            if child.id != "el-label":
                child.remove()

    def load_show(self, show: Show) -> None:
        self._current_show = show
        self._clear_content()
        self.mount(Static("Loading...", id="ep-loading"))
        self._fetch(show)

    @work(exclusive=True, thread=True)
    def _fetch(self, show: Show) -> None:
        try:
            episodes = fetch_episodes(show.slug)
            self.app.call_from_thread(self._populate, show, episodes)
        except Exception as e:
            self.app.call_from_thread(self._show_error, str(e))

    def _populate(self, show: Show, episodes: list[Episode]) -> None:
        self._clear_content()

        if not episodes:
            self.mount(Static("No episodes found", id="ep-placeholder"))
            return

        # update label to show context
        try:
            label = self.query_one("#el-label", Static)
            t = Text()
            t.append("EPISODES", style="#555555")
            t.append(f" · {show.name}", style="#444444")
            label.update(t)
        except Exception:
            pass

        items = [EpisodeItem(ep, index=i, id=f"ep-{i}") for i, ep in enumerate(episodes)]
        lv = ListView(*items, id="ep-listview")
        self.mount(lv)
        lv.focus()

    def _show_error(self, error: str) -> None:
        self._clear_content()
        self.mount(Static(f"Error: {error}", id="ep-placeholder"))

    @on(ListView.Selected, "#ep-listview")
    def _on_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, EpisodeItem) and self._current_show:
            self.post_message(self.EpisodeSelected(event.item.episode, self._current_show))

    def watch_now_playing(self, title: str) -> None:
        try:
            for item in self.query(EpisodeItem):
                label = item.query_one("Label.ep-title")
                text = Text(overflow="ellipsis", no_wrap=True)
                is_playing = title and item.episode.title in title
                num = item.episode.number or f"{item.index + 1}"
                if is_playing:
                    text.append(f"{'●':>3s} ", style="#FFC500")
                    text.append(item.episode.title, style="#FFC500")
                else:
                    text.append(f"{num:>3s} ", style="#4A4A4A")
                    text.append(item.episode.title, style="#E0E0E0")
                label.update(text)
        except Exception:
            pass
