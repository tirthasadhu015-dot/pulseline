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
    candidate_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(booking_candidates)")
    }
    if "completed_at" not in candidate_columns:
        connection.execute("ALTER TABLE booking_candidates ADD COLUMN completed_at TEXT")
    booking_columns = {
        row[1] for row in connection.execute("PRAGMA table_info(bookings)")
    }
    if "channel" not in booking_columns:
        connection.execute("ALTER TABLE bookings ADD COLUMN channel TEXT NOT NULL DEFAULT 'voice'")
    connection.commit()
