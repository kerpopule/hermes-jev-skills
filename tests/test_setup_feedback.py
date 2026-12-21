import contextlib
import io
import json
import os
import unittest
from unittest.mock import patch

from jevkit import key_setup, client


class Feedback(unittest.TestCase):
    def test_browser_instructions(self):
        for provider, (name, _, _) in key_setup.PROVIDER_PAGES.items():
            with self.subTest(provider=provider), contextlib.redirect_stderr(io.StringIO()) as buf:
                key_setup.run_browser(provider=provider, open_browser=False, timeout=0)
                self.assertIn(name, json.loads(buf.getvalue())["say"])

    @patch.dict(os.environ, {}, clear=True)
    def test_feedback(self):
        for code, phrase in [("auth_failed", "authentication"), ("network", "network"),
                             ("credits_exhausted", "credits"), ("rate_limited", "rate limit"),
                             ("timeout", "timed out"), ("unexpected-private", "could not verify")]:
            with self.subTest(code=code), patch.object(client, "ask", side_effect=client.JevError(code, "private")), \
                    patch.object(key_setup.keystore, "store") as store:
                result = key_setup._finish("private", True, False, None, provider="openrouter")
                store.assert_not_called()
                self.assertFalse(client.verify_key("private"))
                self.assertEqual(result["status"], "rejected")
                self.assertIn("OpenRouter", result["reason"])
                self.assertIn(phrase, result["reason"])
                self.assertNotIn("private", str(result))
