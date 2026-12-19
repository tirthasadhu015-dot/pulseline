import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from app import create_app


class TestConfig:
    SECRET_KEY = "test-secret"
    DATABASE_PATH = ""
    DEBUG = True
    TESTING = True
    ADMIN_USERNAME = ""
    ADMIN_PASSWORD = ""
    GNANI_WEBHOOK_SECRET = ""
    LLM_FALLBACK_URL = ""
    LLM_FALLBACK_API_KEY = ""
    PILOT_HELPLINE = ""


class BookingFlowTests(unittest.TestCase):
    def setUp(self):
        self.database_path = Path(__file__).with_name(f".test-{uuid4().hex}.sqlite3")
        config = type("Config", (TestConfig,), {"DATABASE_PATH": str(self.database_path)})
        self.app = create_app(config)
        self.client = self.app.test_client()
        self.origin = (23.70, 87.29)
        with self.app.app_context():
            from db.connection import get_db

            db = get_db()
            db.executemany(
                """INSERT INTO hospitals (name, tier, commission_rate, latitude, longitude)
                   VALUES (?, ?, ?, ?, ?)""",
                [
                    ("Affordable Near", "affordable", 0.0, 23.701, 87.29),
                    ("Affordable Far", "affordable", 0.0, 23.72, 87.29),
                    ("Government Near", "government", 0.0, 23.7001, 87.29),
                    ("Private Near", "private", 1.5, 23.7002, 87.29),
                ],
            )
            db.commit()
            self.provider_ids = [
                self._create_provider(db, "Affordable Near"),
                self._create_provider(db, "Affordable Far"),
                self._create_provider(db, "Government Near"),
                self._create_provider(db, "Private Near", tier="private"),
            ]
            db.commit()

    def tearDown(self):
        self.database_path.unlink(missing_ok=True)

    @staticmethod
    def _create_provider(db, facility_name, tier="affordable"):
        facility_type = "private"
        commission = 1.5
        if tier == "government":
            facility_type, commission = "government", 0.0
        cursor = db.execute(
            """INSERT INTO providers
               (facility_name, provider_kind, username, password_hash, facility_type,
                tier, commission_rate, verification_status)
               VALUES (?, 'hospital', ?, 'not-used-in-test', ?, ?, ?, 'approved')""",
            (facility_name, f"provider-{facility_name.lower().replace(' ', '-')}", facility_type, tier, commission),
        )
        provider_id = cursor.lastrowid
        db.execute("UPDATE hospitals SET provider_id = ? WHERE name = ?", (provider_id, facility_name))
        return provider_id

    def _post_call(self, call_id, preferred_tier=None):
        payload = {
            "call_id": call_id,
            "patient_phone": "+919876543210",
            "from_number": "+911234000999",
            "seat_confirmed": "yes",
            "language": "en",
            "symptoms": "fever",
            "location_text": "Pandaveswar",
            "preferred_tier": preferred_tier,
        }
        with patch("services.gnani_webhook.geocode_address", return_value=self.origin):
            return self.client.post("/webhooks/gnani-call", json=payload)

    def _provider_client(self, provider_id):
        with self.client.session_transaction() as session:
            session.clear()
            session["account_type"] = "provider"
            session["account_id"] = provider_id
            session["_csrf_token"] = "csrf-test-token"
        return {"X-CSRF-Token": "csrf-test-token"}

    def test_duplicate_webhook_creates_one_booking_and_preserves_patient_phone(self):
        first = self._post_call("duplicate-call")
        duplicate = self._post_call("duplicate-call")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(first.get_json()["duplicate"])
        self.assertTrue(duplicate.get_json()["duplicate"])
        with self.app.app_context():
            from db.connection import get_db

            db = get_db()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM calls").fetchone()[0], 1)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0], 1)
            call = db.execute("SELECT patient_phone, patient_mobile, from_number FROM calls").fetchone()
            booking = db.execute("SELECT patient_phone FROM bookings").fetchone()
            self.assertEqual(call["patient_phone"], "+919876543210")
            self.assertEqual(call["patient_mobile"], "+919876543210")
            self.assertEqual(call["from_number"], "+911234000999")
            self.assertEqual(booking["patient_phone"], "+919876543210")

    def test_preference_and_default_fallback_build_expected_candidate_orders(self):
        preferred = self._post_call("preferred-call", "government")
        default = self._post_call("default-call")
        self.assertEqual(preferred.status_code, 200)
        self.assertEqual(default.status_code, 200)
        with self.app.app_context():
            from db.connection import get_db

            db = get_db()
            preferred_id = preferred.get_json()["booking_id"]
            default_id = default.get_json()["booking_id"]
            preferred_first = db.execute(
                """SELECT h.name FROM booking_candidates c JOIN hospitals h ON h.id=c.hospital_id
                   WHERE c.booking_id=? ORDER BY c.position LIMIT 1""",
                (preferred_id,),
            ).fetchone()[0]
            default_order = [row[0] for row in db.execute(
                """SELECT h.name FROM booking_candidates c JOIN hospitals h ON h.id=c.hospital_id
                   WHERE c.booking_id=? ORDER BY c.position""",
                (default_id,),
            )]
            self.assertEqual(preferred_first, "Government Near")
            self.assertEqual(default_order[:2], ["Affordable Near", "Affordable Far"])
            self.assertEqual(default_order[2], "Government Near")

    def test_provider_pass_escalates_and_next_provider_can_claim(self):
        response = self._post_call("pass-flow")
        self.assertEqual(response.status_code, 200)
        booking_id = response.get_json()["booking_id"]

        headers = self._provider_client(self.provider_ids[0])
        passed = self.client.post(f"/provider/api/bookings/{booking_id}/pass", headers=headers)
        self.assertEqual(passed.status_code, 200)
        self.assertEqual(passed.get_json()["next_hospital"], "Affordable Far")

        self._provider_client(self.provider_ids[1])
        dashboard = self.client.get("/provider/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Affordable Far", dashboard.data)
        claimed = self.client.post(f"/provider/api/bookings/{booking_id}/claim", headers=headers)
        self.assertEqual(claimed.status_code, 200)
        self.assertEqual(claimed.get_json()["status"], "claimed")

    def test_provider_can_claim_current_offer(self):
        response = self._post_call("claim-flow")
        booking_id = response.get_json()["booking_id"]
        headers = self._provider_client(self.provider_ids[0])
        claimed = self.client.post(f"/provider/api/bookings/{booking_id}/claim", headers=headers)
        self.assertEqual(claimed.status_code, 200)
        self.assertEqual(claimed.get_json()["status"], "claimed")

    def test_provider_dashboard_does_not_repeat_commission_disclosure(self):
        self._provider_client(self.provider_ids[0])
        response = self.client.get("/provider/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("commission", response.get_data(as_text=True).lower())


if __name__ == "__main__":
    unittest.main()
