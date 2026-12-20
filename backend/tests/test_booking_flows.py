import unittest
import re
from html.parser import HTMLParser
from pathlib import Path
import shutil
import subprocess
from unittest.mock import patch
from uuid import uuid4

from backend.app import create_app


class PageElements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.forms = []
        self.buttons = []
        self.scripts = []
        self._script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        elif tag == "form":
            self.forms.append((attrs.get("action", ""), attrs.get("method", "get").upper()))
        elif tag == "button":
            self.buttons.append(attrs)
        elif tag == "script":
            self._script = []

    def handle_data(self, data):
        if self._script is not None:
            self._script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append("".join(self._script))
            self._script = None


class TestConfig:
    SECRET_KEY = "test-secret"
    DATABASE_PATH = ""
    DEBUG = True
    TESTING = True
    ADMIN_USERNAME = "test-admin"
    ADMIN_PASSWORD = "test-admin-password"
    SESSION_COOKIE_SECURE = False
    GNANI_WEBHOOK_SECRET = ""
    LLM_FALLBACK_URL = ""
    LLM_FALLBACK_API_KEY = ""
    PILOT_HELPLINE = ""
    DEMO_MODE = False


class BookingFlowTests(unittest.TestCase):
    def setUp(self):
        self.database_path = Path(__file__).with_name(f".test-{uuid4().hex}.sqlite3")
        config = type("Config", (TestConfig,), {"DATABASE_PATH": str(self.database_path)})
        self.app = create_app(config)
        self.client = self.app.test_client()
        self.origin = (23.70, 87.29)
        with self.app.app_context():
            from backend.db.connection import get_db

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
        with patch("backend.services.gnani_webhook.geocode_address", return_value=self.origin):
            return self.client.post("/webhooks/gnani-call", json=payload)

    def _provider_client(self, provider_id):
        with self.client.session_transaction() as session:
            session.clear()
            session["account_type"] = "provider"
            session["account_id"] = provider_id
            session["_csrf_token"] = "csrf-test-token"
        return {"X-CSRF-Token": "csrf-test-token"}

    @staticmethod
    def _token_from(response):
        match = re.search(
            r'name="csrf_token" value="([^"]+)"', response.get_data(as_text=True)
        )
        if not match:
            raise AssertionError("Rendered page did not contain a CSRF form token")
        return match.group(1)

    def test_csrf_tokens_cover_valid_missing_invalid_and_auth_transitions(self):
        user_page = self.client.get("/register/user")
        user_token = self._token_from(user_page)
        missing = self.client.post(
            "/register/user", data={"name": "Test User", "username": "token-user", "password": "long-test-password"}
        )
        invalid = self.client.post(
            "/register/user",
            data={"csrf_token": "wrong-token", "name": "Test User", "username": "token-user", "password": "long-test-password"},
        )
        self.assertEqual(missing.status_code, 400)
        self.assertEqual(invalid.status_code, 400)
        registered = self.client.post(
            "/register/user",
            data={"csrf_token": user_token, "name": "Test User", "username": "token-user", "password": "long-test-password"},
        )
        self.assertEqual(registered.status_code, 302)

        login_page = self.client.get("/login")
        login_token = self._token_from(login_page)
        failed_login = self.client.post(
            "/login", data={"csrf_token": login_token, "username": "token-user", "password": "wrong-password"}
        )
        self.assertEqual(failed_login.status_code, 401)
        with self.client.session_transaction() as session:
            self.assertEqual(session["_csrf_token"], login_token)
        logged_in = self.client.post(
            "/login", data={"csrf_token": login_token, "username": "token-user", "password": "long-test-password"}
        )
        self.assertEqual(logged_in.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(session["_csrf_token"], login_token)

        logout = self.client.post("/logout", data={"csrf_token": login_token})
        self.assertEqual(logout.status_code, 302)

    def test_admin_provider_registration_and_language_forms_accept_rendered_tokens(self):
        admin_page = self.client.get("/admin/login")
        admin_token = self._token_from(admin_page)
        failed_admin = self.client.post(
            "/admin/login", data={"csrf_token": admin_token, "username": "test-admin", "password": "wrong-password"}
        )
        self.assertEqual(failed_admin.status_code, 401)
        with self.client.session_transaction() as session:
            self.assertEqual(session["_csrf_token"], admin_token)
        admin_login = self.client.post(
            "/admin/login", data={"csrf_token": admin_token, "username": "test-admin", "password": "test-admin-password"}
        )
        self.assertEqual(admin_login.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(session["_csrf_token"], admin_token)

        self.client.post("/admin/logout", data={"csrf_token": admin_token})
        provider_page = self.client.get("/register/provider")
        provider_token = self._token_from(provider_page)
        provider = self.client.post(
            "/register/provider",
            data={"csrf_token": provider_token, "facility_name": "Token Clinic", "provider_kind": "hospital",
                  "username": "token-provider", "password": "long-test-password", "facility_type": "private",
                  "tier": "private", "commission_rate": "1.0"},
        )
        self.assertEqual(provider.status_code, 302)

        language_page = self.client.get("/login")
        language_token = self._token_from(language_page)
        language = self.client.post(
            "/user/language",
            data={"csrf_token": language_token, "language": "bn", "next": "/login"},
        )
        self.assertEqual(language.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(session["_csrf_token"], language_token)
            self.assertEqual(session["ui_language"], "bn")

    def test_admin_html_forms_accept_the_rendered_csrf_token(self):
        with self.client.session_transaction() as session:
            session["account_type"] = "admin"
            session["admin_username"] = "test-admin"
            session["_csrf_token"] = "admin-form-token"
        page = self.client.get("/admin/dashboard")
        token = self._token_from(page)
        self.assertEqual(token, "admin-form-token")

        provider_id = self.provider_ids[0]
        tier = self.client.post(
            f"/admin/providers/{provider_id}/tier",
            data={"csrf_token": token, "tier": "private"},
        )
        missing = self.client.post(
            f"/admin/providers/{provider_id}/status", data={"status": "rejected"}
        )
        self.assertEqual(tier.status_code, 302)
        self.assertEqual(missing.status_code, 400)

        status = self.client.post(
            f"/admin/providers/{provider_id}/status",
            data={"csrf_token": token, "status": "rejected"},
        )
        self.assertEqual(status.status_code, 302)

    def test_session_cookie_secure_flag_is_explicit_for_http_and_https(self):
        response = self.client.get("/login")
        set_cookie = response.headers.get("Set-Cookie", "")
        self.assertNotIn("; Secure", set_cookie)

        self.app.config["SESSION_COOKIE_SECURE"] = True
        secure_response = self.app.test_client().get("/login")
        self.assertIn("; Secure", secure_response.headers.get("Set-Cookie", ""))
        secure_response.close()
        self.app.config["SESSION_COOKIE_SECURE"] = False
        response.close()

    def test_duplicate_webhook_creates_one_booking_and_preserves_patient_phone(self):
        first = self._post_call("duplicate-call")
        duplicate = self._post_call("duplicate-call")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(duplicate.status_code, 200)
        self.assertFalse(first.get_json()["duplicate"])
        self.assertTrue(duplicate.get_json()["duplicate"])
        with self.app.app_context():
            from backend.db.connection import get_db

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
            from backend.db.connection import get_db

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
        pending_dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"status-pending_claim", pending_dashboard.data)
        passed = self.client.post(f"/provider/api/bookings/{booking_id}/pass", headers=headers)
        self.assertEqual(passed.status_code, 200)
        self.assertEqual(passed.get_json()["next_hospital"], "Affordable Far")
        passed_dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"status-passed", passed_dashboard.data)

        self._provider_client(self.provider_ids[1])
        dashboard = self.client.get("/provider/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Affordable Far", dashboard.data)
        claimed = self.client.post(f"/provider/api/bookings/{booking_id}/claim", headers=headers)
        self.assertEqual(claimed.status_code, 200)
        self.assertEqual(claimed.get_json()["status"], "claimed")
        claimed_dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"status-claimed", claimed_dashboard.data)

    def test_provider_can_claim_current_offer(self):
        response = self._post_call("claim-flow")
        booking_id = response.get_json()["booking_id"]
        headers = self._provider_client(self.provider_ids[0])
        claimed = self.client.post(f"/provider/api/bookings/{booking_id}/claim", headers=headers)
        self.assertEqual(claimed.status_code, 200)
        self.assertEqual(claimed.get_json()["status"], "claimed")
        completed = self.client.post(f"/provider/api/bookings/{booking_id}/complete", headers=headers)
        self.assertEqual(completed.status_code, 200)
        self.assertEqual(completed.get_json()["status"], "completed")
        dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"status-completed", dashboard.data)

    def test_voice_booking_persists_and_appears_unclaimed_then_assigned(self):
        created = self._post_call("provider-visibility-voice")
        self.assertEqual(created.status_code, 200)
        booking_id = created.get_json()["booking_id"]
        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            row = db.execute(
                """SELECT b.status, c.channel, bc.status AS candidate_status, h.name
                   FROM bookings b JOIN calls c ON c.call_id = b.call_id
                   JOIN booking_candidates bc ON bc.booking_id = b.id
                   JOIN hospitals h ON h.id = bc.hospital_id
                   WHERE b.id = ? AND h.provider_id = ?""",
                (booking_id, self.provider_ids[0]),
            ).fetchone()
            self.assertEqual(tuple(row[:3]), ("offered", "voice", "offered"))

        headers = self._provider_client(self.provider_ids[0])
        dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"Incoming / Unclaimed Requests", dashboard.data)
        self.assertIn(b"Assigned Bookings", dashboard.data)
        self.assertIn(f"Booking #{booking_id}".encode(), dashboard.data)
        self.assertIn(b"Call", dashboard.data)

        claimed = self.client.post(
            f"/provider/api/bookings/{booking_id}/claim", headers=headers
        )
        self.assertEqual(claimed.status_code, 200)
        dashboard_after_claim = self.client.get("/provider/dashboard")
        self.assertIn(f"Booking #{booking_id}".encode(), dashboard_after_claim.data)
        with self.app.app_context():
            from backend.db.connection import get_db

            stored = get_db().execute(
                "SELECT status FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            self.assertEqual(stored["status"], "claimed")

    def test_unlinked_new_health_request_is_visible_and_claimable_by_logged_in_provider(self):
        from werkzeug.security import generate_password_hash

        provider_id = self.provider_ids[0]
        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            db.execute(
                "UPDATE providers SET facility_name = ?, password_hash = ? WHERE id = ?",
                ("Unmatched Clinic", generate_password_hash("test-provider-pass"), provider_id),
            )
            db.commit()

        login_page = self.client.get("/login")
        login = self.client.post(
            "/login",
            data={
                "csrf_token": self._token_from(login_page),
                "account_type": "provider",
                "username": "provider-affordable-near",
                "password": "test-provider-pass",
            },
        )
        self.assertEqual(login.status_code, 302)
        landing = self.client.get("/")
        created = self.client.post(
            "/api/health-requests",
            data={
                "csrf_token": self._token_from(landing),
                "patient_name": "Unlinked Queue Example",
                "patient_phone": "+919876543210",
                "symptoms": "Persistent fever",
                "city": "Pandaveswar",
                "preferred_tier": "",
                "language": "en",
            },
        )
        self.assertEqual(created.status_code, 303)
        booking_id = int(created.headers["Location"].rsplit("/", 1)[1])
        dashboard = self.client.get("/provider/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(f"Booking #{booking_id}".encode(), dashboard.data)
        self.assertIn(b"Unlinked Queue Example", dashboard.data)

        with self.client.session_transaction() as session:
            csrf = session["_csrf_token"]
        claimed = self.client.post(
            f"/provider/api/bookings/{booking_id}/claim",
            headers={"X-CSRF-Token": csrf},
        )
        self.assertEqual(claimed.status_code, 200)
        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            row = db.execute(
                """SELECT b.status, h.provider_id FROM bookings b
                   JOIN hospitals h ON h.id = b.active_hospital_id WHERE b.id = ?""",
                (booking_id,),
            ).fetchone()
            self.assertEqual(row["status"], "claimed")
            self.assertEqual(row["provider_id"], provider_id)

    def test_provider_dashboard_does_not_repeat_commission_disclosure(self):
        self._provider_client(self.provider_ids[0])
        response = self.client.get("/provider/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("commission", response.get_data(as_text=True).lower())

    def test_admin_dashboard_role_protection_verification_and_tier_audit(self):
        self.assertEqual(self.client.get("/admin/dashboard").status_code, 302)
        with self.client.session_transaction() as session:
            session.clear()
            session["account_type"] = "admin"
            session["admin_username"] = "test-admin"
            session["_csrf_token"] = "csrf-test-token"

        dashboard = self.client.get("/admin/dashboard")
        self.assertEqual(dashboard.status_code, 200)
        self.assertIn(b"Facility verification and tier audit", dashboard.data)
        for tier in (b"Affordable", b"Government", b"Private"):
            self.assertIn(tier, dashboard.data)

        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            db.execute(
                "UPDATE providers SET verification_status = 'pending' WHERE id = ?",
                (self.provider_ids[0],),
            )
            db.commit()

        response = self.client.post(
            f"/api/providers/{self.provider_ids[0]}/verify",
            json={"status": "approved"},
            headers={"X-CSRF-Token": "csrf-test-token"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "approved")
        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            self.assertEqual(
                db.execute("SELECT verification_status FROM providers WHERE id = ?", (self.provider_ids[0],)).fetchone()[0],
                "approved",
            )
            self.assertEqual(
                db.execute("SELECT action FROM provider_audit_logs WHERE provider_id = ? ORDER BY id DESC LIMIT 1", (self.provider_ids[0],)).fetchone()[0],
                "approved",
            )

    def test_health_request_tracker_claim_pass_expiry_and_provider_queue(self):
        landing = self.client.get("/")
        self.assertEqual(landing.status_code, 200)
        self.assertIn(b"Send Health Request", landing.data)
        token = self._token_from(landing)
        payload = {
            "csrf_token": token,
            "patient_name": "Asha Example",
            "patient_phone": "+919876543210",
            "symptoms": "Fever and cough",
            "city": "Pandaveswar",
            "preferred_tier": "",
            "language": "bn",
        }
        with patch("backend.services.gnani_webhook.geocode_address", return_value=self.origin):
            created = self.client.post("/api/health-requests", data=payload)
        self.assertEqual(created.status_code, 303)
        tracker_path = created.headers["Location"]
        tracker = self.client.get(tracker_path)
        self.assertEqual(tracker.status_code, 200)
        self.assertIn(b"10:00", tracker.data)
        request_id = int(tracker_path.rsplit("/", 1)[1])

        status = self.client.get(f"/api/requests/{request_id}/status")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.get_json()["status"], "pending_claim")
        self.assertTrue(status.get_json()["expires_at"])
        with self.app.app_context():
            from backend.db.connection import get_db

            booking = get_db().execute(
                "SELECT channel, patient_name, patient_phone, request_status FROM bookings WHERE id = ?",
                (request_id,),
            ).fetchone()
            self.assertEqual(tuple(booking), ("web_direct", "Asha Example", "+919876543210", "pending_claim"))

        headers = self._provider_client(self.provider_ids[0])
        dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"Asha Example", dashboard.data)
        self.assertIn(b"Time remaining", dashboard.data)
        claimed = self.client.post(f"/provider/api/bookings/{request_id}/claim", headers=headers)
        self.assertEqual(claimed.status_code, 200)
        self.assertEqual(self.client.get(f"/api/requests/{request_id}/status").get_json()["status"], "claimed")

        second_payload = {**payload, "csrf_token": "csrf-test-token", "patient_name": "Second Example", "patient_phone": "+919876543211"}
        with patch("backend.services.gnani_webhook.geocode_address", return_value=self.origin):
            second = self.client.post("/api/health-requests", data=second_payload)
        second_id = int(second.headers["Location"].rsplit("/", 1)[1])
        passed = self.client.post(f"/provider/api/bookings/{second_id}/pass", headers=headers)
        self.assertEqual(passed.status_code, 200)
        self.assertEqual(self.client.get(f"/api/requests/{second_id}/status").get_json()["status"], "passed")

        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            db.execute(
                "UPDATE bookings SET expires_at = '2000-01-01T00:00:00Z' WHERE id = ?",
                (second_id,),
            )
            db.commit()
        expired = self.client.get(f"/api/requests/{second_id}/status")
        self.assertEqual(expired.get_json()["status"], "expired")
        refreshed = self.client.get("/provider/api/queue-fragment")
        self.assertEqual(refreshed.status_code, 200)
        self.assertNotIn(b"Second Example", refreshed.data)

    def test_existing_booking_schema_migrates_and_preserves_rows(self):
        import sqlite3

        migration_path = self.database_path.with_name(f"legacy-{uuid4().hex}.sqlite3")
        schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        old_schema = schema_path.read_text(encoding="utf-8")
        old_schema = old_schema.replace("    address TEXT,\n", "")
        old_schema = old_schema.replace(
            "('voice', 'web', 'demo', 'web_direct', 'tollfree_forwarded', 'web_call_request')",
            "('voice', 'web', 'demo')",
        )
        old_schema = old_schema.replace("    patient_name TEXT,\n", "")
        old_schema = old_schema.replace("    expires_at TEXT,\n", "")
        old_schema = old_schema.replace(
            "    request_status TEXT CHECK (request_status IS NULL OR request_status IN ('pending_claim', 'claimed', 'passed', 'expired', 'completed')),\n",
            "",
        )
        legacy = sqlite3.connect(migration_path)
        try:
            legacy.executescript(old_schema)
            legacy.execute(
                "INSERT INTO calls (call_id, channel, patient_phone, language, location_text, status) VALUES ('legacy-call', 'voice', '1234567890', 'en', 'Pandaveswar', 'booking_created')"
            )
            legacy.execute(
                "INSERT INTO bookings (call_id, channel, patient_phone, language, location_text) VALUES ('legacy-call', 'voice', '1234567890', 'en', 'Pandaveswar')"
            )
            legacy.commit()
        finally:
            legacy.close()

        config = type("MigrationConfig", (TestConfig,), {"DATABASE_PATH": str(migration_path)})
        migrated_app = create_app(config)
        with migrated_app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            preserved = db.execute("SELECT call_id, patient_phone FROM bookings").fetchone()
            self.assertEqual(tuple(preserved), ("legacy-call", "1234567890"))
            columns = {row[1] for row in db.execute("PRAGMA table_info(bookings)")}
            self.assertTrue({"patient_name", "expires_at", "request_status"}.issubset(columns))
            db.execute(
                "INSERT INTO calls (call_id, channel, patient_phone, language, location_text, status) VALUES ('new-direct', 'web', '1234567891', 'bn', 'Pandaveswar', 'booking_created')"
            )
            db.execute(
                "INSERT INTO bookings (call_id, channel, patient_name, patient_phone, language, location_text, request_status) VALUES ('new-direct', 'web_direct', 'New patient', '1234567891', 'bn', 'Pandaveswar', 'pending_claim')"
            )
            db.commit()
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        migrated_app.config["DATABASE_PATH"]
        migration_path.unlink(missing_ok=True)

    def test_demo_helper_is_hidden_and_blocked_when_disabled(self):
        headers = self._provider_client(self.provider_ids[0])
        dashboard = self.client.get("/provider/dashboard")
        self.assertNotIn(b"Stage demo helper", dashboard.data)
        response = self.client.post(
            "/provider/api/demo/pending-claim", json={"language": "bn"}, headers=headers
        )
        self.assertEqual(response.status_code, 403)

    def test_demo_helper_adds_one_localized_pending_call_and_uses_pass_queue(self):
        self.app.config["DEMO_MODE"] = True
        headers = self._provider_client(self.provider_ids[0])
        dashboard = self.client.get("/provider/dashboard")
        self.assertIn(b"Stage demo helper", dashboard.data)

        created = {}
        for language in ("bn", "hi", "en"):
            response = self.client.post(
                "/provider/api/demo/pending-claim",
                json={"language": language},
                headers=headers,
            )
            self.assertEqual(response.status_code, 201, response.get_data(as_text=True))
            body = response.get_json()
            self.assertEqual(body["status"], "pending_claim")
            self.assertEqual(body["channel"], "demo")
            created[language] = body["booking_id"]
            count = self.client.get("/provider/dashboard")
            self.assertIn(str(body["booking_id"]).encode(), count.data)

        with self.app.app_context():
            from backend.db.connection import get_db

            db = get_db()
            rows = db.execute(
                "SELECT channel, language, patient_phone FROM bookings WHERE channel = 'demo' ORDER BY id"
            ).fetchall()
            self.assertEqual([row["language"] for row in rows], ["bn", "hi", "en"])
            self.assertTrue(all(row["patient_phone"] == "DEMO-NOT-CALLABLE" for row in rows))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM calls WHERE channel = 'demo'").fetchone()[0], 3)

        passed = self.client.post(
            f"/provider/api/bookings/{created['bn']}/pass", headers=headers
        )
        self.assertEqual(passed.status_code, 200)
        self.assertEqual(passed.get_json()["next_hospital"], "Affordable Far")

    def test_portal_links_forms_static_assets_and_scripts_resolve(self):
        self.app.config["DEMO_MODE"] = True
        parsed_pages = []
        public_paths = (
            "/",
            "/user/portal",
            "/auth/login",
            "/auth/register/user",
            "/auth/register/provider",
            "/admin/login",
        )
        for path in public_paths:
            response = self.client.get(path, follow_redirects=True)
            self.assertEqual(response.status_code, 200, path)
            page = PageElements()
            page.feed(response.get_data(as_text=True))
            parsed_pages.append((path, page))

        self._provider_client(self.provider_ids[0])
        provider_response = self.client.get("/provider/dashboard")
        self.assertEqual(provider_response.status_code, 200)
        provider_page = PageElements()
        provider_page.feed(provider_response.get_data(as_text=True))
        parsed_pages.append(("/provider/dashboard", provider_page))

        with self.client.session_transaction() as session:
            session.clear()
            session["account_type"] = "admin"
            session["admin_username"] = "test-admin"
        admin_path = "/admin/providers"
        admin_response = self.client.get(admin_path)
        self.assertEqual(admin_response.status_code, 200)
        admin_page = PageElements()
        admin_page.feed(admin_response.get_data(as_text=True))
        parsed_pages.append((admin_path, admin_page))
        audit_path = f"/admin/providers/{self.provider_ids[0]}/audit"
        audit_response = self.client.get(audit_path)
        self.assertEqual(audit_response.status_code, 200)
        audit_page = PageElements()
        audit_page.feed(audit_response.get_data(as_text=True))
        parsed_pages.append((audit_path, audit_page))

        adapter = self.app.url_map.bind("localhost")
        node = shutil.which("node")
        for current_path, page in parsed_pages:
            for href in page.links:
                if href.startswith(("#", "mailto:", "tel:", "https://", "http://")):
                    continue
                response = self.client.get(href, follow_redirects=True)
                self.assertEqual(response.status_code, 200, f"Link from {current_path}: {href}")
            for action, method in page.forms:
                adapter.match(action or current_path, method=method)
            for button in page.buttons:
                action = button.get("data-action")
                if action:
                    adapter.match(f"/provider/api/bookings/1/{action}", method="POST")
            if node:
                for script in page.scripts:
                    if script.strip():
                        checked = subprocess.run(
                            [node, "--check", "-"], input=script, text=True,
                            encoding="utf-8", capture_output=True,
                        )
                        self.assertEqual(checked.returncode, 0, checked.stderr)

        for path in (
            "/provider/api/demo/pending-claim",
            "/provider/api/bookings/1/claim",
            "/provider/api/bookings/1/pass",
            "/provider/api/bookings/1/complete",
            "/user/api/call-request",
            "/user/api/voice-assist",
        ):
            adapter.match(path, method="POST")

        for asset in (
            "css/portals.css", "css/user.css", "js/user_portal.js", "js/site_nav.js",
            "js/health_request_tracker.js", "js/health_request_form.js", "js/provider_queue.js",
        ):
            response = self.client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200, asset)
                if node and asset.endswith(".js"):
                    checked = subprocess.run(
                        [node, "--check", "-"],
                        input=response.get_data(as_text=True),
                        text=True,
                        encoding="utf-8",
                        capture_output=True,
                    )
                    self.assertEqual(checked.returncode, 0, checked.stderr)
            finally:
                response.close()

    def test_shared_navigation_aliases_language_and_role_links(self):
        response = self.client.get("/login")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        for path in ("/", "/register/user", "/register/provider", "/provider/dashboard", "/admin/login"):
            self.assertIn(f'href="{path}"', html)
        for language in ("bn", "hi", "en"):
            self.assertIn(f'value="{language}"', html)

        with self.client.session_transaction() as session:
            session["_csrf_token"] = "nav-csrf-token"
        changed = self.client.post(
            "/user/language",
            data={"csrf_token": "nav-csrf-token", "language": "bn", "next": "/login"},
            follow_redirects=True,
        )
        self.assertEqual(changed.status_code, 200)
        with self.client.session_transaction() as session:
            self.assertEqual(session["ui_language"], "bn")

        with self.client.session_transaction() as session:
            session["account_type"] = "admin"
            session["admin_username"] = "test-admin"
        admin = self.client.get("/admin/dashboard")
        admin_html = admin.get_data(as_text=True)
        self.assertIn('href="/admin"', admin_html)
        self.assertIn('action="/logout"', admin_html)

    def test_requested_navbar_routes_render_or_redirect_without_404(self):
        paths = (
            "/",
            "/login",
            "/register/user",
            "/register/provider",
            "/provider/dashboard",
            "/admin/login",
        )
        for path in paths:
            response = self.client.get(path, follow_redirects=True)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn("text/html", response.content_type, path)

        css = self.client.get("/static/css/portals.css")
        nav_script = self.client.get("/static/js/site_nav.js")
        try:
            self.assertEqual(css.status_code, 200)
            self.assertEqual(nav_script.status_code, 200)
            css_text = css.get_data(as_text=True)
            self.assertIn("@media (max-width: 700px)", css_text)
            self.assertIn(".site-navigation.is-open", css_text)
            self.assertIn("min-height: 48px", css_text)
        finally:
            css.close()
            nav_script.close()


if __name__ == "__main__":
    unittest.main()
