from fastapi.testclient import TestClient

from app import db, metadata
from app.main import create_app


def make_client(tmp_path):
    app = create_app(db_path=tmp_path / "t.db")
    return TestClient(app)


def test_home_lists_projects(tmp_path):
    client = make_client(tmp_path)
    client.post("/projects", data={"title": "Midnight Drive", "notes": ""})
    r = client.get("/")
    assert r.status_code == 200 and "Midnight Drive" in r.text


def test_project_detail_shows_reference_and_tags(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "Midnight Drive")
    rid = db.create_reference(
        conn, "Nightcall", "Kavinsky", "spotify",
        "https://open.spotify.com/track/abc",
    )
    db.link_reference(conn, rid, pid, tags=["bassline"])
    r = client.get(f"/projects/{pid}")
    assert r.status_code == 200
    assert "Nightcall" in r.text and "bassline" in r.text


def test_add_reference_preview_fetches_metadata(tmp_path, monkeypatch):
    client = make_client(tmp_path)
    monkeypatch.setattr(
        metadata,
        "fetch_metadata",
        lambda url: {
            "source": "spotify",
            "url": url,
            "title": "Nightcall",
            "artist": "Kavinsky",
            "thumbnail": "",
        },
    )
    r = client.get("/add", params={"url": "https://open.spotify.com/track/abc"})
    assert r.status_code == 200 and "Nightcall" in r.text


def test_add_reference_saves_and_links(tmp_path):
    client = make_client(tmp_path)
    pid = db.create_project(client.app.state.conn, "Midnight Drive")
    r = client.post(
        "/references",
        data={
            "title": "Nightcall",
            "artist": "Kavinsky",
            "source": "spotify",
            "url": "https://open.spotify.com/track/abc",
            "notes": "",
            "project_ids": str(pid),
            "tags": "bassline, vibe",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    conn = client.app.state.conn
    refs = db.references_for_project(conn, pid)
    assert refs and refs[0]["title"] == "Nightcall"
    assert db.tags_for_link(conn, refs[0]["id"], pid) == ["bassline", "vibe"]


def test_edit_form_prefills_reference_and_tags(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "Lake Michigan")
    rid = db.create_reference(conn, "Big Wings", "Blush", "spotify", "u")
    db.link_reference(conn, rid, pid, tags=["dnb", "violin"])
    r = client.get(f"/references/{rid}/edit", params={"project_id": pid})
    assert r.status_code == 200
    assert "Big Wings" in r.text and "dnb, violin" in r.text


def test_edit_updates_reference_and_tags(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "Lake Michigan")
    rid = db.create_reference(conn, "Big Wings", "Blush", "spotify", "u")
    db.link_reference(conn, rid, pid, tags=["dnb"])
    r = client.post(
        f"/references/{rid}/edit",
        data={
            "title": "Big Wings (edit)",
            "artist": "Blush",
            "notes": "great intro",
            "tags": "trip hop, violin",
            "project_id": str(pid),
        },
        follow_redirects=False,
    )
    assert r.status_code == 303
    ref = db.get_reference(conn, rid)
    assert ref["title"] == "Big Wings (edit)" and ref["notes"] == "great intro"
    assert db.tags_for_link(conn, rid, pid) == ["trip hop", "violin"]


def test_delete_removes_reference(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "Lake Michigan")
    rid = db.create_reference(conn, "Big Wings", "Blush", "spotify", "u")
    db.link_reference(conn, rid, pid, tags=["dnb"])
    r = client.post(
        f"/references/{rid}/delete",
        data={"project_id": str(pid)},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert db.get_reference(conn, rid) is None


def test_add_timestamp_via_route(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "P")
    rid = db.create_reference(conn, "N", "K", "youtube", "https://youtu.be/x")
    db.link_reference(conn, rid, pid)
    r = client.post(
        f"/references/{rid}/timestamps",
        data={"time": "1:32", "label": "the drop", "project_id": str(pid)},
        follow_redirects=False,
    )
    assert r.status_code == 303
    ts = db.timestamps_for_reference(conn, rid)
    assert ts[0]["seconds"] == 92 and ts[0]["label"] == "the drop"


def test_delete_timestamp_via_route(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "P")
    rid = db.create_reference(conn, "N", "K", "youtube", "u")
    tid = db.add_timestamp(conn, rid, 92, "drop")
    r = client.post(
        f"/timestamps/{tid}/delete",
        data={"reference_id": str(rid), "project_id": str(pid)},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert db.timestamps_for_reference(conn, rid) == []


def test_project_detail_renders_clickable_cue(tmp_path):
    client = make_client(tmp_path)
    conn = client.app.state.conn
    pid = db.create_project(conn, "P")
    rid = db.create_reference(
        conn, "N", "K", "youtube", "https://youtu.be/abc"
    )
    db.link_reference(conn, rid, pid)
    db.add_timestamp(conn, rid, 92, "the drop")
    r = client.get(f"/projects/{pid}")
    assert "seekTo(this, 92)" in r.text and "the drop" in r.text


def test_library_lists_all_references(tmp_path):
    client = make_client(tmp_path)
    db.create_reference(
        client.app.state.conn, "Nightcall", "Kavinsky", "spotify", "u"
    )
    r = client.get("/library")
    assert r.status_code == 200 and "Nightcall" in r.text
