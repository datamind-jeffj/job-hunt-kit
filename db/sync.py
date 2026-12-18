"""Offline-first sync between the bot database and the laptop database.

status   — print the pending queue count
offline  — remind the user when the laptop cannot be reached
prepare  — write an idempotent SQL upsert batch from pending queue rows
apply    — back up the laptop database, apply the batch, check integrity
ack      — mark the bot queue synced and print row counts from both sides
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from db.constants import SYNC_TABLES  # noqa: E402
from db.record_fact import backup_database  # noqa: E402
from db.schema_tools import connect, init_database, table_counts  # noqa: E402
from jobhunt_lib.clock import iso  # noqa: E402

REMINDER = (
    "You have {count} unsynced updates queued—log into your laptop when you're back "
    "so I can sync your local database and HTML dashboard."
)


def enqueue(conn: sqlite3.Connection, entity_type: str, entity_id: object, queued_at: str | None = None) -> None:
    conn.execute(
        """
        INSERT INTO sync_queue (entity_type, entity_id, content_hash, queued_at, status)
        VALUES (?, ?, NULL, ?, 'pending')
        """,
        (entity_type, str(entity_id), queued_at or iso()),
    )


def enqueue_all(db_path: str | Path) -> int:
    """Queue every current row so a fresh laptop can be rebuilt from the batch."""
    conn = connect(db_path)
    stamp = iso()
    added = 0
    try:
        conn.execute("BEGIN IMMEDIATE")
        for table, pk_cols in SYNC_TABLES:
            if table == "sync_queue":
                continue
            cols = ", ".join(f'"{col}"' for col in pk_cols)
            rows = conn.execute(f'SELECT {cols} FROM "{table}"').fetchall()
            for row in rows:
                entity_id = ":".join(str(row[col]) for col in pk_cols)
                enqueue(conn, table, entity_id, stamp)
                added += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return added


def pending_count(conn: sqlite3.Connection) -> int:
    return int(conn.execute("SELECT COUNT(*) FROM sync_queue WHERE status = 'pending'").fetchone()[0])


def _sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        text = f"{value:.6f}".rstrip("0").rstrip(".")
        return text if text not in {"", "-"} else "0"
    text = str(value).replace("'", "''")
    return f"'{text}'"


def _hash_row(values: dict) -> str:
    normalized = {}
    for key, value in values.items():
        if isinstance(value, float):
            normalized[key] = round(value, 4)
        else:
            normalized[key] = value
    raw = json.dumps(normalized, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _upsert_statement(table: str, pk_cols: tuple[str, ...], columns: list[str], values: dict) -> str:
    col_sql = ", ".join(_quote_ident(col) for col in columns)
    val_sql = ", ".join(_sql_literal(values[col]) for col in columns)
    assignments = ", ".join(
        f"{_quote_ident(col)}=excluded.{_quote_ident(col)}" for col in columns if col not in pk_cols
    )
    conflict = ", ".join(_quote_ident(col) for col in pk_cols)
    if assignments:
        action = f"DO UPDATE SET {assignments}"
    else:
        action = "DO NOTHING"
    return (
        f"INSERT INTO {_quote_ident(table)} ({col_sql}) VALUES ({val_sql}) "
        f"ON CONFLICT({conflict}) {action};"
    )


def prepare_batch(db_path: str | Path, out_path: str | Path) -> dict:
    conn = connect(db_path)
    try:
        pending = conn.execute(
            """
            SELECT queue_id, entity_type, entity_id
            FROM sync_queue
            WHERE status = 'pending'
            ORDER BY queue_id
            """
        ).fetchall()
        pk_by_table = {table: pk for table, pk in SYNC_TABLES}
        grouped: dict[tuple[str, str], list[int]] = {}
        for row in pending:
            grouped.setdefault((row["entity_type"], row["entity_id"]), []).append(row["queue_id"])

        statements: list[str] = [
            "-- job-hunt-kit sync batch",
            f"-- generated_at: {iso()}",
            "PRAGMA foreign_keys = OFF;",
            "BEGIN;",
        ]
        emitted = 0
        for table, _pk in SYNC_TABLES:
            if table == "sync_queue":
                continue
            columns = [info[1] for info in conn.execute(f"PRAGMA table_info({_quote_ident(table)})")]
            pk_cols = pk_by_table[table]
            wanted = {
                entity_id: queue_ids
                for (entity_type, entity_id), queue_ids in grouped.items()
                if entity_type == table
            }
            if not wanted:
                continue
            rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
            for row in rows:
                entity_id = ":".join(str(row[col]) for col in pk_cols)
                if entity_id not in wanted:
                    continue
                values = {col: row[col] for col in columns}
                digest = _hash_row(values)
                statements.append(_upsert_statement(table, pk_cols, columns, values))
                emitted += 1
                for queue_id in wanted[entity_id]:
                    conn.execute(
                        "UPDATE sync_queue SET content_hash = ? WHERE queue_id = ?",
                        (digest, queue_id),
                    )
        # Copy the queue itself so both databases report the same row counts.
        queue_columns = [info[1] for info in conn.execute('PRAGMA table_info("sync_queue")')]
        for row in conn.execute('SELECT * FROM "sync_queue"').fetchall():
            values = {col: row[col] for col in queue_columns}
            statements.append(
                _upsert_statement("sync_queue", pk_by_table["sync_queue"], queue_columns, values)
            )
            emitted += 1
        conn.commit()
        statements.append("COMMIT;")
        destination = Path(out_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text("\n".join(statements) + "\n", encoding="utf-8")
        if not destination.is_file() or destination.stat().st_size == 0:
            raise RuntimeError(f"Sync batch did not land at {destination}.")
        return {"out": str(destination), "statements": emitted, "pending": len(pending)}
    finally:
        conn.close()


def _counts_table(left: dict[str, int], right: dict[str, int]) -> str:
    names = sorted(set(left) | set(right))
    header = f"{'table':<28} {'bot_db':>8} {'laptop_db':>10}"
    lines = ["SYNCRESULT", header, "-" * len(header)]
    mismatch = False
    for name in names:
        bot_count = left.get(name, 0)
        laptop_count = right.get(name, 0)
        if bot_count != laptop_count:
            mismatch = True
        lines.append(f"{name:<28} {bot_count:8d} {laptop_count:10d}")
    lines.append("MATCH" if not mismatch else "MISMATCH")
    return "\n".join(lines), mismatch


def apply_batch(bot_db: str | Path, target_db: str | Path, batch_path: str | Path) -> str:
    target = Path(target_db)
    batch = Path(batch_path)
    if not batch.is_file():
        raise FileNotFoundError(batch)
    if not target.exists():
        init_database(target)
    backup = backup_database(target)
    script = batch.read_text(encoding="utf-8")
    conn = sqlite3.connect(target)
    try:
        conn.executescript(script)
        conn.execute("PRAGMA foreign_keys = ON")
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Integrity check failed: {integrity}")
        fk_errors = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_errors:
            raise RuntimeError(f"Foreign key check failed: {fk_errors[:5]}")
    finally:
        conn.close()
    if not target.is_file() or target.stat().st_size <= 0:
        raise RuntimeError(f"Target database missing after apply: {target}")
    bot = connect(bot_db)
    laptop = connect(target)
    try:
        report, mismatch = _counts_table(table_counts(bot), table_counts(laptop))
    finally:
        bot.close()
        laptop.close()
    if mismatch:
        raise RuntimeError(report + f"\nBackup of the previous laptop database: {backup}")
    return report


def acknowledge(bot_db: str | Path, target_db: str | Path | None = None) -> str:
    conn = connect(bot_db)
    try:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute(
            """
            UPDATE sync_queue
            SET status = 'synced', synced_at = ?
            WHERE status = 'pending'
            """,
            (iso(),),
        )
        conn.commit()
        bot_counts = table_counts(conn)
    finally:
        conn.close()
    if target_db is None:
        lines = ["SYNCRESULT", f"{'table':<28} {'bot_db':>8}"]
        for name in sorted(bot_counts):
            lines.append(f"{name:<28} {bot_counts[name]:8d}")
        return "\n".join(lines)
    laptop = connect(target_db)
    try:
        report, mismatch = _counts_table(bot_counts, table_counts(laptop))
    finally:
        laptop.close()
    if mismatch:
        raise RuntimeError(report)
    return report


def cmd_status(db_path: str | Path) -> str:
    conn = connect(db_path)
    try:
        count = pending_count(conn)
    finally:
        conn.close()
    return f"PENDING {count}"


def cmd_offline(db_path: str | Path) -> str:
    conn = connect(db_path)
    try:
        count = pending_count(conn)
    finally:
        conn.close()
    banner = [
        "OFFLINE REMINDER",
        REMINDER.format(count=count) if count else "Laptop unreachable. The sync queue is empty.",
    ]
    return "\n".join(banner)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sync the bot database to the laptop database.")
    parser.add_argument("--db", required=True, help="Bot-side jobs.db.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status")
    sub.add_parser("offline")

    prepare = sub.add_parser("prepare")
    prepare.add_argument("--out", required=True)

    apply = sub.add_parser("apply")
    apply.add_argument("--target", required=True)
    apply.add_argument("--batch", required=True)

    ack = sub.add_parser("ack")
    ack.add_argument("--target", default=None)

    sub.add_parser("enqueue-all")

    args = parser.parse_args(argv)
    try:
        if args.command == "status":
            print(cmd_status(args.db))
        elif args.command == "offline":
            print(cmd_offline(args.db))
        elif args.command == "prepare":
            result = prepare_batch(args.db, args.out)
            print(
                f"PREPARED {result['statements']} upserts from {result['pending']} pending rows -> {result['out']}"
            )
        elif args.command == "apply":
            print(apply_batch(args.db, args.target, args.batch))
        elif args.command == "ack":
            print(acknowledge(args.db, args.target))
        elif args.command == "enqueue-all":
            added = enqueue_all(args.db)
            print(f"QUEUED {added}")
        else:
            parser.error("unknown command")
    except Exception as exc:
        print(f"SYNC FAILED {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
