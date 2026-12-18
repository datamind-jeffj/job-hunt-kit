"""Single-writer append-only fact ledger.

Every status, compensation, offer, interview, and date change goes through
this module. It takes an exclusive file lock, backs up the database, refuses
unsourced or anonymous statements, and commits the fact, the current
opportunity status, an interaction, and a sync_queue row in one transaction.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.constants import (  # noqa: E402
    CHANNELS,
    DIRECTIONS,
    FACT_TYPES,
    REFUSED_SOURCE_REFS,
    SAID_BY,
    SOURCE_TYPES,
    STATUSES,
)
from db.schema_tools import connect  # noqa: E402
from jobhunt_lib.clock import iso, now_utc  # noqa: E402


class FactError(ValueError):
    """A fact was refused before anything was written."""


def lock_path_for(db_path: str | Path) -> Path:
    path = Path(db_path)
    return path.parent / f".{path.name}.writelock"


def _acquire_lock(handle, timeout_seconds: float = 5.0) -> None:
    import time

    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            try:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return
            except ImportError:
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                return
        except (OSError, BlockingIOError):
            if time.monotonic() >= deadline:
                raise FactError(
                    f"Could not acquire the database write lock within {timeout_seconds:.0f}s."
                )
            time.sleep(0.05)


def _release_lock(handle) -> None:
    try:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    except ImportError:
        import msvcrt

        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass


class WriteLock:
    def __init__(self, db_path: str | Path) -> None:
        self.path = lock_path_for(db_path)
        self.handle = None

    def __enter__(self) -> "WriteLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = open(self.path, "a+", encoding="utf-8")
        _acquire_lock(self.handle)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self.handle is not None:
            _release_lock(self.handle)
            self.handle.close()
            self.handle = None


def backup_database(db_path: str | Path) -> Path | None:
    path = Path(db_path)
    if not path.exists():
        return None
    dest_dir = path.parent / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = now_utc().strftime("%Y%m%dT%H%M%S%fZ")
    dest = dest_dir / f"{path.stem}-{stamp}.db"
    suffix = 2
    while dest.exists():
        dest = dest_dir / f"{path.stem}-{stamp}-{suffix}.db"
        suffix += 1
    shutil.copy2(path, dest)
    if not dest.is_file() or dest.stat().st_size != path.stat().st_size:
        raise FactError(f"Backup did not land at {dest}.")
    return dest


def _clean_token(value: object, field: str) -> str:
    if value is None:
        raise FactError(f"{field} is required.")
    text = str(value).strip()
    if not text:
        raise FactError(f"{field} is required.")
    return text


def validate_fact(payload: dict) -> dict:
    """Return a normalized fact or raise FactError. Does not touch the database."""
    fact_type = _clean_token(payload.get("fact_type"), "fact_type")
    if fact_type not in FACT_TYPES:
        raise FactError(f"fact_type must be one of: {', '.join(FACT_TYPES)}.")

    said_by = _clean_token(payload.get("said_by"), "said_by")
    if said_by.lower() == "unknown":
        raise FactError("said_by='unknown' is refused. Record who actually said this.")
    if said_by not in SAID_BY:
        raise FactError(f"said_by must be one of: {', '.join(SAID_BY)}.")

    source_type = _clean_token(payload.get("source_type"), "source_type")
    if source_type not in SOURCE_TYPES:
        raise FactError(f"source_type must be one of: {', '.join(SOURCE_TYPES)}.")

    source_ref = _clean_token(payload.get("source_ref"), "source_ref")
    if source_ref.lower() in REFUSED_SOURCE_REFS:
        raise FactError(f"source_ref '{source_ref}' is not a real source. Cite the message, portal, or note.")

    value = _clean_token(payload.get("value"), "value")
    if fact_type == "status" and value not in STATUSES:
        raise FactError(f"status value must be one of: {', '.join(STATUSES)}.")

    counterparty_offer = said_by == "counterparty" and (
        fact_type == "offer" or (fact_type == "status" and value == "offer")
    )
    if counterparty_offer and source_type != "email":
        raise FactError(
            "A counterparty offer must be backed by an email. "
            f"Refused source_type='{source_type}'. Save the offer email and record source_type='email'."
        )

    if fact_type == "interview" and value.lower() in {"held", "interview_held"} and source_type == "email":
        raise FactError(
            "An email invite can schedule an interview, not confirm it happened. "
            "Record value='scheduled' from email, and value='held' only after the user confirms it."
        )

    said_at = _clean_token(payload.get("said_at") or iso(), "said_at")
    recorded_by = _clean_token(payload.get("recorded_by") or "bot", "recorded_by")
    return {
        "fact_type": fact_type,
        "said_by": said_by,
        "source_type": source_type,
        "source_ref": source_ref,
        "value": value,
        "said_at": said_at,
        "recorded_by": recorded_by,
    }


def _enqueue(conn: sqlite3.Connection, entity_type: str, entity_id: object, queued_at: str) -> None:
    conn.execute(
        """
        INSERT INTO sync_queue (entity_type, entity_id, content_hash, queued_at, status)
        VALUES (?, ?, NULL, ?, 'pending')
        """,
        (entity_type, str(entity_id), queued_at),
    )


def _current_fact_id(conn: sqlite3.Connection, opportunity_id: int, fact_type: str) -> int | None:
    row = conn.execute(
        """
        SELECT fact_id
        FROM facts
        WHERE opportunity_id = ?
          AND fact_type = ?
          AND fact_id NOT IN (
              SELECT supersedes_fact_id FROM facts WHERE supersedes_fact_id IS NOT NULL
          )
        ORDER BY fact_id DESC
        LIMIT 1
        """,
        (opportunity_id, fact_type),
    ).fetchone()
    return None if row is None else int(row[0])


def _insert_fact_bundle(
    conn: sqlite3.Connection,
    opportunity_id: int,
    clean: dict,
    payload: dict,
) -> int:
    recorded_at = iso()
    prior = _current_fact_id(conn, opportunity_id, clean["fact_type"]) if clean["fact_type"] == "status" else _current_fact_id(
        conn, opportunity_id, clean["fact_type"]
    )
    # Status updates always chain. Other fact types chain to the previous fact of the same type.
    supersedes = prior
    cur = conn.execute(
        """
        INSERT INTO facts (
            opportunity_id, fact_type, value, said_by, said_at, recorded_at, recorded_by,
            source_type, source_ref, supersedes_fact_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            opportunity_id,
            clean["fact_type"],
            clean["value"],
            clean["said_by"],
            clean["said_at"],
            recorded_at,
            clean["recorded_by"],
            clean["source_type"],
            clean["source_ref"],
            supersedes,
        ),
    )
    fact_id = int(cur.lastrowid)

    if clean["fact_type"] == "status":
        conn.execute(
            """
            UPDATE opportunities
            SET status = ?, status_updated_at = ?
            WHERE opportunity_id = ?
            """,
            (clean["value"], clean["said_at"], opportunity_id),
        )
        conn.execute(
            """
            UPDATE applications
            SET current_stage = ?
            WHERE opportunity_id = ?
            """,
            (clean["value"], opportunity_id),
        )

    channel = payload.get("channel") or {
        "email": "email",
        "calendar": "video",
        "user_chat": "phone",
        "portal": "email",
        "application": "email",
        "call_log": "phone",
    }[clean["source_type"]]
    if channel not in CHANNELS:
        raise FactError(f"channel must be one of: {', '.join(CHANNELS)}.")
    direction = payload.get("direction") or ("inbound" if clean["said_by"] == "counterparty" else "outbound")
    if direction not in DIRECTIONS:
        raise FactError(f"direction must be one of: {', '.join(DIRECTIONS)}.")
    summary = str(payload.get("summary") or f"{clean['fact_type']}={clean['value']}").strip()
    if not summary:
        raise FactError("summary cannot be empty.")
    person_id = payload.get("person_id")
    outcome = payload.get("outcome")
    follow_up_due = payload.get("follow_up_due")
    networking = 1 if payload.get("counts_as_networking_touch") else 0
    interaction = conn.execute(
        """
        INSERT INTO interactions (
            opportunity_id, person_id, occurred_at, channel, direction, summary,
            source_ref, outcome, follow_up_due, counts_as_networking_touch
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            opportunity_id,
            person_id,
            clean["said_at"],
            channel,
            direction,
            summary,
            clean["source_ref"],
            outcome,
            follow_up_due,
            networking,
        ),
    )
    interaction_id = int(interaction.lastrowid)
    _enqueue(conn, "facts", fact_id, recorded_at)
    _enqueue(conn, "interactions", interaction_id, recorded_at)
    _enqueue(conn, "opportunities", opportunity_id, recorded_at)
    return fact_id


def record_fact(db_path: str | Path, payload: dict) -> dict:
    """Validate and commit one fact. Returns ids and the backup path."""
    clean = validate_fact(payload)
    opportunity_id = payload.get("opportunity_id")
    if opportunity_id is None:
        raise FactError("opportunity_id is required.")
    opportunity_id = int(opportunity_id)
    path = Path(db_path)
    if not path.exists():
        raise FactError(f"Database does not exist: {path}")

    with WriteLock(path):
        backup = backup_database(path)
        conn = connect(path)
        try:
            found = conn.execute(
                "SELECT opportunity_id FROM opportunities WHERE opportunity_id = ?",
                (opportunity_id,),
            ).fetchone()
            if found is None:
                raise FactError(f"No opportunity with id {opportunity_id}.")
            conn.execute("BEGIN IMMEDIATE")
            fact_id = _insert_fact_bundle(conn, opportunity_id, clean, payload)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    return {
        "fact_id": fact_id,
        "opportunity_id": opportunity_id,
        "backup": None if backup is None else str(backup),
        "fact_type": clean["fact_type"],
        "value": clean["value"],
    }


def create_opportunity(db_path: str | Path, fields: dict, provenance: dict) -> dict:
    """Insert an opportunity and its opening status fact under the write lock.

    The opening fact is the only place a status is written. Pass provenance
    for that first statement (usually status=discovered).
    """
    required = ("company_id", "title")
    for key in required:
        if not fields.get(key):
            raise FactError(f"{key} is required to create an opportunity.")
    opening = dict(provenance)
    opening.setdefault("fact_type", "status")
    opening.setdefault("value", "discovered")
    if opening.get("fact_type") != "status":
        raise FactError("The opening fact for a new opportunity must be a status.")
    clean = validate_fact(opening)
    path = Path(db_path)
    if not path.exists():
        raise FactError(f"Database does not exist: {path}")

    with WriteLock(path):
        backup = backup_database(path)
        conn = connect(path)
        try:
            company_id = int(fields["company_id"])
            company = conn.execute(
                "SELECT company_id FROM companies WHERE company_id = ?",
                (company_id,),
            ).fetchone()
            if company is None:
                raise FactError(f"No company with id {company_id}.")
            conn.execute("BEGIN IMMEDIATE")
            cur = conn.execute(
                """
                INSERT INTO opportunities (
                    company_id, title, location, work_mode, comp_listed, url, posted_date,
                    status, status_updated_at, skills_fit, experience_fit, overall_fit,
                    fit_notes, owner, discovery_source
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    company_id,
                    str(fields["title"]).strip(),
                    fields.get("location"),
                    fields.get("work_mode"),
                    fields.get("comp_listed"),
                    fields.get("url"),
                    fields.get("posted_date"),
                    clean["value"],
                    clean["said_at"],
                    fields.get("skills_fit"),
                    fields.get("experience_fit"),
                    fields.get("overall_fit"),
                    fields.get("fit_notes"),
                    fields.get("owner"),
                    fields.get("discovery_source") or "user",
                ),
            )
            opportunity_id = int(cur.lastrowid)
            fact_id = _insert_fact_bundle(conn, opportunity_id, clean, opening)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    return {
        "opportunity_id": opportunity_id,
        "fact_id": fact_id,
        "backup": None if backup is None else str(backup),
        "status": clean["value"],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Record one sourced fact in jobs.db.")
    parser.add_argument("--db", required=True, help="Path to the SQLite database.")
    parser.add_argument("--opportunity-id", required=True, type=int)
    parser.add_argument("--fact-type", required=True)
    parser.add_argument("--value", required=True)
    parser.add_argument("--said-by", required=True)
    parser.add_argument("--source-type", required=True)
    parser.add_argument("--source-ref", required=True)
    parser.add_argument("--said-at", default=None)
    parser.add_argument("--recorded-by", default="bot")
    parser.add_argument("--summary", default=None)
    parser.add_argument("--channel", default=None)
    parser.add_argument("--direction", default=None)
    parser.add_argument("--person-id", type=int, default=None)
    parser.add_argument("--outcome", default=None)
    parser.add_argument("--follow-up-due", default=None)
    parser.add_argument("--networking-touch", action="store_true")
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    payload = {
        "opportunity_id": args.opportunity_id,
        "fact_type": args.fact_type,
        "value": args.value,
        "said_by": args.said_by,
        "source_type": args.source_type,
        "source_ref": args.source_ref,
        "said_at": args.said_at,
        "recorded_by": args.recorded_by,
        "summary": args.summary,
        "channel": args.channel,
        "direction": args.direction,
        "person_id": args.person_id,
        "outcome": args.outcome,
        "follow_up_due": args.follow_up_due,
        "counts_as_networking_touch": args.networking_touch,
    }
    try:
        result = record_fact(args.db, payload)
    except FactError as exc:
        print(f"REFUSED {exc}", file=sys.stderr)
        return 2
    except sqlite3.IntegrityError as exc:
        print(f"REFUSED database constraint: {exc}", file=sys.stderr)
        return 2
    if args.as_json:
        print(json.dumps(result))
    else:
        print(
            f"FACT {result['fact_id']} opportunity={result['opportunity_id']} "
            f"{result['fact_type']}={result['value']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
