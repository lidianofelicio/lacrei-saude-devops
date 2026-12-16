from django.test import SimpleTestCase


class HealthTests(SimpleTestCase):
    def test_health_returns_only_status(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_does_not_grant_cross_origin_access(self):
        response = self.client.get("/health", HTTP_ORIGIN="https://exemplo.invalid")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Access-Control-Allow-Origin", response.headers)

    def test_write_methods_rejected(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                response = self.client.generic(method, "/health")
                self.assertEqual(response.status_code, 405)

    def test_unknown_route(self):
        self.assertEqual(self.client.get("/missing").status_code, 404)
