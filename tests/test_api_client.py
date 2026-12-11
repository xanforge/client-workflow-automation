import io
import json
import os
import unittest
import urllib.error
from unittest import mock

from client_workflow.api_client import build_payload, demo_result, send_record_sync

ARGS = ("id-12345678", "Ada Example", "ada@example.com", "Mug", 10.0)


class FakeResponse(io.BytesIO):
    def __init__(self, body=b'{"id": 99}', status=201):
        super().__init__(body)
        self.status = status
    def __enter__(self):
        return self
    def __exit__(self, *exc):
        self.close()


class ApiClientTests(unittest.TestCase):
    def test_demo_result_is_simulated(self):
        result = demo_result("abcdef123456")
        self.assertTrue(result.success)
        self.assertTrue(result.simulated)
        self.assertEqual(result.external_id, "DEMO-abcdef12")

    def test_no_api_url_fails_with_guidance(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            result = send_record_sync(*ARGS)
        self.assertFalse(result.success)
        self.assertIn("API_URL is not configured", result.error)
        self.assertIn("--demo", result.error)

    def test_rejects_non_http_url(self):
        result = send_record_sync(*ARGS, api_url="ftp://example.com")
        self.assertFalse(result.success)

    def test_success_posts_json_and_reads_id(self):
        captured = {}
        def opener(request, timeout):
            captured["url"] = request.full_url
            captured["payload"] = json.loads(request.data.decode())
            captured["auth"] = request.get_header("Authorization")
            return FakeResponse()
        result = send_record_sync(*ARGS, api_url="https://api.example.com/orders",
                                  api_key="secret-key", opener=opener)
        self.assertTrue(result.success)
        self.assertEqual(result.status_code, 201)
        self.assertEqual(result.external_id, "99")
        self.assertEqual(captured["payload"]["customer"], "Ada Example")
        self.assertEqual(captured["auth"], "Bearer secret-key")

    def test_api_url_from_environment(self):
        with mock.patch.dict(os.environ, {"API_URL": "https://env.example.com/x"}):
            result = send_record_sync(*ARGS, opener=lambda req, timeout: FakeResponse(b"{}", 200))
        self.assertTrue(result.success)
        self.assertIsNone(result.external_id)

    def test_http_error_status(self):
        def opener(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 500, "err", None, None)
        result = send_record_sync(*ARGS, api_url="https://api.example.com",
                                  opener=opener)
        self.assertFalse(result.success)
        self.assertEqual(result.status_code, 500)

    def test_network_error(self):
        def opener(request, timeout):
            raise urllib.error.URLError("offline")
        result = send_record_sync(*ARGS, api_url="https://api.example.com",
                                  opener=opener)
        self.assertFalse(result.success)
        self.assertIn("API request failed", result.error)

    def test_build_payload(self):
        self.assertEqual(build_payload(*ARGS)["amount"], 10.0)


if __name__ == "__main__":
    unittest.main()
