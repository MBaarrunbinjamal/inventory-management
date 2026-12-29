import io
import json
import unittest
import urllib.error
from unittest.mock import patch

from ai_module.providers import generate_report

REPORT = {"summary": "Review stock", "actions": [
    {"product_id": "P1", "priority": "high", "action": "Review",
     "reason": "Low stock", "suggested_quantity": 4}]}
SNAPSHOT = {"products": [{"product_id": "P1", "stock": 2}]}


class ProviderTests(unittest.TestCase):
    def test_gemini_report(self):
        def request(req, **kwargs):
            self.assertIn("generativelanguage.googleapis.com", req.full_url)
            return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": json.dumps(REPORT)}]}}]}).encode())
        result = generate_report("Replenishment", SNAPSHOT, 30, env={"GEMINI_API_KEY": "test"}, open_url=request)
        self.assertEqual(result["provider"], "Gemini")
        self.assertEqual(result["actions"][0]["suggested_quantity"], 4)

    def test_unsupported_provider(self):
        with self.assertRaisesRegex(ValueError, "Only Gemini"):
            generate_report("Operations brief", SNAPSHOT, 30, provider="unsupported", env={})

    def test_missing_key(self):
        with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY"):
            generate_report("Operations brief", SNAPSHOT, 30, env={})

    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            generate_report("Operations brief", SNAPSHOT, 30, env={"GEMINI_API_KEY": "test"},
                            open_url=lambda *a, **k: io.BytesIO(b"{}"))

    def test_retry_temporary_failure(self):
        calls = []
        def request(req, **kwargs):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url, 503, "Unavailable", {}, None)
        with patch("ai_module.providers.time.sleep") as sleep:
            with self.assertRaisesRegex(ValueError, "Gemini returned HTTP 503"):
                generate_report("Operations brief", SNAPSHOT, 30, env={"GEMINI_API_KEY": "test"}, open_url=request)
        self.assertEqual(len(calls), 3)
        self.assertEqual(sleep.call_count, 2)


if __name__ == "__main__":
    unittest.main()
