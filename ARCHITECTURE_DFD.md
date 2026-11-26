# Architecture, Data Flow & Workflow

**Project:** funanime
**Version:** 1.0.0
**Author:** Raj Gautam (Open Source Lover)
**Repository:** https://github.com/Rg100152/funanime

---

## 1. Architecture Overview

Lightweight client–server monolith: Flask renders a single template and exposes one JSON catalogue endpoint. Vanilla JavaScript handles all interaction. Data comes from the keyless Jikan v4 API and is cached in RAM for 15 minutes. No database, no build step.

```
+-------------------+       HTTP / JSON       +-----------------------+
|   Web Browser     | <---------------------> |   Flask Backend       |
| (HTML/CSS/JS UI)  |                         |   (app.py)            |
+-------------------+                         +-----------------------+
        |                                                 |
        |-- localStorage (funanime_watchlist)             |-- CACHE dict, TTL 900 s
        |-- YouTube no-cookie embeds (legal stream)       |-- Jikan v4 (keyless GET)
```

---

## 2. Data Flow Diagram — Level 0 (Context)

```
                       +--------------------------+
                       |   Anime Fan (Browser)    |
                       +------------+-------------+
                                    |
              browse / search / open detail / save
                                    |
                                    v
                       +--------------------------+
                       |       funanime           |
                       |  (Flask + Vanilla JS)    |
                       +------------+-------------+
                            /                \
                           /                  \
                          v                    v
         +--------------------------+  +--------------------------+
         | Jikan v4 REST API        |  | YouTube no-cookie embed  |
         | (metadata, keyless)      |  | (official trailers)      |
         +--------------------------+  +--------------------------+
                          \
                           v
         +--------------------------+
         | Browser localStorage     |
         | (private "My List")      |
         +--------------------------+
```

---

## 3. Data Flow Diagram — Level 1 (Process Detail)

```
[ User (Browser) ]
       |
       ├── 1. Open / or click category pill ──► [ Flask: index() / api_anime() ]
       |                                              |
       |                                    2. Normalise category (alias map)
       |                                              |
       |                                    3. Check CACHE[key]
       |                                       ├── HIT  ──► return RAM JSON (<2 ms)
       |                                       └── MISS ─► throttle 0.4 s
       |                                                     |
       |                                                     ▼
       |                                          [ Jikan v4 GET, timeout 1.5/4 s]
       |                                            ├── hit  ─► sanitise ─► CACHE[key], TTL 900 s
       |                                            └── fail ─► bundled offline samples (not cached)
       |                                                     |
       |                                          slim payload { data, cached, offline }
       |                                                     |
       |◄──── 4. JSON { data, category, query, cached, count }
       |
       ├── 5. Card click ──► Theater modal
       |                         ├── iframe: youtube-nocookie.com/embed/<id>
       |                         └── links: Crunchyroll / Muse Asia / Ani-One / MAL
       |
       ├── 6. "+ My List" ──► localStorage["funanime_watchlist"] (add / remove)
       |
       └── 7. Keyboard: "/" search · "Esc" close · "M" My List · "Tab" focus trap
```

---

## 4. User & System Workflow

1. **Start** — User runs `python app.py` and opens `http://localhost:5000`.
2. **Cache check** — `index()` asks the catalogue module for Top Airing. On a miss, Jikan is called once and the result is cached; on upstream failure, a bundled metadata-only sample catalogue keeps the UI fully functional.
3. **Explore** — User sees the asymmetric split hero and filters via pink/yellow/red pills. Search is debounced at 280 ms and overrides the active category.
4. **Watch & save** — Clicking a card opens the theater modal with the official trailer and legal links. "+ My List" writes only to browser storage; the iframe is destroyed when the modal closes to release memory.
5. **Repeat** — Subsequent requests for the same category/query are served from RAM for 15 minutes, avoiding rate limits and network cost.

---

## 5. API Contract

| Endpoint | Method | Parameters | Response |
|---|---|---|---|
| `/` | GET | — | Rendered `index.html` with inline `window.FUNANIME_INITIAL` |
| `/api/anime` | GET | `category` (`all`, `top_airing`, `movies`, `action`, `adventure`, `comedy`, `fantasy`, `sci-fi`, `romance`), `q` (string) | `{data, category, query, cached, count, offline?, error?}` |
| `/health` | GET | — | `{status: "ok", service: "funanime", cache_entries: n}` |

**Caching key:** `q:<lowercased query>` for searches, otherwise `c:<category>`. Entries expire after 900 seconds; the dictionary is pruned to 80 entries.

**Error policy:** Network/parse failures are logged server-side and returned as a 200 response with an empty `data` array plus an `error` string so the UI never crashes on an upstream outage.

---

## 6. Performance & Resource Notes

- Cache hits avoid all network I/O and return in under 2 ms.
- Outbound requests are spaced with a global lock (>= 0.4 s) to respect Jikan's public limit.
- All posters use `loading="lazy"` and `decoding="async"`.
- CSS uses only color/border transitions — no keyframes, `backdrop-filter`, blur, or layered shadows.
- The YouTube iframe exists only while the detail modal is open.
- Flask runs with `debug=False` and `use_reloader=False` to avoid a second process.

---

## 7. Legal & Ethical Design

- No video, subtitle, or thumbnail file is ingested, stored, or re-served by the application.
- Metadata and poster URLs are attributed to MyAnimeList via Jikan; thumbnails load directly from the source CDN.
- Trailers use `youtube-nocookie.com` embeds of official uploads.
- outbound links point to licensed services (Crunchyroll, Muse Asia, Ani-One Asia) or official channel search pages.
- The README and docs must state that funanime is a discovery tool, not a piracy tool.
