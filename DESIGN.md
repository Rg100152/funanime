# Software Design Document (SDD)

**Project Name:** funanime — Open-Source Anime Discovery & Legal Streaming Hub
**Version:** 1.0.0
**Author:** Raj Gautam (Open Source Lover)
**Repository:** https://github.com/Rg100152/funanime
**License:** MIT License

---

## 1. Introduction

### 1.1 Purpose

funanime provides a fast, open-source, MovieBox-inspired web application for discovering, tracking, and legally streaming anime titles and official trailers. The system is engineered to be lightweight and resource-efficient, ensuring smooth execution on low-memory Linux environments (e.g., 4 GB RAM systems) without requiring paid third-party API keys or heavy database infrastructure.

### 1.2 Scope

- **Catalog & Discovery:** Real-time browsing of Top Airing anime, popular anime movies, and genre-based collections.
- **MovieBox-Style UI/UX:** High-contrast dark interface accented with vibrant Pink, Red, and Yellow elements, featuring a hero showcase, instant search, detail modals, and a built-in media player.
- **Legal Streaming Integration:** Direct playback of official YouTube trailers and authorized free-to-watch streams (e.g., Muse Asia, Ani-One Asia), alongside deep links to licensed platforms.
- **Client-Side Persistence:** Zero-backend-overhead personal watchlist ("My List") powered by browser `localStorage`.

---

## 2. System Architecture

### 2.1 High-Level Architecture

funanime follows a lightweight client–server monolithic architecture using Python (Flask) as a caching proxy/template renderer and Vanilla JavaScript on the client side.

```
+-------------------+       HTTP / JSON       +-----------------------+
|   Web Browser     | <---------------------> |   Flask Backend       |
| (HTML/CSS/JS UI)  |                         |   (app.py)            |
+-------------------+                         +-----------------------+

        |                                                 |
        |-- localStorage (My List)                        |-- In-Memory TTL Cache (15 min)
        |-- YouTube IFrame API (Trailers/Free Streams)    |-- HTTP GET (Jikan v4 API)
```

### 2.2 Technology Stack

- **Backend:** Python 3.8+, Flask (routing & Jinja2 templating), `requests` (HTTP client).
- **Frontend:** Semantic HTML5, pure CSS3 (Grid/Flexbox, zero heavy keyframe animations), Vanilla ES6 JavaScript.
- **External Data Source:** Jikan REST API v4 (https://jikan.moe) — unofficial MyAnimeList API, keyless and open-source.
- **Media Playback:** YouTube embed via `youtube-nocookie.com` for privacy and a low memory footprint.

---

## 3. Directory & File Structure

```
funanime/
├── app.py
├── requirements.txt
├── LICENSE
├── DESIGN.md
├── SRS.md
├── ARCHITECTURE_DFD.md
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── app.js
│   └── images/
│       └── funanime_logo.svg
└── templates/
    └── index.html
```

`README.md` is intentionally excluded until explicit approval by the project owner.

---

## 4. User Interface & Visual Design Specification

### 4.1 Color Palette

| Role | Color Name | Hex Code | Usage |
|---|---|---|---|
| Primary Background | Deep Charcoal | `#0f0e17` | Main viewport background |
| Card / Modal Surface | Pop Dark | `#1a1829` | Anime cards, navigation, modals |
| Primary Accent | Electric Pink | `#ff2e93` | Active genre pills, hover borders, logo accents |
| Action / Live Accent | Crimson Red | `#ff3b30` | "Watch Trailer" CTA, "AIRING" badges |
| Highlight / Rating | Arcade Yellow | `#ffcc00` | MAL scores, episode badges, "NEW" tags |
| Primary Text | Crisp White | `#f8fafc` | Titles, headings, primary labels |
| Secondary Text | Muted Lavender-Gray | `#94a3b8` | Synopses, metadata, studio names |

### 4.2 Core UI Components (MovieBox Feature Parity)

1. **Top Navigation Bar:** Custom SVG funanime logo (pink-red-yellow gradient), real-time debounced search, My List toggle with count, About/developer badge.
2. **Hero Spotlight Banner:** Split asymmetric showcase with backdrop artwork, yellow rating badge, crimson "▶ Watch Trailer" button, and pink "+ My List" button.
3. **Category & Genre Filter Bar:** Horizontally scrollable pills — All, Top Airing, Movies, Action, Adventure, Comedy, Fantasy, Sci-Fi, Romance.
4. **Responsive Anime Grid:** CSS Grid (`auto-fill, minmax(180px, 1fr)`), posters with `loading="lazy"`, yellow score badge top-left, red type tag top-right.
5. **Theater Detail Modal:** Official trailer/legal YouTube embed, full synopsis, Japanese/English titles, year, studio, genres, and external legal watch links.
6. **Developer Bio Modal:** Credits Raj Gautam (Open Source Lover) with repository link.
7. **Keyboard Shortcuts:** `/` focuses search, `Esc` closes modals or clears search, `M` opens My List, `Tab` is trapped inside an open dialog.

---

## 5. Backend & Data Flow Design

### 5.1 Caching Strategy (Linux RAM Optimization)

`app.py` maintains a lightweight dictionary cache (`CACHE = {}`) storing sanitized responses with a 15-minute TTL. A cache hit returns JSON in under 2 ms without touching the network. Outbound Jikan requests are spaced at least 0.4 seconds apart under a global lock, and the cache is pruned to 80 entries. If Jikan cannot be reached, a tiny bundled metadata-only catalogue (13 titles, no hosted media or artwork) keeps every feature usable and the response is flagged `offline: true`.

### 5.2 Internal API Endpoints

- `GET /` — renders `index.html` pre-populated with initial Top Airing data when available.
- `GET /api/anime?category=<type>&q=<query>` — fetches, sanitizes, and caches anime metadata from Jikan v4, returning a stripped-down payload with `mal_id`, `title`, `image_url`, `score`, `episodes`, `type`, `status`, `synopsis`, `trailer_embed_url`, `genres`, and a few UI extras.
- `GET /health` — zero-cost liveness probe.

### 5.3 Client-Side Watchlist Schema (`localStorage`)

Stored under key `funanime_watchlist` as a serialized JSON array:

```json
[
  {
    "mal_id": 52991,
    "title": "Frieren: Beyond Journey's End",
    "image_url": "https://myanimelist.net...",
    "score": 9.3,
    "type": "TV"
  }
]
```

---

## 6. Non-Functional Requirements

- **Performance:** Initial page load under 1.2 seconds; client-side RAM footprint under 120 MB in Firefox/Chromium on Linux.
- **Cross-Platform Compatibility:** Runs natively on Linux (Pop!_OS, Ubuntu, Arch), Windows, and macOS with Python 3.8+.
- **Legal & Ethical Compliance:** Strictly aggregates public metadata and official embeds; hosts zero copyrighted video files.
- **Privacy:** Trailers load from `youtube-nocookie.com`; the watchlist never leaves the browser.
