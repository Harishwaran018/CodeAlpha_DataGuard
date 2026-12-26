import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from fastapi.testclient import TestClient

# Never connect tests to the cloud database configured in the shell.
with patch.dict("os.environ", {"DATABASE_URL": ""}):
    from app import main
from scripts.seed_demo import seed_database


class DataGuardTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        db = Path(directory.name) / "test.db"
        self.enterContext(patch.object(main, "DB_PATH", db))
        seed_database(db)
        self.client = self.enterContext(TestClient(main.app))

    def submit(self, number=9001, email="test@example.com", name="Test Student"):
        return self.client.post("/students", json={
            "student_id": number, "email": email, "name": name
        })

    def check_counts(self, accepted, rejected):
        self.assertEqual(self.client.get("/statistics").json(), {
            "accepted_records": accepted,
            "rejected_records": rejected,
            "total_submissions": accepted + rejected,
        })

    def test_dashboard_and_seed(self):
        self.assertEqual(self.client.get("/dashboard").content, main.HTML_PATH.read_bytes())
        self.check_counts(100, 30)

    def test_duplicates_and_same_name(self):
        first = self.submit()
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["classification"], "unique")
        self.assertEqual(self.submit(email="other@example.com").status_code, 409)
        self.assertEqual(self.submit(9002, " TEST@example.com ").status_code, 409)
        match = self.submit(9002, "other@example.com", " test student ")
        self.assertEqual(match.status_code, 201)
        self.assertEqual(match.json()["classification"], "false_positive")
        logs = self.client.get("/rejections").json()["rejections"]
        self.assertEqual([row["reason"] for row in logs[:2]],
                         ["Duplicate Email", "Duplicate Student ID"])
        self.check_counts(102, 32)

    def test_invalid_input(self):
        for fields in [{"email": "invalid"}, {"number": 0}, {"name": " "}]:
            self.assertEqual(self.submit(**fields).status_code, 422)
        self.check_counts(100, 30)

    def test_simultaneous_submissions(self):
        barrier = Barrier(12)

        def submit_once(_):
            barrier.wait(timeout=10)
            return self.submit().status_code

        with ThreadPoolExecutor(max_workers=12) as pool:
            statuses = list(pool.map(submit_once, range(12)))
        self.assertEqual(sorted(statuses), [201] + [409] * 11)
        self.check_counts(101, 41)
