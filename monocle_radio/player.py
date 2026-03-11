"""mpv player wrapper using python-mpv (libmpv ctypes binding)."""

from __future__ import annotations

import time
from typing import Callable, Optional


class MpvPlayer:
    """Controls audio playback via libmpv. Thread-safe — all mpv API calls are safe from any thread."""

    def __init__(self):
        self._player = None
        self._on_metadata: Optional[Callable[[str], None]] = None
        self._on_position: Optional[Callable[[float], None]] = None
        self._on_duration: Optional[Callable[[float], None]] = None
        self._on_end: Optional[Callable[[], None]] = None
        self._shutting_down = False
        self._last_play_time = 0.0
        self._last_pos_time = 0.0
        self.volume = 75
        self.playing = False

    @staticmethod
    def is_available() -> bool:
        """Check if libmpv can be loaded."""
        try:
            import mpv  # noqa: F401
            p = mpv.MPV(video=False, terminal=False)
            p.terminate()
            return True
        except Exception:
            return False

    def _ensure_player(self):
        """Create the mpv instance if not already created."""
        if self._player is not None:
            return
        import mpv
        self._player = mpv.MPV(
            video=False,
            terminal=False,
            input_default_bindings=False,
            input_vo_keyboard=False,
        )
        self._player.volume = self.volume

        @self._player.property_observer("metadata")
        def _on_metadata(_name, value):
            if self._shutting_down:
                return
            if value and self._on_metadata:
                title = value.get("icy-title", "") or value.get("title", "")
                if title:
                    self._on_metadata(title)

        @self._player.property_observer("time-pos")
        def _on_time_pos(_name, value):
            if self._shutting_down:
                return
            if value is not None and self._on_position:
                # throttle to ~1/sec (mpv fires ~20/sec)
                now = time.monotonic()
                if now - self._last_pos_time < 1.0:
                    return
                self._last_pos_time = now
                self._on_position(float(value))

        @self._player.property_observer("duration")
        def _on_duration(_name, value):
            if self._shutting_down:
                return
            if value is not None and self._on_duration:
                self._on_duration(float(value))

        @self._player.event_callback("end-file")
        def _on_end_file(event):
            # no sleeping here — callbacks must return fast or terminate() deadlocks
            if self._shutting_down:
                return
            # ignore end-file events within 2s of starting a new track (mpv fires
            # end-file for the previous track when transitioning)
            if time.monotonic() - self._last_play_time < 2.0:
                return
            try:
                if self._on_end:
                    self.playing = False
                    self._on_end()
            except Exception:
                pass

    def set_callbacks(
        self,
        on_metadata: Optional[Callable[[str], None]] = None,
        on_position: Optional[Callable[[float], None]] = None,
        on_duration: Optional[Callable[[float], None]] = None,
        on_end: Optional[Callable[[], None]] = None,
    ):
        """Set callback functions. These will be called from mpv's internal thread —
        use app.call_from_thread() to safely update UI."""
        self._on_metadata = on_metadata
        self._on_position = on_position
        self._on_duration = on_duration
        self._on_end = on_end

    def play(self, url: str):
        """Load and play a URL (stream or file)."""
        self._ensure_player()
        self._last_play_time = time.monotonic()
        self._player.play(url)
        self.playing = True

    def stop(self):
        """Stop playback."""
        if self._player:
            self._player.command("stop")
        self.playing = False

    def toggle_pause(self):
        """Toggle pause/resume."""
        if self._player:
            self._player.pause = not self._player.pause
            self.playing = not self._player.pause

    def set_volume(self, vol: int):
        """Set volume 0-100."""
        self.volume = max(0, min(100, vol))
        if self._player:
            self._player.volume = self.volume

    def terminate(self):
        """Clean up mpv instance."""
        self._shutting_down = True
        self._on_metadata = None
        self._on_position = None
        self._on_duration = None
        self._on_end = None
        if self._player:
            try:
                self._player.command("stop")
            except Exception:
                pass
            try:
                self._player.terminate()
            except Exception:
                pass
            self._player = None
        self.playing = False
