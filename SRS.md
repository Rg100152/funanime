# Software Requirements Specification (SRS)

**Project:** funanime — Open-Source Anime Discovery & Legal Streaming Hub
**Version:** 1.0.0
**Author:** Raj Gautam (Open Source Lover)
**Repository:** https://github.com/Rg100152/funanime
**License:** MIT License
**Date:** 2026-11-26

---

## 1. Introduction

### 1.1 Purpose

funanime is a lightweight, open-source web application for discovering anime, reading metadata, watching official trailers, and reaching licensed streaming platforms. It is engineered to run comfortably on low-resource Linux systems (e.g. Pop!_OS with 4 GB RAM) without paid API keys, a database server, or heavy frontend tooling.

### 1.2 Scope

- Browse Top Airing anime, popular anime movies, and six genre collections.
- Instant, debounced title search across the catalogue.
- MovieBox-style detail/theater modal with privacy-friendly YouTube embed and legal watch links.
- Browser-only watchlist ("My List") using `localStorage`; no accounts or backend persistence.
- Developer attribution and keyboard-accessible navigation.

### 1.3 Out of scope (v1.0)

- User accounts, authentication, sync, or social features.
- Hosting, transcoding, or proxying any copyrighted video file.
- Episode torrents, pirated streams, or unofficial mirror links.
- Push notifications and server-side recommendations.

---

## 2. Stakeholders

| Role | Interest |
|---|---|
| End user | Fast discovery, legal playback options, private watchlist |
| Contributor | Simple stack, readable code, no infrastructure cost |
| Maintainer (Raj Gautam) | Low operating cost, license clarity, ethical compliance |

---

## 3. Functional Requirements

| ID | Requirement | Priority | Acceptance criteria |
|---|---|---|---|
| FR-1 | Load a catalogue of Top Airing anime on first page render | High | `GET /` returns HTML whose inline JSON contains up to 24 sanitized titles; if Jikan is unreachable, the bundled metadata-only sample catalogue is served instead |
| FR-2 | Support category filters: All, Top Airing, Movies, Action, Adventure, Comedy, Fantasy, Sci-Fi, Romance | High | Clicking a pill updates the active state and grid within one fetch cycle |
| FR-3 | Provide debounced instant search | High | Typing triggers one API request after 280 ms of inactivity; search overrides category |
| FR-4 | Return a stripped JSON payload from `GET /api/anime?category=&q=` | High | Response contains only UI-needed fields and a `cached` flag |
| FR-5 | Show a theater detail modal on card click | High | Modal opens with trailer iframe (when available), title, alt titles, year, studio, status, episodes, score, synopsis, and genres |
| FR-6 | Provide legal watch links | High | Every detail view links to Crunchyroll, Muse Asia, Ani-One Asia, and MyAnimeList search/official pages |
| FR-7 | Persist a watchlist in `localStorage` under `funanime_watchlist` | High | Add/remove works without login; state survives reload; count badge updates |
| FR-8 | Render poster grid lazily | Medium | Every poster uses `loading="lazy"` and `decoding="async"`; grid is CSS Grid `auto-fill, minmax(180px, 1fr)` |
| FR-9 | Show a developer bio modal | Medium | "Raj Gautam — Open Source Lover" with links to GitHub profile and project repository |
| FR-10 | Keyboard navigation | Medium | `/` focuses search, `Esc` closes modal or clears search, `M` opens My List, `Tab` stays trapped inside an open modal |
| FR-11 | Provide a zero-cost liveness endpoint | Low | `GET /health` returns `{"status":"ok", ...}` without upstream calls |

---

## 4. Non-Functional Requirements

| ID | Requirement | Target / measurement |
|---|---|---|
| NFR-1 | Low memory footprint | No ORM, no database, no client framework; in-memory cache capped at 80 entries |
| NFR-2 | Low CPU usage | No CSS keyframes, blur filters, or heavy shadows; simple 120 ms color transitions only |
| NFR-3 | Fast cache path | Repeated category/query requests answered from RAM in < 2 ms |
| NFR-4 | API politeness | Outbound Jikan calls spaced ≥ 0.4 s; 15-minute TTL; bounded timeouts (1.5 s connect / 4 s read) |
| NFR-5 | Graceful degradation | Upstream failure returns a built-in sample list with `offline: true` and an explanatory `error` note; every UI feature remains usable |
| NFR-6 | Cross-platform | Python 3.8+, Flask 2.x/3.x; runs on Linux, macOS, Windows |
| NFR-7 | Legal & ethical | Zero copyrighted media hosted; only public metadata and official/authorized YouTube embeds |
| NFR-8 | Privacy | Trailers loaded from `youtube-nocookie.com`; watchlist never leaves the browser |
| NFR-9 | Safety | Upstream text HTML-unescaped and tag-stripped server-side; all dynamic client values HTML-escaped |
| NFR-10 | Accessibility | Semantic landmarks, labels, `aria-modal`, `aria-live` status, visible focus ring, skip link |

