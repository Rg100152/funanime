"""
funanime - ultra-lightweight, legal anime discovery hub.

Python 3.8+ / Flask. Keyless Jikan v4 upstream with a 15-minute in-memory
TTL cache so the app stays fast and gentle on low-memory Linux machines.

Author : Raj Gautam (Open Source Lover)
Repo   : https://github.com/Rg100152/funanime
License: MIT
"""

from __future__ import annotations

import html
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

JIKAN_BASE = "https://api.jikan.moe/v4"
CACHE_TTL = 900  # seconds (15 minutes)
MAX_RESULTS = 24
MIN_REQUEST_INTERVAL = 0.40  # polite spacing -> stays under Jikan's 3 req/s
MAX_CACHE_ENTRIES = 80

GENRE_IDS: Dict[str, int] = {
    "action": 1,
    "adventure": 2,
    "comedy": 4,
    "fantasy": 10,
    "sci-fi": 24,
    "romance": 22,
}

CATEGORY_ALIASES: Dict[str, str] = {
    "all": "top_airing",
    "top-airing": "top_airing",
    "top airing": "top_airing",
    "movie": "movies",
    "film": "movies",
    "scifi": "sci-fi",
    "science-fiction": "sci-fi",
}

ALLOWED_CATEGORIES = {"top_airing", "movies", *GENRE_IDS.keys()}

# Metadata-only offline catalogue (no video, no hosted artwork). It keeps every
# feature usable when Jikan cannot be reached; posters fall back to the local SVG.
OFFLINE_SEED: List[Dict[str, Any]] = [
    {"mal_id": 52991, "title": "Frieren: Beyond Journey's End", "score": 9.3, "episodes": 28,
     "type": "TV", "status": "Finished Airing", "year": 2023, "studio": "Madhouse",
     "genres": ["Fantasy", "Adventure", "Drama"],
     "synopsis": "After the hero party defeats the Demon King, the elf mage Frieren sets out on a quiet journey to understand the people she once travelled with."},
    {"mal_id": 5114, "title": "Fullmetal Alchemist: Brotherhood", "score": 9.1, "episodes": 64,
     "type": "TV", "status": "Finished Airing", "year": 2009, "studio": "Bones",
     "genres": ["Action", "Adventure", "Fantasy", "Drama"],
     "synopsis": "Two brothers use alchemy in a search for the Philosopher's Stone after a forbidden transmutation costs them their bodies."},
    {"mal_id": 136631, "title": "Cyberpunk: Edgerunners", "score": 8.6, "episodes": 10,
     "type": "TV", "status": "Finished Airing", "year": 2022, "studio": "Trigger",
     "genres": ["Action", "Sci-Fi", "Adventure"],
     "synopsis": "In Night City, a street kid becomes an edgerunner and fights to survive in a world where technology outpaces humanity."},
    {"mal_id": 372058, "title": "Your Name.", "score": 8.9, "episodes": 1,
     "type": "MOVIE", "status": "Finished Airing", "year": 2016, "studio": "CoMix Wave Films",
     "genres": ["Romance", "Fantasy", "Drama"],
     "synopsis": "A teenage boy and girl discover they are swapping bodies across distance and time, and race to remember the name they shared."},
    {"mal_id": 9253, "title": "Steins;Gate", "score": 9.0, "episodes": 24,
     "type": "TV", "status": "Finished Airing", "year": 2011, "studio": "White Fox",
     "genres": ["Sci-Fi", "Thriller", "Drama"],
     "synopsis": "A self-styled mad scientist accidentally invents a way to send messages into the past and must repair the consequences."},
    {"mal_id": 16498, "title": "Attack on Titan", "score": 8.5, "episodes": 75,
     "type": "TV", "status": "Finished Airing", "year": 2013, "studio": "Wit Studio",
     "genres": ["Action", "Drama", "Sci-Fi"],
     "synopsis": "Humanity hides behind enormous walls against giant man-eating Titans until a breach forces a desperate fight for survival."},
    {"mal_id": 32281, "title": "Your Lie in April", "score": 8.7, "episodes": 22,
     "type": "TV", "status": "Finished Airing", "year": 2014, "studio": "A-1 Pictures",
     "genres": ["Romance", "Drama", "Music"],
     "synopsis": "A former piano prodigy finds his way back to music through an unconventional violinist and a season of change."},
    {"mal_id": 30276, "title": "One Punch Man", "score": 8.6, "episodes": 24,
     "type": "TV", "status": "Finished Airing", "year": 2015, "studio": "J.C.Staff",
     "genres": ["Action", "Comedy", "Sci-Fi"],
     "synopsis": "A hero who can defeat any opponent with a single punch searches for a fight that can finally challenge him."},
    {"mal_id": 37510, "title": "Demon Slayer: Mugen Train", "score": 8.7, "episodes": 1,
     "type": "MOVIE", "status": "Finished Airing", "year": 2020, "studio": "ufotable",
     "genres": ["Action", "Fantasy", "Adventure"],
     "synopsis": "Tanjiro and his companions board the Mugen Train, where passengers are vanishing in their sleep."},
    {"mal_id": 21881, "title": "Toradora!", "score": 8.4, "episodes": 25,
     "type": "TV", "status": "Finished Airing", "year": 2008, "studio": "A-1 Pictures",
     "genres": ["Romance", "Comedy", "Drama"],
     "synopsis": "Two classmates with opposing reputations team up to help each other win over the person they like."},
    {"mal_id": 12189, "title": "Hunter x Hunter", "score": 9.0, "episodes": 148,
     "type": "TV", "status": "Finished Airing", "year": 2011, "studio": "Madhouse",
     "genres": ["Action", "Adventure", "Fantasy"],
     "synopsis": "A young boy leaves home to become a Hunter and searches for the father who disappeared on the same path."},
    {"mal_id": 51009, "title": "KonoSuba: God's Blessing on This Wonderful World!", "score": 8.1, "episodes": 10,
     "type": "TV", "status": "Finished Airing", "year": 2016, "studio": "Studio Deen",
     "genres": ["Comedy", "Fantasy", "Adventure"],
     "synopsis": "A useless goddess, a crusader and a wizard drag a reluctant NEET through a chaotic fantasy afterlife."},
    {"mal_id": 39587, "title": "Made in Abyss", "score": 8.6, "episodes": 13,
     "type": "TV", "status": "Finished Airing", "year": 2017, "studio": "Kinema Citrus",
     "genres": ["Adventure", "Fantasy", "Drama"],
     "synopsis": "An orphaned girl and a robot boy descend into a vast, layered abyss that holds the answer to her origins."},
]

