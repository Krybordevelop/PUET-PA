from io import BytesIO
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import app


class ContactJsonRoutesTest(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        original_db_name = app.DB_NAME
        app.DB_NAME = str(Path(temp_dir.name) / "test_contacts.db")
        self.addCleanup(setattr, app, "DB_NAME", original_db_name)
        app.init_db()
        self.client = app.app.test_client()

    def test_import_fixture_and_export_contacts(self):
        page = self.client.get("/")
        self.assertIn(b'enctype="multipart/form-data"', page.data)
        self.assertIn(b"/import", page.data)
        self.assertIn(b"/export", page.data)

        fixture_path = Path(__file__).with_name("test_1.json")
        with fixture_path.open("rb") as fixture:
            response = self.client.post(
                "/import",
                data={"json_file": (fixture, fixture_path.name)},
                content_type="multipart/form-data",
            )

        self.assertEqual(response.status_code, 302)
        with sqlite3.connect(app.DB_NAME) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0], 8
            )

        response = self.client.get("/export")
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment; filename=contacts.json", response.headers["Content-Disposition"])
        exported = json.loads(response.get_data(as_text=True))
        self.assertEqual(len(exported), 8)
        self.assertEqual(
            set(exported[0]),
            {"name", "phone", "email"},
        )

    def test_invalid_contact_rejects_entire_import(self):
        response = self.client.post(
            "/import",
            data={
                "json_file": (
                    BytesIO(
                        json.dumps(
                            [
                                {"name": "Valid", "phone": "123"},
                                {"name": " ", "phone": "456"},
                            ]
                        ).encode("utf-8")
                    ),
                    "invalid.json",
                )
            },
            content_type="multipart/form-data",
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("status=invalid_format", response.headers["Location"])
        with sqlite3.connect(app.DB_NAME) as conn:
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM contacts").fetchone()[0], 0
            )


if __name__ == "__main__":
    unittest.main()
