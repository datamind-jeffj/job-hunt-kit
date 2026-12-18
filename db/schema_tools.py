"""Open the kit database and apply db/schema.sql."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def schema_text() -> str:
    return SCHEMA_PATH.read_text(encoding="utf-8")


def init_database(db_path: str | Path) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    try:
        conn.executescript(schema_text())
        conn.commit()
    finally:
        conn.close()


def _table_sql(conn: sqlite3.Connection, name: str) -> str:
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?",
        (name,),
    ).fetchone()
    if row is None:
        return ""
    return row[0] or ""


def ensure_resume_evidence_type(conn: sqlite3.Connection) -> None:
    """Older databases reject evidence_type resume. Widen the check in place."""
    evidence_sql = _table_sql(conn, "evidence")
    expectations_sql = _table_sql(conn, "archive_expectations")
    if not evidence_sql:
        return
    if "'resume'" in evidence_sql and "'resume'" in expectations_sql:
        return
    conn.execute("PRAGMA foreign_keys = OFF")
    conn.execute("DROP VIEW IF EXISTS v_evidence_gaps")
    if "'resume'" not in evidence_sql:
        conn.executescript(
            """
            CREATE TABLE evidence_new (
                evidence_id     INTEGER PRIMARY KEY,
                archive_path    TEXT NOT NULL,
                file_sha256     TEXT NOT NULL,
                evidence_type   TEXT NOT NULL CHECK (evidence_type IN (
                                    'job_history', 'education', 'project', 'paper', 'recommendation',
                                    'certification', 'portfolio', 'award', 'resume', 'other'
                                )),
                title           TEXT,
                item_date       TEXT,
                claim_text      TEXT,
                verification    TEXT NOT NULL CHECK (verification IN (
                                    'verified_by_document', 'user_confirmed', 'unverified'
                                )),
                indexed_at      TEXT NOT NULL
            );
            INSERT INTO evidence_new SELECT * FROM evidence;
            DROP TABLE evidence;
            ALTER TABLE evidence_new RENAME TO evidence;
            """
        )
    if expectations_sql and "'resume'" not in expectations_sql:
        conn.executescript(
            """
            CREATE TABLE archive_expectations_new (
                expectation_id  INTEGER PRIMARY KEY,
                archetype       TEXT NOT NULL,
                evidence_type   TEXT NOT NULL CHECK (evidence_type IN (
                                    'job_history', 'education', 'project', 'paper', 'recommendation',
                                    'certification', 'portfolio', 'award', 'resume', 'other'
                                )),
                notes           TEXT,
                UNIQUE (archetype, evidence_type)
            );
            INSERT INTO archive_expectations_new SELECT * FROM archive_expectations;
            DROP TABLE archive_expectations;
            ALTER TABLE archive_expectations_new RENAME TO archive_expectations;
            """
        )
    schema = schema_text()
    start = schema.index("CREATE VIEW v_evidence_gaps AS")
    end = schema.index("CREATE VIEW v_target_companies AS")
    conn.executescript(schema[start:end])
    conn.execute("PRAGMA foreign_keys = ON")


def table_counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    counts: dict[str, int] = {}
    for row in rows:
        name = row[0]
        counts[name] = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    return counts
