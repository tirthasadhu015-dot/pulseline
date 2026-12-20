"""SQLite connection and schema setup helpers."""

import sqlite3
from pathlib import Path

from flask import current_app, g


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        database_path = Path(current_app.config["DATABASE_PATH"])
        database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error=None) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    connection = get_db()
    connection.executescript(schema_path.read_text(encoding="utf-8"))
    # Keep databases created from the earlier schema usable during this rollout.
    call_columns = {row[1] for row in connection.execute("PRAGMA table_info(calls)")}
    for column, declaration in (
        ("channel", "TEXT NOT NULL DEFAULT 'voice'"),
        ("patient_phone", "TEXT"),
        ("from_number", "TEXT"),
        ("seat_confirmed", "TEXT"),
        ("language", "TEXT"),
        ("symptoms", "TEXT"),
        ("location_text", "TEXT"),
        ("voice_provider", "TEXT"),
        ("tts_status", "TEXT"),
        ("audio_cache_hit", "INTEGER"),
    ):
        if column not in call_columns:
            connection.execute(f"ALTER TABLE calls ADD COLUMN {column} {declaration}")
    hospital_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(hospitals)")
    }
    if "provider_id" not in hospital_columns:
        connection.execute(
            "ALTER TABLE hospitals ADD COLUMN provider_id INTEGER REFERENCES providers(id)"
        )
    if "address" not in hospital_columns:
        connection.execute("ALTER TABLE hospitals ADD COLUMN address TEXT")
    candidate_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(booking_candidates)")
    }
    if "completed_at" not in candidate_columns:
        connection.execute("ALTER TABLE booking_candidates ADD COLUMN completed_at TEXT")
    _migrate_bookings(connection)
    booking_columns = {row[1] for row in connection.execute("PRAGMA table_info(bookings)")}
    if "urgency_level" not in booking_columns:
        connection.execute("ALTER TABLE bookings ADD COLUMN urgency_level TEXT")
    connection.commit()


def _migrate_bookings(connection: sqlite3.Connection) -> None:
    columns = {row[1] for row in connection.execute("PRAGMA table_info(bookings)")}
    table_sql = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'bookings'"
    ).fetchone()[0]
    requires_rebuild = (
        not {"channel", "patient_name", "expires_at", "request_status"}.issubset(columns)
        or "web_direct" not in table_sql
    )
    if not requires_rebuild:
        return

    select_columns = {
        "id": "id",
        "call_id": "call_id",
        "channel": "channel" if "channel" in columns else "'voice'",
        "patient_name": "patient_name" if "patient_name" in columns else "NULL",
        "patient_phone": "patient_phone",
        "urgency_level": "urgency_level" if "urgency_level" in columns else "NULL",
        "language": "language",
        "symptoms": "symptoms",
        "location_text": "location_text",
        "preferred_tier": "preferred_tier",
        "status": "status",
        "active_hospital_id": "active_hospital_id",
        "expires_at": "expires_at" if "expires_at" in columns else "NULL",
        "request_status": "request_status" if "request_status" in columns else "NULL",
        "created_at": "created_at",
        "updated_at": "updated_at",
    }
    column_names = ", ".join(select_columns)
    source_names = ", ".join(select_columns.values())
    connection.execute("PRAGMA foreign_keys = OFF")
    connection.execute("PRAGMA legacy_alter_table = ON")
    try:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("ALTER TABLE bookings RENAME TO bookings_legacy_migration")
        connection.execute(
            """CREATE TABLE bookings (
                id INTEGER PRIMARY KEY,
                call_id TEXT NOT NULL UNIQUE REFERENCES calls(call_id) ON DELETE CASCADE,
                channel TEXT NOT NULL DEFAULT 'voice' CHECK (channel IN
                    ('voice', 'web', 'demo', 'web_direct', 'tollfree_forwarded', 'web_call_request')),
                patient_name TEXT,
                patient_phone TEXT NOT NULL,
                urgency_level TEXT,
                language TEXT NOT NULL CHECK (language IN ('bn', 'hi', 'en')),
                symptoms TEXT NOT NULL DEFAULT '',
                location_text TEXT NOT NULL,
                preferred_tier TEXT CHECK (preferred_tier IS NULL OR preferred_tier IN
                    ('affordable', 'government', 'private')),
                status TEXT NOT NULL DEFAULT 'offered' CHECK (status IN ('offered', 'claimed', 'exhausted')),
                active_hospital_id INTEGER REFERENCES hospitals(id),
                expires_at TEXT,
                request_status TEXT CHECK (request_status IS NULL OR request_status IN
                    ('pending_claim', 'claimed', 'passed', 'expired', 'completed')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        connection.execute(
            f"INSERT INTO bookings ({column_names}) SELECT {source_names} FROM bookings_legacy_migration"
        )
        connection.execute("DROP TABLE bookings_legacy_migration")
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.execute("PRAGMA legacy_alter_table = OFF")
        connection.execute("PRAGMA foreign_keys = ON")
