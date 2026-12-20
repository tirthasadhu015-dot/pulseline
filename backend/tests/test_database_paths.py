import os
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.db.seed_hospitals import seed


class DatabasePathTests(unittest.TestCase):
    def test_seed_uses_configured_database_path(self):
        database_path = Path(__file__).with_name(".test-configured-seed.sqlite3")
        database_path.unlink(missing_ok=True)
        try:
            with patch.dict(os.environ, {"DATABASE_PATH": str(database_path)}):
                seed()

            connection = sqlite3.connect(database_path)
            try:
                names = {
                    row[0]
                    for row in connection.execute("SELECT name FROM hospitals")
                }
            finally:
                connection.close()
            self.assertIn("Pandabeswar Block Primary Health Centre", names)
            self.assertIn("Asansol District Hospital", names)
        finally:
            database_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
