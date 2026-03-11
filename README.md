# Monocle Radio

Terminal radio player for [Monocle 24](https://monocle.com/radio/) — live stream and on-demand episodes in your terminal.

![monocle-radio](screenshot.png)

```
┌──────────────────────────────────────────────────────────┐
│ MONOCLE  RADIO                                 14:32 GMT │
│                                                          │
│ ● The Globalist                                  ▃▅▇▅▂▄▆│
│   #412 The state of global trade  11 Mar 2025    ♪ 75%   │
│   "Interview with..."                                    │
│   03:42 ━━━━━━━━━━━━━━━━░░░░░░░░░░░░░░ 28:15             │
│                                                          │
│ SHOWS                    │ EPISODES · The Globalist      │
│ ● The Globalist          │   1 The state of global trade │
│   The Briefing           │     11 Mar 2025               │
│   The Monocle Daily      │   2 Europe's new economy      │
│   The Urbanist           │     10 Mar 2025               │
│   The Entrepreneurs      │   3 Pacific trade routes      │
│   Monocle on Design      │     07 Mar 2025               │
│                          │                               │
│ Space Play/Pause  +/= Vol +  - Vol -  Tab Switch  q Quit │
└──────────────────────────────────────────────────────────┘
```

## Install

Requires Python 3.10+ and [mpv](https://mpv.io/).

```sh
# macOS
brew install mpv

# Linux
sudo apt install libmpv-dev
```

```sh
pip install -e .
```

## Run

```sh
monocle-radio
```

## Controls

| Key | Action |
|-----|--------|
| `Space` | Play / Pause |
| `+` or `=` | Volume up |
| `-` | Volume down |
| `Enter` | Select show or episode |
| `Tab` | Switch panel (Shows / Episodes) |
| `Left` | Focus shows panel |
| `Right` | Focus episodes panel |
| `Up` / `Down` | Navigate list |
| `q` | Quit |

## Features

- **Live stream** — Monocle 24 auto-plays on launch
- **25 shows** — full catalog with cover art
- **On-demand episodes** — scraped from monocle.com with title, number, and date
- **Cover art** — half-block Unicode rendering in terminal
- **Audiograph** — ambient spectrum visualization
- **Progress bar** — elapsed / total for on-demand episodes
- **Volume indicator** — flashes gold on change, dims after 2s

## Structure

```
monocle_radio/
├── __main__.py          # entry point
├── app.py               # Textual app, keybindings, playback control
├── player.py            # mpv wrapper (libmpv ctypes)
├── shows.py             # show catalog + episode scraper
└── widgets/
    ├── audiograph.py    # spectrum visualization
    ├── cover_art.py     # half-block image rendering
    ├── episode_list.py  # right panel — episode browser
    ├── now_playing.py   # now playing card
    └── show_list.py     # left panel — show browser
```

## Dependencies

- [Textual](https://github.com/Textualize/textual) — TUI framework
- [python-mpv](https://github.com/jaseg/python-mpv) — libmpv bindings
- [httpx](https://github.com/encode/httpx) — HTTP client
- [BeautifulSoup](https://www.crummy.com/software/BeautifulSoup/) — HTML scraping
- [Pillow](https://python-pillow.org/) — image processing for cover art
