# Reference Tracks — Design Spec

**Date:** 2026-08-01
**Status:** Approved

## Purpose

A personal tool to capture and organize **reference tracks** for songs the user is making. While listening to music, the user often notices something worth referencing — a mix, a bassline, a production choice, lyrics, or a general vibe — and wants to record that track and group it under one or more song projects they're working on.

## Users & Context

Single user, no accounts or auth. Runs locally on the user's Mac and is reachable from their phone on the **same home WiFi**, so references can be captured in the moment (phone) and curated later at the desk (Mac), both hitting the same shared data.

## Requirements

- Capture a reference track by pasting a **Spotify or YouTube** URL; auto-fill title/artist/thumbnail.
- Group references under **song projects**; a reference can belong to **multiple** projects (many-to-many).
- Tag *why* a track is a reference (`mix`, `bassline`, `production`, `lyrics`, `vibe`, `drums`, `vocals`, `arrangement`, …). Tags are free strings with suggestions.
- **Play in-app** via embedded Spotify/YouTube players.
- Optional **timestamps** within a reference ("the drop at 1:32"); the whole track is the default unit.
- Free-text **notes** on each reference.
- Browse all references in a **library** with filtering.

## Data Model (SQLite)

- **`song_project`** — `id`, `title`, `notes` (optional; the vibe/direction of the song), `created_at`
- **`reference`** — `id`, `title`, `artist`, `source` (`spotify` | `youtube`), `url`, `notes`, `created_at`
- **`reference_project`** — many-to-many link: `reference_id`, `project_id`
- **`timestamp`** — `id`, `reference_id`, `seconds`, `label`

**Tags live on the `reference_project` link, not on the reference globally.** The same track can be referenced for its `bassline` in one song and its `vibe` in another. Represented as a `link_tag` table keyed by (`reference_id`, `project_id`, `tag`).

## Screens

1. **Projects (home)** — grid of song projects; `+ New project`.
2. **Project detail** — the main screen. **Layout A**: references as list rows, each expanding its embedded Spotify/YouTube player on click. Shows tags, notes, and timestamps per reference. `+ Add reference`.
3. **Add reference** — paste a Spotify/YouTube URL → auto-detect source and fetch title/artist/thumbnail via **oEmbed (no API key)** → pick project(s), tags, notes → save. The fast phone-capture path.
4. **Library** — all references across projects; filter by tag/source; shows which projects each reference belongs to.

## Architecture

- **Backend:** FastAPI, single process launched with `uvicorn --host 0.0.0.0 --port 8000`, reachable at `http://<mac-ip>:8000` from the phone. A `run.sh` launcher.
- **Storage:** SQLite file (`reftracks.db`) via a thin data layer (no heavy ORM). Schema in `schema.sql`.
- **Frontend:** Server-rendered HTML (Jinja2) + minimal vanilla JS for expand-player and add-reference interactions. Spotify/YouTube via iframe embeds; metadata via oEmbed.
- **Metadata:** `metadata.py` detects source from URL and fetches title/artist/thumbnail via each service's oEmbed endpoint.

### Module structure

- `main.py` — FastAPI routes
- `db.py` — data layer (CRUD, many-to-many, tags-on-link)
- `metadata.py` — oEmbed lookup + source detection
- `schema.sql` — SQLite schema
- `templates/` — Jinja2 templates
- `static/` — CSS + JS
- `run.sh` — launcher
- `tests/` — pytest

## Testing

- **Data layer (pytest):** CRUD, many-to-many references↔projects, tags-on-link semantics, timestamps.
- **Routes:** FastAPI `TestClient` smoke tests for each screen and the add-reference flow.
- **Metadata:** oEmbed fetch mocked; source-detection unit tests over sample Spotify/YouTube URLs.

## Out of Scope (YAGNI)

- No auth / accounts / multi-user.
- No cloud sync or internet hosting (LAN only).
- No audio file uploads (links only).
- No tag-taxonomy management UI (tags are free strings with suggestions).

## Open Questions

None — design approved.
