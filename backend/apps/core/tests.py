from unittest.mock import patch
from django.db.utils import OperationalError
from django.test import SimpleTestCase, TestCase

class LivenessTests(SimpleTestCase):
    def test_live(self):
        response = self.client.get("/api/v1/health/live/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_readiness_failure_hides_details(self):
        with patch("apps.core.views.connection") as mock_connection:
            mock_connection.cursor.side_effect = OperationalError("private detail")
            response = self.client.get("/api/v1/health/ready/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    def test_post_rejected(self):
        self.assertEqual(self.client.post("/api/v1/health/live/").status_code, 405)

class ReadinessTests(TestCase):
    def test_ready(self):
        self.assertEqual(self.client.get("/api/v1/health/ready/").json(), {"status": "ok"})
