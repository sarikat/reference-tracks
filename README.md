# Reference Tracks

A local web app to capture **reference tracks** for songs you're making. Hear a mix,
bassline, or vibe you love? Paste the Spotify/YouTube link, tag *why* it's a reference,
and group it under one or more song projects — with in-app playback.

## Features

- Capture references from **Spotify or YouTube** by pasting a link (title/artist auto-filled via oEmbed — no API keys).
- Group references under **song projects**; one reference can live in **multiple** projects.
- Tag *why* a track is a reference (`bassline`, `mix`, `vibe`, …) — tags are **per project**, so the same track can be a `bassline` ref in one song and a `vibe` ref in another.
- **In-app playback** via embedded Spotify/YouTube players.
- Optional **timestamps** ("the drop at 1:32") and free-text notes.
- **Library** view of every reference with source filtering.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
./run.sh
```

- **On your Mac:** open http://localhost:8000
- **On your phone** (same WiFi): open `http://<your-mac-ip>:8000` — `run.sh` prints the exact address.

Data is stored in a local `reftracks.db` SQLite file (gitignored).

## Tests

```bash
source .venv/bin/activate
pytest -q
```
