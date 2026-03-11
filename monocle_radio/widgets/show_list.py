"""Show browser panel — ListView of Monocle Radio shows."""

from __future__ import annotations

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Label, ListItem, ListView, Static

from ..shows import Show, all_shows


class ShowItem(ListItem):
    """A single show row — name + description."""

    DEFAULT_CSS = """
    ShowItem {
        height: 2;
        padding: 0 2;
    }
    ShowItem:hover {
        background: #141414;
    }
    ShowItem Label.show-name {
        width: 100%;
        height: 1;
    }
    ShowItem Label.show-desc {
        width: 100%;
        height: 1;
    }
    """

    def __init__(self, show: Show, **kwargs):
        super().__init__(**kwargs)
        self.show = show

    def compose(self) -> ComposeResult:
        name_text = Text()
        name_text.append(self.show.name, style="#E8E8E8")
        if self.show.is_live:
            name_text.append("  ●", style="#FF3B30")
        yield Label(name_text, classes="show-name")
        yield Label(
            Text("  " + self.show.description, style="#555555"),
            classes="show-desc",
        )


class ShowList(Widget, can_focus=False):
    """Left panel: browsable list of all shows."""

    DEFAULT_CSS = """
    ShowList {
        width: 36;
        padding: 0;
    }
    ShowList #sl-label {
        height: 1;
        padding: 0 3;
        color: #555555;
    }
    ShowList:focus-within #sl-label {
        color: #FFC500;
    }
    ShowList ListView {
        height: 1fr;
        background: transparent;
    }
    ShowList ListView:focus {
        background: transparent;
    }
    ShowList ListView > ListItem.--highlight {
        background: #1A1A1A;
    }
    """

    now_playing = reactive("")

    class ShowSelected(Message):
        def __init__(self, show: Show) -> None:
            self.show = show
            super().__init__()

    def compose(self) -> ComposeResult:
        yield Static("SHOWS", id="sl-label")
        shows = all_shows()
        lv = ListView(
            *[ShowItem(show, id=f"show-{i}") for i, show in enumerate(shows)],
            id="show-listview",
        )
        yield lv

    @on(ListView.Selected, "#show-listview")
    def _on_selected(self, event: ListView.Selected) -> None:
        if isinstance(event.item, ShowItem):
            self.post_message(self.ShowSelected(event.item.show))

    def watch_now_playing(self, title: str) -> None:
        try:
            for item in self.query(ShowItem):
                name_label = item.query_one("Label.show-name")
                name_text = Text()
                is_playing = title and title.startswith(item.show.name)
                if is_playing:
                    name_text.append("● ", style="#FFC500")
                    name_text.append(item.show.name, style="#FFC500")
                else:
                    name_text.append("  ", style="")
                    name_text.append(item.show.name, style="#E8E8E8")
                    if item.show.is_live:
                        name_text.append("  ●", style="#FF3B30")
                name_label.update(name_text)
        except Exception:
            pass
