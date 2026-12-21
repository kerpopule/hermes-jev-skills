import io
import contextlib
import json
import unittest
from unittest.mock import patch

from jevkit import client, cli


class Canary(unittest.TestCase):
    def test_direction_and_uncertainty(self):
        for yes, no, expected in [(0.99, 0.01, 0), (0.9, 0.9, 1), (0.5, 0.5, 1), (0, 1, 1)]:
            reply = {"answers": {"passed": {"noul": yes}, "failed": {"noul": no}},
                     "latency_ms": 7, "provider": "custom"}
            with patch.object(client, "ask", return_value=reply) as ask, contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(cli.main(["canary"]), expected)
                self.assertEqual(json.loads(buf.getvalue())["ok"], expected == 0)
                ask.assert_called_once()
                self.assertEqual(ask.call_args.kwargs["retries"], 0)

    def test_unavailable(self):
        with patch.object(client, "ask", side_effect=client.JevError("timeout", "private")), contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(cli.main(["canary"]), 2)
            self.assertEqual(json.loads(buf.getvalue()), {"ok": False, "error": "timeout"})
