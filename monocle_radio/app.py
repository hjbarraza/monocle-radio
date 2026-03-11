"""Monocle Radio — main Textual application."""

from datetime import datetime, timezone

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.widgets import Footer, Static

from .player import MpvPlayer
from .shows import LIVE_STREAM_URL, all_shows
from .widgets.episode_list import EpisodeList
from .widgets.now_playing import NowPlayingCard
from .widgets.show_list import ShowList


class MonocleApp(App):
    """Terminal radio player for Monocle 24."""

    TITLE = "Monocle Radio"

    CSS = """
    Screen {
        background: #0C0C0C;
    }

    #header {
        dock: top;
        height: 1;
        padding: 0 2;
        background: #0C0C0C;
    }

    #browser {
        height: 1fr;
    }

    Footer {
        background: #0C0C0C;
        color: #3A3A3A;
    }
    Footer > .footer--highlight {
        background: #1A1A1A;
    }
    Footer > .footer--key {
        color: #5A5A5A;
        background: #1A1A1A;
    }
    Footer > .footer--highlight-key {
        color: #FFC500;
        background: #1A1A1A;
    }
    """

    BINDINGS = [
        Binding("space", "toggle_play", "Play/Pause", show=True),
        Binding("+,=", "volume_up", "Vol +", show=True),
        Binding("-", "volume_down", "Vol -", show=True),
        Binding("q", "quit_app", "Quit", show=True),
        Binding("tab", "switch_panel", "Switch", show=True),
        Binding("left", "focus_shows", show=False),
        Binding("right", "focus_episodes", show=False),
    ]

    def __init__(self):
        super().__init__()
        self.player = MpvPlayer()
        self._mpv_available = True
        self._current_show_name = ""

    def compose(self) -> ComposeResult:
        yield Static(id="header")
        yield NowPlayingCard(id="now-playing")
        with Horizontal(id="browser"):
            yield ShowList(id="show-list")
            yield EpisodeList(id="episode-list")
        yield Footer()

    def on_mount(self) -> None:
        self._update_header()
        self.set_interval(2.0, self._update_header)
        # hide now-playing card initially
        self.query_one("#now-playing", NowPlayingCard).add_class("hidden")

        if not MpvPlayer.is_available():
            self._mpv_available = False
            self._show_mpv_error()
            return

        # mpv callbacks — call_from_thread for thread safety
        self.player.set_callbacks(
            on_metadata=lambda t: self.call_from_thread(self._on_metadata, t),
            on_position=lambda p: self.call_from_thread(self._on_position, p),
            on_duration=lambda d: self.call_from_thread(self._on_duration, d),
            on_end=lambda: self.call_from_thread(self._on_playback_end),
        )

        # auto-play live stream
        shows = all_shows()
        self._play(shows[0])

        try:
            self.query_one("#show-list ListView").focus()
        except Exception:
            pass

    def _update_header(self) -> None:
        now = datetime.now(timezone.utc)
        header = Text()
        header.append("MONOCLE", style="bold #FFC500")
        header.append("  ")
        header.append("RADIO", style="bold #5A5A5A")
        # right-pad to push clock to the right — use a simple approach
        header.append("  ")
        header.append(now.strftime("%H:%M"), style="#3A3A3A")
        header.append(" GMT", style="#2A2A2A")
        try:
            self.query_one("#header", Static).update(header)
        except Exception:
            pass

    def _show_mpv_error(self) -> None:
        np = self.query_one("#now-playing", NowPlayingCard)
        np.remove_class("hidden")
        np.show_name = "mpv not found"
        np.media_title = "Install: brew install mpv (macOS) / apt install libmpv-dev (Linux)"

    # ─── Playback ──────────────────────────────────────

    def _play(self, show, episode=None):
        """Play live stream or on-demand episode."""
        if episode and not episode.audio_url:
            return
        np = self.query_one("#now-playing", NowPlayingCard)
        np.show_name = show.name
        np.show_description = show.description
        np.episode_title = episode.title if episode else ""
        np.episode_number = episode.number if episode else ""
        np.episode_date = episode.date if episode else ""
        np.is_live = not episode
        np.playing = True
        np.cover_url = show.cover_url
        np.position = 0.0
        np.duration = 0.0
        self.player.play(episode.audio_url if episode else LIVE_STREAM_URL)
        self._current_show_name = show.name
        self._sync_now_playing()

    def _sync_now_playing(self) -> None:
        try:
            np = self.query_one("#now-playing", NowPlayingCard)
            title = np.show_name
            if np.episode_title:
                title = f"{np.show_name} — {np.episode_title}"
            self.query_one("#show-list", ShowList).now_playing = title
            self.query_one("#episode-list", EpisodeList).now_playing = title
        except Exception:
            pass

    # ─── mpv Callbacks ─────────────────────────────────

    def _on_metadata(self, title: str) -> None:
        try:
            self.query_one("#now-playing", NowPlayingCard).media_title = title
        except Exception:
            pass

    def _on_position(self, pos: float) -> None:
        try:
            self.query_one("#now-playing", NowPlayingCard).position = pos
        except Exception:
            pass

    def _on_duration(self, dur: float) -> None:
        try:
            self.query_one("#now-playing", NowPlayingCard).duration = dur
        except Exception:
            pass

    def _on_playback_end(self) -> None:
        try:
            np = self.query_one("#now-playing", NowPlayingCard)
            np.playing = False
            self.player.playing = False
        except Exception:
            pass

    # ─── Message Handlers ──────────────────────────────

    def on_show_list_show_selected(self, event: ShowList.ShowSelected) -> None:
        if event.show.is_live:
            self._play(event.show)
        else:
            ep_list = self.query_one("#episode-list", EpisodeList)
            ep_list.load_show(event.show)
            np = self.query_one("#now-playing", NowPlayingCard)
            if not self.player.playing:
                np.cover_url = event.show.cover_url

    def on_episode_list_episode_selected(self, event: EpisodeList.EpisodeSelected) -> None:
        self._play(event.show, event.episode)

    # ─── Key Actions ───────────────────────────────────

    def action_toggle_play(self) -> None:
        if not self._mpv_available:
            return
        self.player.toggle_pause()
        try:
            self.query_one("#now-playing", NowPlayingCard).playing = self.player.playing
        except Exception:
            pass

    def _adjust_volume(self, delta: int) -> None:
        if not self._mpv_available:
            return
        self.player.set_volume(self.player.volume + delta)
        try:
            self.query_one("#now-playing", NowPlayingCard).volume = self.player.volume
        except Exception:
            pass

    def action_volume_up(self) -> None:
        self._adjust_volume(5)

    def action_volume_down(self) -> None:
        self._adjust_volume(-5)

    def action_quit_app(self) -> None:
        try:
            self.player.terminate()
        except Exception:
            pass
        self.exit()

    def action_switch_panel(self) -> None:
        try:
            show_lv = self.query_one("#show-list ListView")
            if show_lv.has_focus:
                self.action_focus_episodes()
            else:
                self.action_focus_shows()
        except Exception:
            pass

    def action_focus_shows(self) -> None:
        try:
            self.query_one("#show-list ListView").focus()
        except Exception:
            pass

    def action_focus_episodes(self) -> None:
        try:
            self.query("#episode-list ListView").first().focus()
        except Exception:
            pass
