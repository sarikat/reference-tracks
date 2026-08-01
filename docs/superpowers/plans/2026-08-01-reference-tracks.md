# Reference Tracks Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local web app to capture Spotify/YouTube reference tracks and group them under song projects, with in-app playback, tags, notes, and timestamps.

**Architecture:** A single FastAPI process serves both a JSON-free, server-rendered HTML UI (Jinja2) and the data operations. SQLite stores everything through a thin data layer in `db.py`. Track metadata is fetched via each service's public oEmbed endpoint (no API keys). The process binds to `0.0.0.0` so the user's phone can reach it on home WiFi.

**Tech Stack:** Python 3.11+, FastAPI, Uvicorn, Jinja2, SQLite (stdlib `sqlite3`), httpx (oEmbed fetch), pytest.

---

## File Structure

- `requirements.txt` — pinned deps
- `schema.sql` — SQLite schema (tables + indexes)
- `app/__init__.py` — package marker
- `app/db.py` — data layer: connection, schema init, all CRUD + link/tag/timestamp operations
- `app/metadata.py` — URL source detection + oEmbed fetch (title/artist/thumbnail)
- `app/main.py` — FastAPI app, routes, Jinja2 wiring
- `app/templates/base.html` — layout shell (nav)
- `app/templates/projects.html` — home: project grid
- `app/templates/project_detail.html` — Layout A: reference rows w/ expandable players
- `app/templates/add_reference.html` — paste-URL capture form
- `app/templates/library.html` — all references + filters
- `app/static/style.css` — styles
- `app/static/app.js` — expand-player + add-reference interactions
- `run.sh` — launcher (`uvicorn app.main:app --host 0.0.0.0 --port 8000`)
- `tests/conftest.py` — pytest fixtures (temp DB)
- `tests/test_db.py` — data layer tests
- `tests/test_metadata.py` — source detection + oEmbed (mocked)
- `tests/test_routes.py` — route smoke tests via TestClient

The data layer (`db.py`) is the core unit: it owns all SQL and the many-to-many + tags-on-link semantics. `metadata.py` is independent and pure I/O. `main.py` orchestrates but holds no SQL.

---

## Chunk 1: Scaffolding & Schema

### Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`, `app/__init__.py`, `tests/__init__.py`

- [ ] **Step 1: Write requirements.txt**

```
fastapi==0.111.0
uvicorn==0.30.1
jinja2==3.1.4
httpx==0.27.0
pytest==8.2.2
```

- [ ] **Step 2: Create empty package markers**

Create empty `app/__init__.py` and `tests/__init__.py`.

- [ ] **Step 3: Create and activate a venv, install deps**

