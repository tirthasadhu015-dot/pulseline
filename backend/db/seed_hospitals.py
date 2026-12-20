"""Seed illustrative facilities around Pandaveswar and Asansol into SQLite."""

import sqlite3
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT = BACKEND_DIR.parent
SCHEMA_PATH = BACKEND_DIR / "db" / "schema.sql"
load_dotenv(ROOT / ".env")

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
        "address": "Pandabeswar, Paschim Bardhaman, West Bengal",
        "phone": None,
    },
    {
        "name": "Asansol District Hospital",
        "tier": "government",
        "commission_rate": 0.0,
        "latitude": 23.6830,
        "longitude": 86.9915,
        "address": "Asansol, Paschim Bardhaman, West Bengal",
        "phone": "0341-2302388",
    },
    {
        "name": "VijaySudha Healthcare, Pandaveswar",
        "tier": "affordable",
        "commission_rate": 0.0,
        "latitude": 23.7060,
        "longitude": 87.2890,
        "address": "Pandaveswar, Paschim Bardhaman, West Bengal",
        "phone": "+91 9883148640",
    },
    {
        "name": "Healthworld Hospitals, Asansol",
        "tier": "private",
        "commission_rate": 1.5,
        "latitude": 23.6817,
        "longitude": 86.9737,
        "address": "Asansol, Paschim Bardhaman, West Bengal",
        "phone": None,
    },
]


def seed(database_path: str | Path | None = None) -> None:
    """Create the schema if needed and idempotently insert the sample facilities."""
    if database_path:
        path = Path(database_path)
        if not path.is_absolute():
            path = ROOT / path
    else:
        path = Path(os.getenv("DATABASE_PATH", str(ROOT / "instance" / "pulseline.sqlite3")))
        if not path.is_absolute():
            path = ROOT / path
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
        if "address" not in columns:
            connection.execute("ALTER TABLE hospitals ADD COLUMN address TEXT")
        connection.executemany(
            """INSERT INTO hospitals
               (name, tier, commission_rate, latitude, longitude, address, phone)
               SELECT :name, :tier, :commission_rate, :latitude, :longitude, :address, :phone
               WHERE NOT EXISTS (SELECT 1 FROM hospitals WHERE name = :name)""",
            FACILITIES,
        )
        connection.executemany(
            """UPDATE hospitals SET address = :address
               WHERE name = :name AND (address IS NULL OR trim(address) = '')""",
            FACILITIES,
        )
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    configured_path = Path(
        os.getenv("DATABASE_PATH", str(ROOT / "instance" / "pulseline.sqlite3"))
    )
    if not configured_path.is_absolute():
        configured_path = ROOT / configured_path
    seed(configured_path)
    print(f"Seeded sample facilities into {configured_path.resolve()}")
