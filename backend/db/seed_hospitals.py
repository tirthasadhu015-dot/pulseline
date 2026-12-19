"""Seed illustrative facilities around Pandaveswar and Asansol into SQLite."""

import sqlite3
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT = BACKEND_DIR.parent
SCHEMA_PATH = BACKEND_DIR / "db" / "schema.sql"

# Coordinates are approximate map pins for development and must be checked before
# using this seed data to direct real patients. A tier is a routing category, not
# a claim about a facility's current prices or eligibility.
FACILITIES = [
    {
        "name": "Pandabeswar Block Primary Health Centre",
        "tier": "government",
        "commission_rate": 0.0,
        "latitude": 23.7085,
        "longitude": 87.2862,
        "phone": None,
    },
    {
        "name": "Asansol District Hospital",
        "tier": "government",
        "commission_rate": 0.0,
        "latitude": 23.6830,
        "longitude": 86.9915,
        "phone": "0341-2302388",
    },
    {
        "name": "VijaySudha Healthcare, Pandaveswar",
        "tier": "affordable",
        "commission_rate": 0.0,
        "latitude": 23.7060,
        "longitude": 87.2890,
        "phone": "+91 9883148640",
    },
    {
        "name": "Healthworld Hospitals, Asansol",
        "tier": "private",
        "commission_rate": 1.5,
        "latitude": 23.6817,
        "longitude": 86.9737,
        "phone": None,
    },
]


def seed(database_path: str | Path | None = None) -> None:
    """Create the schema if needed and idempotently insert the sample facilities."""
    path = Path(database_path) if database_path else ROOT / "instance" / "pulseline.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path)
    try:
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(hospitals)")
        }
        if "commission_rate" not in columns:
            connection.execute(
                "ALTER TABLE hospitals ADD COLUMN commission_rate REAL NOT NULL DEFAULT 0.0"
            )
        connection.executemany(
            """INSERT INTO hospitals
               (name, tier, commission_rate, latitude, longitude, phone)
               SELECT :name, :tier, :commission_rate, :latitude, :longitude, :phone
               WHERE NOT EXISTS (SELECT 1 FROM hospitals WHERE name = :name)""",
            FACILITIES,
        )
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    seed()
    print(f"Seeded sample facilities into {ROOT / 'instance' / 'pulseline.sqlite3'}")