Run:
```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```
Expected: installs cleanly.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt app/__init__.py tests/__init__.py
git commit -m "chore: project scaffolding and deps"
```

### Task 2: Database schema

**Files:**
- Create: `schema.sql`

- [ ] **Step 1: Write schema.sql**

```sql
CREATE TABLE IF NOT EXISTS song_project (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reference (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    artist TEXT,
    source TEXT NOT NULL CHECK (source IN ('spotify','youtube')),
    url TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reference_project (
    reference_id INTEGER NOT NULL REFERENCES reference(id) ON DELETE CASCADE,
    project_id   INTEGER NOT NULL REFERENCES song_project(id) ON DELETE CASCADE,
    PRIMARY KEY (reference_id, project_id)
);

CREATE TABLE IF NOT EXISTS link_tag (
    reference_id INTEGER NOT NULL,
    project_id   INTEGER NOT NULL,
    tag          TEXT NOT NULL,
    PRIMARY KEY (reference_id, project_id, tag),
    FOREIGN KEY (reference_id, project_id)
        REFERENCES reference_project(reference_id, project_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS timestamp (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference_id INTEGER NOT NULL REFERENCES reference(id) ON DELETE CASCADE,
    seconds INTEGER NOT NULL,
    label TEXT
);

CREATE INDEX IF NOT EXISTS idx_link_project ON reference_project(project_id);
CREATE INDEX IF NOT EXISTS idx_ts_reference ON timestamp(reference_id);
```

- [ ] **Step 2: Commit**

```bash
git add schema.sql
git commit -m "feat: sqlite schema"
```

---

## Chunk 2: Data Layer (TDD)

### Task 3: DB connection & init

**Files:**
- Create: `app/db.py`, `tests/conftest.py`, `tests/test_db.py`

- [ ] **Step 1: Write conftest fixture (failing — imports don't exist yet)**

```python
# tests/conftest.py
import pytest
from app import db

@pytest.fixture
def conn(tmp_path):
    c = db.connect(tmp_path / "test.db")
    db.init_schema(c)
    yield c
    c.close()
```

- [ ] **Step 2: Write first test**

```python
# tests/test_db.py
def test_init_schema_creates_tables(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"song_project","reference","reference_project","link_tag","timestamp"} <= tables
```

- [ ] **Step 3: Run to verify it fails**

Run: `pytest tests/test_db.py::test_init_schema_creates_tables -v`
Expected: FAIL (module `app.db` has no `connect`).

- [ ] **Step 4: Implement connect + init_schema**

```python
# app/db.py
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"

def connect(path):
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_schema(conn):
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()
```

- [ ] **Step 5: Run to verify it passes**

Run: `pytest tests/test_db.py -v` → PASS

- [ ] **Step 6: Commit**

```bash
git add app/db.py tests/conftest.py tests/test_db.py
git commit -m "feat: db connection and schema init"
```

### Task 4: Project & reference CRUD

**Files:**
- Modify: `app/db.py`
- Modify: `tests/test_db.py`

- [ ] **Step 1: Write failing tests**

```python
def test_create_and_get_project(conn):
    from app import db
    pid = db.create_project(conn, title="Midnight Drive", notes="synthwave")
    p = db.get_project(conn, pid)
    assert p["title"] == "Midnight Drive" and p["notes"] == "synthwave"

def test_create_and_get_reference(conn):
    from app import db
    rid = db.create_reference(conn, title="Nightcall", artist="Kavinsky",
                              source="spotify", url="https://open.spotify.com/track/x", notes="")
    r = db.get_reference(conn, rid)
    assert r["title"] == "Nightcall" and r["source"] == "spotify"

def test_list_projects_orders_newest_first(conn):
    from app import db
    a = db.create_project(conn, title="A")
    b = db.create_project(conn, title="B")
    ids = [p["id"] for p in db.list_projects(conn)]
    assert ids[0] == b and ids[1] == a
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_db.py -v` → FAIL (functions undefined)

- [ ] **Step 3: Implement CRUD in app/db.py**

```python
def create_project(conn, title, notes=None):
    cur = conn.execute("INSERT INTO song_project (title, notes) VALUES (?,?)", (title, notes))
    conn.commit(); return cur.lastrowid

def get_project(conn, pid):
    return conn.execute("SELECT * FROM song_project WHERE id=?", (pid,)).fetchone()

def list_projects(conn):
    return conn.execute("SELECT * FROM song_project ORDER BY id DESC").fetchall()

def create_reference(conn, title, artist, source, url, notes=None):
    cur = conn.execute(
        "INSERT INTO reference (title, artist, source, url, notes) VALUES (?,?,?,?,?)",
        (title, artist, source, url, notes))
    conn.commit(); return cur.lastrowid

def get_reference(conn, rid):
    return conn.execute("SELECT * FROM reference WHERE id=?", (rid,)).fetchone()

def list_references(conn):
    return conn.execute("SELECT * FROM reference ORDER BY id DESC").fetchall()
```

- [ ] **Step 4: Run to verify they pass**

Run: `pytest tests/test_db.py -v` → PASS

- [ ] **Step 5: Commit**

```bash
git add app/db.py tests/test_db.py
git commit -m "feat: project and reference CRUD"
```

### Task 5: Many-to-many links, tags-on-link, timestamps

**Files:**
- Modify: `app/db.py`, `tests/test_db.py`

- [ ] **Step 1: Write failing tests**

```python
def test_reference_belongs_to_multiple_projects(conn):
    from app import db
    p1 = db.create_project(conn, title="Song 1")
    p2 = db.create_project(conn, title="Song 2")
    rid = db.create_reference(conn, "Nightcall","Kavinsky","spotify","u")
    db.link_reference(conn, rid, p1, tags=["bassline"])
    db.link_reference(conn, rid, p2, tags=["vibe"])
    assert {r["id"] for r in db.references_for_project(conn, p1)} == {rid}
    assert {r["id"] for r in db.references_for_project(conn, p2)} == {rid}

def test_tags_are_per_link_not_global(conn):
    from app import db
    p1 = db.create_project(conn, title="S1"); p2 = db.create_project(conn, title="S2")
    rid = db.create_reference(conn, "N","K","spotify","u")
    db.link_reference(conn, rid, p1, tags=["bassline"])
    db.link_reference(conn, rid, p2, tags=["vibe"])
    assert db.tags_for_link(conn, rid, p1) == ["bassline"]
    assert db.tags_for_link(conn, rid, p2) == ["vibe"]

def test_add_and_list_timestamps(conn):
    from app import db
    rid = db.create_reference(conn, "N","K","youtube","u")
    db.add_timestamp(conn, rid, seconds=92, label="the drop")
    ts = db.timestamps_for_reference(conn, rid)
    assert ts[0]["seconds"] == 92 and ts[0]["label"] == "the drop"
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_db.py -v` → FAIL

- [ ] **Step 3: Implement link/tag/timestamp functions**

```python
def link_reference(conn, reference_id, project_id, tags=None):
    conn.execute(
        "INSERT OR IGNORE INTO reference_project (reference_id, project_id) VALUES (?,?)",
        (reference_id, project_id))
    for tag in (tags or []):
        conn.execute(
            "INSERT OR IGNORE INTO link_tag (reference_id, project_id, tag) VALUES (?,?,?)",
            (reference_id, project_id, tag))
    conn.commit()

def references_for_project(conn, project_id):
    return conn.execute(
        "SELECT r.* FROM reference r JOIN reference_project rp ON r.id=rp.reference_id "
        "WHERE rp.project_id=? ORDER BY r.id DESC", (project_id,)).fetchall()

def projects_for_reference(conn, reference_id):
    return conn.execute(
        "SELECT sp.* FROM song_project sp JOIN reference_project rp ON sp.id=rp.project_id "
        "WHERE rp.reference_id=? ORDER BY sp.id DESC", (reference_id,)).fetchall()

def tags_for_link(conn, reference_id, project_id):
    return [r["tag"] for r in conn.execute(
        "SELECT tag FROM link_tag WHERE reference_id=? AND project_id=? ORDER BY tag",
        (reference_id, project_id)).fetchall()]

def add_timestamp(conn, reference_id, seconds, label=None):
    cur = conn.execute(
        "INSERT INTO timestamp (reference_id, seconds, label) VALUES (?,?,?)",
        (reference_id, seconds, label))
    conn.commit(); return cur.lastrowid

def timestamps_for_reference(conn, reference_id):
    return conn.execute(
        "SELECT * FROM timestamp WHERE reference_id=? ORDER BY seconds", (reference_id,)).fetchall()
```

- [ ] **Step 4: Run to verify they pass**

Run: `pytest tests/test_db.py -v` → PASS

- [ ] **Step 5: Commit**

```bash
git add app/db.py tests/test_db.py
git commit -m "feat: many-to-many links, per-link tags, timestamps"
```

---

## Chunk 3: Metadata (oEmbed)

### Task 6: Source detection

**Files:**
- Create: `app/metadata.py`, `tests/test_metadata.py`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_metadata.py
import pytest
from app import metadata

@pytest.mark.parametrize("url,expected", [
    ("https://open.spotify.com/track/abc", "spotify"),
    ("https://spotify.link/xyz", "spotify"),
    ("https://www.youtube.com/watch?v=abc", "youtube"),
    ("https://youtu.be/abc", "youtube"),
])
def test_detect_source(url, expected):
    assert metadata.detect_source(url) == expected

def test_detect_source_unknown_raises():
    with pytest.raises(ValueError):
        metadata.detect_source("https://example.com/song")
```

- [ ] **Step 2: Run to verify they fail**

Run: `pytest tests/test_metadata.py::test_detect_source -v` → FAIL

- [ ] **Step 3: Implement detect_source**

```python
# app/metadata.py
def detect_source(url: str) -> str:
    u = url.lower()
    if "spotify.com" in u or "spotify.link" in u:
        return "spotify"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    raise ValueError(f"Unsupported URL: {url}")
```

- [ ] **Step 4: Run to verify they pass** → PASS

- [ ] **Step 5: Commit**

```bash
git add app/metadata.py tests/test_metadata.py
git commit -m "feat: detect spotify/youtube source from url"
```

### Task 7: oEmbed fetch (mocked)

**Files:**
- Modify: `app/metadata.py`, `tests/test_metadata.py`

- [ ] **Step 1: Write failing test with mocked httpx**

```python
def test_fetch_metadata_parses_title_and_artist(monkeypatch):
    from app import metadata
    class FakeResp:
        def raise_for_status(self): pass
        def json(self): return {"title": "Nightcall by Kavinsky", "thumbnail_url": "http://t/x.jpg"}
    monkeypatch.setattr(metadata.httpx, "get", lambda *a, **k: FakeResp())
    meta = metadata.fetch_metadata("https://open.spotify.com/track/abc")
    assert meta["source"] == "spotify"
    assert meta["title"] == "Nightcall by Kavinsky"
    assert meta["thumbnail"] == "http://t/x.jpg"
    assert meta["url"] == "https://open.spotify.com/track/abc"
```

- [ ] **Step 2: Run to verify it fails** → FAIL

- [ ] **Step 3: Implement fetch_metadata**

```python
import httpx

OEMBED = {
    "spotify": "https://open.spotify.com/oembed?url={url}",
    "youtube": "https://www.youtube.com/oembed?url={url}&format=json",
}

def fetch_metadata(url: str) -> dict:
    source = detect_source(url)
    resp = httpx.get(OEMBED[source].format(url=url), timeout=10.0,
                     follow_redirects=True)
    resp.raise_for_status()
    data = resp.json()
    return {
        "source": source,
        "url": url,
        "title": data.get("title", ""),
        "artist": data.get("author_name", ""),
        "thumbnail": data.get("thumbnail_url", ""),
    }
```

Note: Spotify oEmbed returns the track name in `title` and does not always split artist; YouTube returns `author_name`. The Add Reference form lets the user correct title/artist before saving, so imperfect parsing is acceptable.

- [ ] **Step 4: Run to verify it passes** → PASS

- [ ] **Step 5: Commit**

```bash
git add app/metadata.py tests/test_metadata.py
git commit -m "feat: fetch track metadata via oembed"
```

---

## Chunk 4: Web App (routes, templates, static)

### Task 8: App bootstrap + projects home

**Files:**
- Create: `app/main.py`, `app/templates/base.html`, `app/templates/projects.html`, `app/static/style.css`
- Create: `tests/test_routes.py`

- [ ] **Step 1: Write failing route test**

```python
# tests/test_routes.py
from fastapi.testclient import TestClient
from app.main import create_app

def make_client(tmp_path):
    app = create_app(db_path=tmp_path / "t.db")
    return TestClient(app)

def test_home_lists_projects(tmp_path):
    client = make_client(tmp_path)
    client.post("/projects", data={"title": "Midnight Drive", "notes": ""})
    r = client.get("/")
    assert r.status_code == 200 and "Midnight Drive" in r.text
```

- [ ] **Step 2: Run to verify it fails** → FAIL (no `create_app`)

- [ ] **Step 3: Implement app factory + home + create-project route**

```python
# app/main.py
from pathlib import Path
from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from app import db

BASE = Path(__file__).resolve().parent

def create_app(db_path="reftracks.db"):
    app = FastAPI()
    app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
    templates = Jinja2Templates(directory=BASE / "templates")
    conn = db.connect(db_path)
    db.init_schema(conn)
    app.state.conn = conn

    @app.get("/")
    def home(request: Request):
        projects = db.list_projects(app.state.conn)
        return templates.TemplateResponse("projects.html",
            {"request": request, "projects": projects})

    @app.post("/projects")
    def create_project(title: str = Form(...), notes: str = Form("")):
        db.create_project(app.state.conn, title=title, notes=notes or None)
        return RedirectResponse("/", status_code=303)

    return app

app = create_app()
```

Create `base.html` (nav links to `/`, `/library`), `projects.html` (grid of project cards + new-project form), and minimal `style.css`. Templates must render `project.title` and link each card to `/projects/{{ project.id }}`.

- [ ] **Step 4: Run to verify it passes** → PASS

- [ ] **Step 5: Commit**

```bash
git add app/main.py app/templates/base.html app/templates/projects.html app/static/style.css tests/test_routes.py
git commit -m "feat: app factory, projects home, create project"
```

### Task 9: Project detail (Layout A) with embeds

**Files:**
- Modify: `app/main.py`
- Create: `app/templates/project_detail.html`, `app/static/app.js`
- Modify: `tests/test_routes.py`

- [ ] **Step 1: Write failing test**

```python
def test_project_detail_shows_reference_and_tags(tmp_path):
    from app import db
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "Midnight Drive")
    rid = db.create_reference(conn, "Nightcall","Kavinsky","spotify",
                              "https://open.spotify.com/track/abc")
    db.link_reference(conn, rid, pid, tags=["bassline"])
    r = client.get(f"/projects/{pid}")
    assert r.status_code == 200
    assert "Nightcall" in r.text and "bassline" in r.text
```

- [ ] **Step 2: Run to verify it fails** → FAIL

- [ ] **Step 3: Implement detail route + embed helper**

Add a helper that maps a reference to an embed URL:
- spotify: `https://open.spotify.com/embed/track/<id>` (parse id from `/track/<id>`)
- youtube: `https://www.youtube.com/embed/<id>` (parse `v=` or `youtu.be/<id>`)

```python
    @app.get("/projects/{pid}")
    def project_detail(request: Request, pid: int):
        conn = app.state.conn
        project = db.get_project(conn, pid)
        refs = []
        for r in db.references_for_project(conn, pid):
            refs.append({
                "ref": r,
                "tags": db.tags_for_link(conn, r["id"], pid),
                "timestamps": db.timestamps_for_reference(conn, r["id"]),
                "embed": embed_url(r["source"], r["url"]),
            })
        return templates.TemplateResponse("project_detail.html",
            {"request": request, "project": project, "refs": refs})
```

Put `embed_url(source, url)` in `app/metadata.py` (pure function) and unit-test it in `tests/test_metadata.py` (add a test for spotify + youtube id parsing before implementing). `project_detail.html` renders Layout A rows; `app.js` toggles the `<iframe>` on row click (lazy-set `src` on first expand).

- [ ] **Step 4: Run to verify it passes** → PASS (run full suite: `pytest -v`)

- [ ] **Step 5: Commit**

```bash
git add app/main.py app/metadata.py app/templates/project_detail.html app/static/app.js tests/test_routes.py tests/test_metadata.py
git commit -m "feat: project detail view with expandable embeds"
```

### Task 10: Add reference flow

**Files:**
- Modify: `app/main.py`
- Create: `app/templates/add_reference.html`
- Modify: `tests/test_routes.py`

- [ ] **Step 1: Write failing tests**

```python
def test_add_reference_preview_fetches_metadata(tmp_path, monkeypatch):
    from app import metadata
    client = make_client(tmp_path)
    monkeypatch.setattr(metadata, "fetch_metadata",
        lambda url: {"source":"spotify","url":url,"title":"Nightcall","artist":"Kavinsky","thumbnail":""})
    r = client.get("/add", params={"url": "https://open.spotify.com/track/abc"})
    assert r.status_code == 200 and "Nightcall" in r.text

def test_add_reference_saves_and_links(tmp_path):
    from app import db
    client = make_client(tmp_path)
    pid = db.create_project(client.app.state.conn, "Midnight Drive")
    r = client.post("/references", data={
        "title":"Nightcall","artist":"Kavinsky","source":"spotify",
        "url":"https://open.spotify.com/track/abc","notes":"",
        "project_ids": str(pid), "tags":"bassline, vibe"}, follow_redirects=False)
    assert r.status_code == 303
    refs = db.references_for_project(client.app.state.conn, pid)
    assert refs and refs[0]["title"] == "Nightcall"
    assert db.tags_for_link(client.app.state.conn, refs[0]["id"], pid) == ["bassline","vibe"]
```

- [ ] **Step 2: Run to verify they fail** → FAIL

- [ ] **Step 3: Implement /add (GET preview) and /references (POST save)**

```python
    @app.get("/add")
    def add_form(request: Request, url: str = ""):
        meta = None
        if url:
            try:
                meta = metadata.fetch_metadata(url)
            except Exception:
                meta = {"source":"","url":url,"title":"","artist":"","thumbnail":""}
        projects = db.list_projects(app.state.conn)
        return templates.TemplateResponse("add_reference.html",
            {"request": request, "meta": meta, "url": url, "projects": projects})

    @app.post("/references")
    def create_reference_route(
        title: str = Form(...), artist: str = Form(""), source: str = Form(...),
        url: str = Form(...), notes: str = Form(""),
        project_ids: list[int] = Form(default=[]), tags: str = Form("")):
        conn = app.state.conn
        rid = db.create_reference(conn, title=title, artist=artist, source=source,
                                  url=url, notes=notes or None)
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        for pid in project_ids:
            db.link_reference(conn, rid, pid, tags=tag_list)
        return RedirectResponse(f"/projects/{project_ids[0]}" if project_ids else "/",
                                status_code=303)
```

`add_reference.html`: a URL input that submits to `/add` (GET) to preview, then a form posting to `/references` with editable title/artist, project checkboxes, comma tags, notes. `project_ids` uses `<input type="checkbox" name="project_ids">`.

- [ ] **Step 4: Run to verify they pass** → PASS

- [ ] **Step 5: Commit**

```bash
git add app/main.py app/templates/add_reference.html tests/test_routes.py
git commit -m "feat: add-reference capture flow with oembed preview"
```

### Task 11: Library view with filters

**Files:**
- Modify: `app/main.py`, `app/db.py`
- Create: `app/templates/library.html`
- Modify: `tests/test_routes.py`, `tests/test_db.py`

- [ ] **Step 1: Write failing tests**

```python
# test_db.py
def test_list_references_filter_by_source(conn):
    from app import db
    db.create_reference(conn, "A","x","spotify","u1")
    db.create_reference(conn, "B","y","youtube","u2")
    assert [r["title"] for r in db.list_references(conn, source="youtube")] == ["B"]

# test_routes.py
def test_library_lists_all_references(tmp_path):
    from app import db
    client = make_client(tmp_path)
    db.create_reference(client.app.state.conn, "Nightcall","Kavinsky","spotify","u")
    r = client.get("/library")
    assert r.status_code == 200 and "Nightcall" in r.text
```

- [ ] **Step 2: Run to verify they fail** → FAIL

- [ ] **Step 3: Extend list_references with optional source filter; add /library route**

```python
# db.py — replace list_references
def list_references(conn, source=None):
    if source:
        return conn.execute("SELECT * FROM reference WHERE source=? ORDER BY id DESC",
                            (source,)).fetchall()
    return conn.execute("SELECT * FROM reference ORDER BY id DESC").fetchall()
```

```python
# main.py
    @app.get("/library")
    def library(request: Request, source: str = ""):
        conn = app.state.conn
        refs = []
        for r in db.list_references(conn, source=source or None):
            refs.append({"ref": r, "projects": db.projects_for_reference(conn, r["id"])})
        return templates.TemplateResponse("library.html",
            {"request": request, "refs": refs, "source": source})
```

`library.html` renders each reference with its projects and a source filter (spotify/youtube/all).

- [ ] **Step 4: Run to verify they pass** (`pytest -v`) → PASS

- [ ] **Step 5: Commit**

```bash
git add app/db.py app/main.py app/templates/library.html tests/test_routes.py tests/test_db.py
git commit -m "feat: library view with source filter"
```

---

## Chunk 5: Launcher & Manual Verification

### Task 12: run.sh + README + manual smoke

**Files:**
- Create: `run.sh`, `README.md`

- [ ] **Step 1: Write run.sh**

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
IP=$(ipconfig getifaddr en0 2>/dev/null || echo "localhost")
echo "Reference Tracks running at:"
echo "  Mac:   http://localhost:8000"
echo "  Phone: http://$IP:8000  (same WiFi)"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
```

- [ ] **Step 2: Make executable**

Run: `chmod +x run.sh`

- [ ] **Step 3: Write README** — how to install (`python3 -m venv .venv && pip install -r requirements.txt`), run (`./run.sh`), and access from phone (same WiFi, `http://<mac-ip>:8000`).

- [ ] **Step 4: Manual verification (use superpowers:verification-before-completion)**

Run `./run.sh`, then in a browser:
1. Create a project.
2. Add a real Spotify URL and a real YouTube URL; confirm oEmbed auto-fills title/artist.
3. On project detail, expand a row and confirm the embedded player loads and plays.
4. Add a second project, link the same reference to it, confirm it appears in both and tags differ per project.
5. Open `/library`, filter by source.
6. From your phone on the same WiFi, open `http://<mac-ip>:8000` and add a reference.

Record actual observed results before claiming success.

- [ ] **Step 5: Run full test suite**

Run: `pytest -v` → all pass.

- [ ] **Step 6: Commit**

```bash
git add run.sh README.md
git commit -m "feat: launcher and readme"
```

---

## Definition of Done

- `pytest -v` passes (db, metadata, routes).
- All four screens work end-to-end in a browser.
- Embedded Spotify/YouTube players play in-app.
- The same reference can live in multiple projects with different tags per project.
- The app is reachable from the user's phone on home WiFi.