---

## 5. Use Cases

**UC-1 — Discover a new anime:** User opens `/`, sees a split hero spotlight for the #1 trending title, scrolls the manga-panel grid, and opens a card.

**UC-2 — Filter by genre:** User selects a genre pill; the client requests `/api/anime?category=<slug>` and re-renders the grid.

**UC-3 — Search by title:** User presses `/`, types a title, and sees results after a 280 ms debounce.

**UC-4 — Watch legally:** User opens a detail modal, plays the official YouTube trailer, and opens a licensed platform link.

**UC-5 — Save for later:** User clicks "+ My List"; the item is stored locally and appears in the `M` watchlist modal. Removing it updates both the count badge and all related buttons.

---

## 6. External Interfaces

### 6.1 Jikan REST API v4 (keyless)

| UI category | Jikan request |
|---|---|
| all / top_airing | `GET /top/anime?filter=airing&limit=24&sfw=true` |
| movies | `GET /top/anime?filter=movie&limit=24&sfw=true` |
| genres | `GET /anime?genres=<id>&order_by=members&sort=desc&limit=24&sfw=true` |
| search | `GET /anime?q=<query>&order_by=members&sort=desc&limit=24&sfw=true` |

Genre IDs: Action 1, Adventure 2, Comedy 4, Fantasy 10, Sci-Fi 24, Romance 22.

### 6.2 JSON response shape

```json
{
  "data": [{
    "mal_id": 52991,
    "title": "Frieren: Beyond Journey's End",
    "title_english": "Frieren: Beyond Journey's End",
    "title_japanese": "葬送のフリーレン",
    "image_url": "https://cdn.myanimelist.net/...",
    "score": 9.3,
    "episodes": 28,
    "type": "TV",
    "status": "Finished Airing",
    "synopsis": "...",
    "year": 2023,
    "studio": "Madhouse",
    "genres": ["Adventure", "Drama", "Fantasy"],
    "trailer_embed_url": "https://www.youtube-nocookie.com/embed/...",
    "youtube_id": "...",
    "legal_links": [{"label": "Crunchyroll", "url": "..."}]
  }],
  "category": "all",
  "query": "",
  "cached": true,
  "count": 24,
  "offline": false
}
```

When Jikan is unreachable, `offline` is `true`, `error` explains the situation, and `data` contains the bundled metadata-only samples (no poster URLs, no trailers).

### 6.3 Client storage schema

Key: `funanime_watchlist`

```json
[
  {
    "mal_id": 52991,
    "title": "Frieren: Beyond Journey's End",
    "image_url": "https://cdn.myanimelist.net/...",
    "score": 9.3,
    "type": "TV"
  }
]
```

---

## 7. UI Design Summary

**Style:** Neo-Manga Pop-Arcade — asymmetric split hero with angled poster frame, manga-panel grid with crisp 2 px comic borders, no heavy effects.

| Role | Color | Hex |
|---|---|---|
| Canvas | Deep charcoal | `#0f0e17` |
| Card / modal surface | Pop dark | `#1a1829` |
| Active tabs / borders | Electric Pink | `#ff2e93` |
| Ratings / badges | Arcade Yellow | `#ffcc00` |
| CTA / live tag | Crimson Red | `#ff3b30` |
| Primary text | Crisp White | `#f8fafc` |
| Secondary text | Muted Lavender-Gray | `#94a3b8` |

**Components:** sticky top bar with SVG logo + search + My List + About; hero spotlight; horizontal scrollable filter pills; responsive poster grid; theater modal; watchlist modal; developer bio modal; footer attribution.

**Keyboard shortcuts:** `/` focus search · `Esc` close modal / clear search · `M` toggle My List · `Tab` cycles within an open modal.

---

## 8. Constraints & Assumptions

- Python 3.8+ and internet access to `api.jikan.moe` for live data; offline mode shows a friendly empty state.
- Jikan is an unofficial, community-run API; availability may vary and must never be treated as guaranteed.
- No paid keys, no database daemon, no Node build step.
- Only metadata and official embeds are aggregated; the project makes no claim to stream licensed content it does not operate.

---

## 9. Acceptance Checklist

- [ ] `python app.py` starts without errors on port 5000.
- [ ] `GET /health` returns `status: ok`.
- [ ] `GET /api/anime?category=top_airing` returns ≤ 24 sanitized items.
- [ ] Second identical request reports `cached: true`.
- [ ] Search, pills, modal, trailer, and legal links function.
- [ ] Watchlist survives a browser reload.
- [ ] `/`, `Esc`, and `M` shortcuts work.
- [ ] No `README.md` is generated until explicit approval.
