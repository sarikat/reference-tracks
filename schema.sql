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
