"""Show catalog and episode scraper for Monocle Radio."""

import re
from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup

# Monocle 24 live AAC stream
LIVE_STREAM_URL = "https://playerservices.streamtheworld.com/api/livestream-redirect/MONOCLE_24AAC.aac"

# Cover art base URL
COVER_BASE = "https://monocle.com/wp-content/uploads/"


@dataclass
class Show:
    name: str
    slug: str
    description: str
    cover_url: str
    is_live: bool = False


@dataclass
class Episode:
    title: str
    audio_url: str = ""
    number: str = ""
    date: str = ""
    description: str = ""


def all_shows() -> list[Show]:
    """Full catalog: live stream + 24 on-demand shows."""
    return [
        Show("Monocle 24 (Live)", "", "24/7 live radio", COVER_BASE + "2025/01/monocle_logo_radio_large_final-6426fda5b7c82.jpg", is_live=True),
        Show("The Globalist", "the-globalist", "Essential weekday news show", COVER_BASE + "2025/02/THE-GLOBALIST_822_616.png"),
        Show("The Briefing", "the-briefing", "Fast-paced news on tech, aviation, retail & media", COVER_BASE + "2025/02/THE-BRIEFING_822_616.png"),
        Show("The Monocle Daily", "the-monocle-daily", "Weekday global news and analysis", COVER_BASE + "2025/02/THE-MONOCLE-DAILY_822_616.png"),
        Show("The Urbanist", "the-urbanist", "Guide to making better cities", COVER_BASE + "2025/02/THE-URBANIST_822_616.png"),
        Show("The Entrepreneurs", "the-entrepreneurs", "Deep dive into global business", COVER_BASE + "2025/02/THE-ENTREPRENEURS_822_616.png"),
        Show("Monocle on Design", "monocle-on-design", "Furniture, craft and architecture", COVER_BASE + "2025/02/MONOCLE-ON-DESIGN_822_616.png"),
        Show("Monocle on Culture", "monocle-on-culture", "Art, film, books and media", COVER_BASE + "2025/02/MONOCLE-ON-CULTURE_822_616.png"),
        Show("Monocle on Fashion", "monocle-on-fashion", "Interviews and breaking fashion news", COVER_BASE + "2025/03/MONOCLE-ON-FASHION_822_616.png"),
        Show("Monocle on Saturday", "monocle-on-saturday", "Stories, global news and culture", COVER_BASE + "2025/02/MONOCLE-ON-SATURDAY_822_616.png"),
        Show("Monocle on Sunday", "monocle-on-sunday", "Live from Zurich on global affairs", COVER_BASE + "2025/02/MONOCLE-ON-SUNDAY_822_616.png"),
        Show("The Menu", "the-menu", "Top chefs, food innovators and producers", COVER_BASE + "2025/02/THE-MENU_822_616.png"),
        Show("The Foreign Desk", "the-foreign-desk", "Global affairs and geopolitical analysis", COVER_BASE + "2025/02/THE-FOREIGN-DESK_822_616.png"),
        Show("The Big Interview", "the-big-interview", "In-depth conversations with global leaders", COVER_BASE + "2025/02/THE-BIG-INTERVIEW_822_616.png"),
        Show("The Chiefs", "the-chiefs", "CEO interviews on navigating challenges", COVER_BASE + "2025/02/THE-CHIEFS_822_616.png"),
        Show("The Bulletin with UBS", "the-bulletin-with-ubs", "Global finance and economic trends", COVER_BASE + "2025/02/THE-BULLETIN_822_616.png"),
        Show("Meet the Writers", "meet-the-writers", "Conversations with authors", COVER_BASE + "2025/02/MEET-THE-WRITERS_822_616.png"),
        Show("The Stack", "the-stack", "For print and publishing enthusiasts", COVER_BASE + "2025/02/THE-STACK_822_616.png"),
        Show("The Global Countdown", "the-global-countdown", "Global music charts", COVER_BASE + "2025/02/THE-GLOBAL-COUNTDOWN_822_616.png"),
        Show("The Monocle Weekly", "the-monocle-weekly", "Authors, artists and business leaders", COVER_BASE + "2025/02/THE-MONOCLE-WEEKLY_822_616.png"),
        Show("Konfekt Korner", "konfekt-korner", "Fashion, craft, food and travel", COVER_BASE + "2025/02/KONFEKT-KORNER_822_616.png"),
        Show("Pullman Voices", "pullman-voices", "Cultural pioneers and creative minds", COVER_BASE + "2025/04/PULLMAN_TILE_822_616.jpg"),
        Show("The Concierge", "the-concierge", "Travel tips and destination insights", COVER_BASE + "2025/03/THE-CONCIERGE_822_616.png"),
        Show("The Curator", "the-curator", "Weekly highlights from Monocle Radio", COVER_BASE + "2025/02/THE-CURATOR_822_616.png"),
        Show("Monocle In Milan", "monocle-in-milan", "Live coverage from Milan", COVER_BASE + "2026/02/Monocle-In-Milan.jpg"),
    ]


def fetch_episodes(slug: str) -> list[Episode]:
    """Scrape episode titles and Omny.fm MP3 URLs from the show page."""
    url = f"https://monocle.com/radio/shows/{slug}/"
    resp = httpx.get(url, timeout=10, follow_redirects=True)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    episodes = []

    # find all episode cards — each has a title, optional date/number, and audio link
    # audio URLs: Omny.fm MP3 pattern
    audio_urls = re.findall(r'https://traffic\.omny\.fm/d/clips/[^"\'\s]+/audio\.mp3', resp.text)

    # episode titles from h3.episode-title or similar headings
    title_els = soup.select("h3.episode-title a, h3 a[href*='episode'], h3 a[href*='/radio/shows/']")

    # fallback: any heading links near episode content
    if not title_els:
        title_els = soup.select("h2 a, h3 a, h4 a")
        # filter to only those that look like episode links
        title_els = [el for el in title_els if el.get_text(strip=True) and "/radio/shows/" in (el.get("href", ""))]

    # episode metadata (number + date)
    date_els = soup.select(".episode-date, .episode-meta .episode-date")
    num_els = soup.select(".episode-number, .episode-meta .episode-number")
    desc_els = soup.select(".episode-description, p.episode-description")

    # build episode list matching by index
    for i, audio_url in enumerate(audio_urls):
        title = f"Episode {i + 1}"
        if i < len(title_els):
            title = title_els[i].get_text(strip=True)

        ep = Episode(title=title, audio_url=audio_url)

        if i < len(num_els):
            ep.number = num_els[i].get_text(strip=True)
        if i < len(date_els):
            ep.date = date_els[i].get_text(strip=True)
        if i < len(desc_els):
            ep.description = desc_els[i].get_text(strip=True)

        episodes.append(ep)

    # if titles found but no audio, still list them
    if not episodes and title_els:
        for i, el in enumerate(title_els):
            ep = Episode(title=el.get_text(strip=True))
            if i < len(num_els):
                ep.number = num_els[i].get_text(strip=True)
            if i < len(date_els):
                ep.date = date_els[i].get_text(strip=True)
            if i < len(desc_els):
                ep.description = desc_els[i].get_text(strip=True)
            episodes.append(ep)

    return episodes
