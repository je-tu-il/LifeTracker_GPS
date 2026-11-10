import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

import server
from auth_engine import AuthEngine

class TestLifeTracker(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_places_init(self):
        self.assertEqual(len(server.PLACES_VISITED), 5)

    def test_user_location_auth_payload(self):
        # 1. Register traveler account
        ok, res = self.auth.register("voyageur@gps.me", "SecureLoc2026", "Explorateur")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["email"], "voyageur@gps.me")

        # 2. Verify token payload
        ok_v, payload = self.auth.verify_token(res["token"])
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "voyageur@gps.me")

if __name__ == "__main__":
    unittest.main()
