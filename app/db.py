import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schema.sql"


def connect(path):
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn):
    conn.executescript(SCHEMA_PATH.read_text())
    conn.commit()


# --- projects ---

def create_project(conn, title, notes=None):
    cur = conn.execute(
        "INSERT INTO song_project (title, notes) VALUES (?,?)", (title, notes)
    )
    conn.commit()
    return cur.lastrowid


def get_project(conn, pid):
    return conn.execute(
        "SELECT * FROM song_project WHERE id=?", (pid,)
    ).fetchone()


def list_projects(conn):
    return conn.execute(
        "SELECT * FROM song_project ORDER BY id DESC"
    ).fetchall()


# --- references ---

def create_reference(conn, title, artist=None, source=None, url=None, notes=None):
    cur = conn.execute(
        "INSERT INTO reference (title, artist, source, url, notes) VALUES (?,?,?,?,?)",
        (title, artist, source, url, notes),
    )
    conn.commit()
    return cur.lastrowid


def get_reference(conn, rid):
    return conn.execute("SELECT * FROM reference WHERE id=?", (rid,)).fetchone()


def update_reference(conn, rid, title, artist=None, notes=None):
    conn.execute(
        "UPDATE reference SET title=?, artist=?, notes=? WHERE id=?",
        (title, artist, notes, rid),
    )
    conn.commit()


def delete_reference(conn, rid):
    conn.execute("DELETE FROM reference WHERE id=?", (rid,))
    conn.commit()


def list_references(conn, source=None):
    if source:
        return conn.execute(
            "SELECT * FROM reference WHERE source=? ORDER BY id DESC", (source,)
        ).fetchall()
    return conn.execute("SELECT * FROM reference ORDER BY id DESC").fetchall()


# --- links, tags, timestamps ---

def link_reference(conn, reference_id, project_id, tags=None):
    conn.execute(
        "INSERT OR IGNORE INTO reference_project (reference_id, project_id) VALUES (?,?)",
        (reference_id, project_id),
    )
    for tag in (tags or []):
        conn.execute(
            "INSERT OR IGNORE INTO link_tag (reference_id, project_id, tag) VALUES (?,?,?)",
            (reference_id, project_id, tag),
        )
    conn.commit()


def set_link_tags(conn, reference_id, project_id, tags):
    conn.execute(
        "DELETE FROM link_tag WHERE reference_id=? AND project_id=?",
        (reference_id, project_id),
    )
    for tag in tags:
        conn.execute(
            "INSERT OR IGNORE INTO link_tag (reference_id, project_id, tag) VALUES (?,?,?)",
            (reference_id, project_id, tag),
        )
    conn.commit()


def references_for_project(conn, project_id):
    return conn.execute(
        "SELECT r.* FROM reference r JOIN reference_project rp ON r.id=rp.reference_id "
        "WHERE rp.project_id=? ORDER BY r.id DESC",
        (project_id,),
    ).fetchall()


def projects_for_reference(conn, reference_id):
    return conn.execute(
        "SELECT sp.* FROM song_project sp JOIN reference_project rp ON sp.id=rp.project_id "
        "WHERE rp.reference_id=? ORDER BY sp.id DESC",
        (reference_id,),
    ).fetchall()


def tags_for_link(conn, reference_id, project_id):
    return [
        r["tag"]
        for r in conn.execute(
            "SELECT tag FROM link_tag WHERE reference_id=? AND project_id=? ORDER BY tag",
            (reference_id, project_id),
        ).fetchall()
    ]


def add_timestamp(conn, reference_id, seconds, label=None):
    cur = conn.execute(
        "INSERT INTO timestamp (reference_id, seconds, label) VALUES (?,?,?)",
        (reference_id, seconds, label),
    )
    conn.commit()
    return cur.lastrowid


def timestamps_for_reference(conn, reference_id):
    return conn.execute(
        "SELECT * FROM timestamp WHERE reference_id=? ORDER BY seconds", (reference_id,)
    ).fetchall()


def delete_timestamp(conn, tid):
    conn.execute("DELETE FROM timestamp WHERE id=?", (tid,))
    conn.commit()