# --------------------------------------------------------------------------- #
# Lightweight in-memory cache + polite HTTP client
# --------------------------------------------------------------------------- #

CACHE: Dict[str, Dict[str, Any]] = {}
_cache_lock = threading.Lock()
_http_lock = threading.Lock()
_last_request_at = 0.0

SESSION = requests.Session()
SESSION.headers.update(
    {
        "User-Agent": (
            "funanime/1.0 (+https://github.com/Rg100152/funanime; "
            "open-source, keyless educational project)"
        ),
        "Accept": "application/json",
    }
)


def _normalise_category(raw: str) -> str:
    """Map a UI category slug onto a known category."""
    value = (raw or "top_airing").strip().lower().replace("_", "-")
    value = CATEGORY_ALIASES.get(value, value)
    return value if value in ALLOWED_CATEGORIES else "top_airing"


def _clean(value: Any, limit: Optional[int] = None) -> str:
    """Strip markup/whitespace from upstream text (defensive sanitisation)."""
    if value is None:
        return ""
    text = html.unescape(str(value))
    text = re.sub(r"<[^>]*>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit and len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _throttle() -> None:
    """Keep outbound Jikan requests under the public rate limit."""
    global _last_request_at
    with _http_lock:
        wait = MIN_REQUEST_INTERVAL - (time.monotonic() - _last_request_at)
        if wait > 0:
            time.sleep(wait)
        _last_request_at = time.monotonic()


def _jikan_get(path: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Perform one polite, bounded GET against Jikan v4."""
    _throttle()
    response = SESSION.get(
        f"{JIKAN_BASE}{path}", params=params, timeout=(1.5, 4.0)
    )
    response.raise_for_status()
    return response.json()


def _youtube_id(trailer: Dict[str, Any]) -> str:
    """Extract an 11-char YouTube id from any trailer field."""
    for candidate in (trailer.get("youtube_id"), trailer.get("embed_url"), trailer.get("url")):
        if not candidate:
            continue
        value = str(candidate).strip()
        if re.fullmatch(r"[\w-]{11}", value):
            return value
        match = re.search(r"(?:embed/|v=|youtu\.be/|shorts/)([\w-]{11})", value)
        if match:
            return match.group(1)
    return ""


def _legal_links(title: str, mal_url: str) -> List[Dict[str, str]]:
    """Deep links to licensed platforms / official discovery pages."""
    query = quote(title)
    links = [
        {
            "label": "Crunchyroll",
            "url": f"https://www.crunchyroll.com/search?q={query}",
        },
        {
            "label": "Muse Asia (Official)",
            "url": f"https://www.youtube.com/results?search_query={query}+Muse+Asia",
        },
        {
            "label": "Ani-One Asia (Official)",
            "url": f"https://www.youtube.com/results?search_query={query}+Ani-One+Asia",
        },
    ]
    if mal_url:
        links.append({"label": "MyAnimeList", "url": _clean(mal_url, 300)})
    return links


def _sanitise(item: Dict[str, Any]) -> Dict[str, Any]:
    """Reduce an upstream record to exactly what the UI consumes."""
    title = _clean(item.get("title"), 180)
    trailer = item.get("trailer") or {}
    youtube_id = _youtube_id(trailer)
    images = item.get("images") or {}
    jpg = images.get("jpg") or {}
    aired = item.get("aired") or {}

    genres = [
        _clean(genre.get("name"), 40)
        for genre in (item.get("genres") or [])
        if isinstance(genre, dict) and genre.get("name")
    ][:5]

    studios = [
        _clean(studio.get("name"), 60)
        for studio in (item.get("studios") or [])
        if isinstance(studio, dict) and studio.get("name")
    ][:2]

    year = item.get("year")
    if not year:
        year = str(aired.get("from") or "")[:4] or None

    return {
        "mal_id": item.get("mal_id"),
        "title": title,
        "title_english": _clean(item.get("title_english"), 180),
        "title_japanese": _clean(item.get("title_japanese"), 180),
        "image_url": _clean(jpg.get("large_image_url") or jpg.get("image_url") or item.get("image_url"), 400),
        "score": item.get("score"),
        "episodes": item.get("episodes") or "",
        "type": _clean(item.get("type"), 24),
        "status": _clean(item.get("status"), 60),
        "synopsis": _clean(item.get("synopsis"), 520),
        "year": year,
        "studio": studios[0] if studios else "",
        "genres": genres,
        "trailer_embed_url": (
            f"https://www.youtube-nocookie.com/embed/{youtube_id}" if youtube_id else ""
        ),
        "youtube_id": youtube_id,
        "legal_links": _legal_links(title, _clean(item.get("url"), 300)),
    }


def _offline_items() -> List[Dict[str, Any]]:
    """Build UI-ready records from the bundled metadata-only seed."""
    items: List[Dict[str, Any]] = []
    for seed in OFFLINE_SEED:
        record = dict(seed)
        record["genres"] = [{"name": name} for name in seed.get("genres", [])]
        record["studios"] = [{"name": seed.get("studio", "")}]
        record["images"] = {"jpg": {"large_image_url": ""}}
        record["trailer"] = {}
        record["url"] = ""
        item = _sanitise(record)
        item["offline"] = True
        items.append(item)
    return items


def _offline_results(category: str, query: str) -> List[Dict[str, Any]]:
    """Filter the offline seed using the same category/search semantics."""
    items = _offline_items()
    if query:
        needle = query.lower()
        items = [
            item for item in items
            if needle in item["title"].lower()
            or any(needle in genre.lower() for genre in item["genres"])
        ]
    elif category == "movies":
        items = [item for item in items if item["type"] == "MOVIE"]
    elif category != "top_airing":
        items = [
            item for item in items
            if any(genre.lower() == category for genre in item["genres"])
        ]
    return items[:MAX_RESULTS]


def _cache_get(key: str) -> Optional[List[Dict[str, Any]]]:
    """Return a live cached payload, or None on miss/expiry."""
    with _cache_lock:
        entry = CACHE.get(key)
        if not entry:
            return None
        if time.time() - entry["ts"] >= CACHE_TTL:
            CACHE.pop(key, None)
            return None
        return list(entry["data"])


def _cache_put(key: str, data: List[Dict[str, Any]]) -> None:
    with _cache_lock:
        CACHE[key] = {"ts": time.time(), "data": data}
        if len(CACHE) > MAX_CACHE_ENTRIES:
            oldest = min(CACHE, key=lambda k: CACHE[k]["ts"])
            CACHE.pop(oldest, None)


def get_anime(category: str = "top_airing", query: str = "") -> Tuple[List[Dict[str, Any]], bool]:
    """Fetch + sanitise + cache. Returns (items, cache_hit)."""
    category = _normalise_category(category)
    query = _clean(query, 100)
    key = f"q:{query.lower()}" if query else f"c:{category}"

    cached = _cache_get(key)
    if cached is not None:
        return cached, True

    params: Dict[str, Any] = {"limit": MAX_RESULTS, "sfw": "true"}
    if query:
        path = "/anime"
        params.update({"q": query, "order_by": "members", "sort": "desc"})
    elif category == "top_airing":
        path = "/top/anime"
        params["filter"] = "airing"
    elif category == "movies":
        path = "/top/anime"
        params["filter"] = "movie"
    else:
        path = "/anime"
        params.update(
            {
                "genres": GENRE_IDS[category],
                "order_by": "members",
                "sort": "desc",
            }
        )

    try:
        payload = _jikan_get(path, params)
    except Exception as exc:
        app.logger.warning("Jikan unavailable (%s); using offline sample catalogue", exc)
        return _offline_results(category, query), False

    raw_items = payload.get("data") or []
    items = [
        _sanitise(entry)
        for entry in raw_items
        if isinstance(entry, dict) and entry.get("mal_id")
    ][:MAX_RESULTS]

    _cache_put(key, items)
    return items, False


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #


@app.get("/")
def index() -> str:
    """Render the SPA shell, pre-populated from cache, Jikan, or offline seed."""
    try:
        initial, _ = get_anime("top_airing", "")
    except Exception as exc:  # defensive: never break page load
        app.logger.exception("Catalogue render failed: %s", exc)
        initial = []
    return render_template(
        "index.html",
        initial_anime=initial,
        initial_category="all",
        offline_mode=bool(initial and initial[0].get("offline")),
        author_name="Raj Gautam",
        repo_url="https://github.com/Rg100152/funanime",
    )


@app.get("/api/anime")
def api_anime():
    """JSON catalogue endpoint used by the debounced client search."""
    category = _normalise_category(request.args.get("category", "top_airing"))
    query = _clean(request.args.get("q", ""), 100)

    try:
        items, cached = get_anime(category, query)
    except Exception as exc:
        app.logger.exception("Unexpected catalogue error: %s", exc)
        return jsonify({"data": [], "error": "Catalogue error.", "cached": False}), 200

    payload: Dict[str, Any] = {
        "data": items,
        "category": category,
        "query": query,
        "cached": cached,
        "count": len(items),
    }
    if items and items[0].get("offline"):
        payload["offline"] = True
        payload["error"] = "Live catalogue unavailable — showing built-in offline samples."
    return jsonify(payload)


@app.get("/health")
def health():
    """Tiny liveness probe (no upstream calls, no network cost)."""
    with _cache_lock:
        entries = len(CACHE)
    return jsonify({"status": "ok", "service": "funanime", "cache_entries": entries})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True, use_reloader=False)
