from app import db


def test_init_schema_creates_tables(conn):
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {
        "song_project",
        "reference",
        "reference_project",
        "link_tag",
        "timestamp",
    } <= tables


def test_create_and_get_project(conn):
    pid = db.create_project(conn, title="Midnight Drive", notes="synthwave")
    p = db.get_project(conn, pid)
    assert p["title"] == "Midnight Drive" and p["notes"] == "synthwave"


def test_create_and_get_reference(conn):
    rid = db.create_reference(
        conn,
        title="Nightcall",
        artist="Kavinsky",
        source="spotify",
        url="https://open.spotify.com/track/x",
        notes="",
    )
    r = db.get_reference(conn, rid)
    assert r["title"] == "Nightcall" and r["source"] == "spotify"


def test_list_projects_orders_newest_first(conn):
    a = db.create_project(conn, title="A")
    b = db.create_project(conn, title="B")
    ids = [p["id"] for p in db.list_projects(conn)]
    assert ids[0] == b and ids[1] == a


def test_reference_belongs_to_multiple_projects(conn):
    p1 = db.create_project(conn, title="Song 1")
    p2 = db.create_project(conn, title="Song 2")
    rid = db.create_reference(conn, "Nightcall", "Kavinsky", "spotify", "u")
    db.link_reference(conn, rid, p1, tags=["bassline"])
    db.link_reference(conn, rid, p2, tags=["vibe"])
    assert {r["id"] for r in db.references_for_project(conn, p1)} == {rid}
    assert {r["id"] for r in db.references_for_project(conn, p2)} == {rid}


def test_tags_are_per_link_not_global(conn):
    p1 = db.create_project(conn, title="S1")
    p2 = db.create_project(conn, title="S2")
    rid = db.create_reference(conn, "N", "K", "spotify", "u")
    db.link_reference(conn, rid, p1, tags=["bassline"])
    db.link_reference(conn, rid, p2, tags=["vibe"])
    assert db.tags_for_link(conn, rid, p1) == ["bassline"]
    assert db.tags_for_link(conn, rid, p2) == ["vibe"]


def test_add_and_list_timestamps(conn):
    rid = db.create_reference(conn, "N", "K", "youtube", "u")
    db.add_timestamp(conn, rid, seconds=92, label="the drop")
    ts = db.timestamps_for_reference(conn, rid)
    assert ts[0]["seconds"] == 92 and ts[0]["label"] == "the drop"


def test_update_reference_changes_fields(conn):
    rid = db.create_reference(conn, "Nightcall", "Kavinsky", "spotify", "u")
    db.update_reference(conn, rid, title="Nightcall (Remix)", artist="Kavinsky", notes="dark")
    r = db.get_reference(conn, rid)
    assert r["title"] == "Nightcall (Remix)" and r["notes"] == "dark"


def test_set_link_tags_replaces_existing(conn):
    pid = db.create_project(conn, "S1")
    rid = db.create_reference(conn, "N", "K", "spotify", "u")
    db.link_reference(conn, rid, pid, tags=["bassline", "vibe"])
    db.set_link_tags(conn, rid, pid, ["mix"])
    assert db.tags_for_link(conn, rid, pid) == ["mix"]


def test_delete_reference_removes_it_and_links(conn):
    pid = db.create_project(conn, "S1")
    rid = db.create_reference(conn, "N", "K", "spotify", "u")
    db.link_reference(conn, rid, pid, tags=["bassline"])
    db.delete_reference(conn, rid)
    assert db.get_reference(conn, rid) is None
    assert db.references_for_project(conn, pid) == []
    assert db.tags_for_link(conn, rid, pid) == []


def test_delete_timestamp(conn):
    rid = db.create_reference(conn, "N", "K", "youtube", "u")
    tid = db.add_timestamp(conn, rid, 92, "drop")
    db.delete_timestamp(conn, tid)
    assert db.timestamps_for_reference(conn, rid) == []


def test_list_references_filter_by_source(conn):
    db.create_reference(conn, "A", "x", "spotify", "u1")
    db.create_reference(conn, "B", "y", "youtube", "u2")
    assert [r["title"] for r in db.list_references(conn, source="youtube")] == ["B"]
