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

    def test_paired_requires_both_current_outcomes(self):
        for failed, expected in [(0.97, 0), (0.01, 1), (0.55, 1)]:
            values = dict(passed=0.98, failed=0.02, other_passed=1-failed, other_failed=failed)
            reply = {"answers": {k: {"noul": v} for k, v in values.items()},
                     "latency_ms": 7, "provider": "custom"}
            with patch.object(client, "ask", return_value=reply) as ask, contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(cli.main(["canary", "--paired"]), expected)
                self.assertEqual(json.loads(buf.getvalue())["scores"], values)
                ask.assert_called_once()
                self.assertEqual(ask.call_args.kwargs["retries"], 0)
                self.assertEqual(set(ask.call_args.args[1]), set(values))

    def test_unavailable(self):
        with patch.object(client, "ask", side_effect=client.JevError("timeout", "private")), contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(cli.main(["canary"]), 2)
            self.assertEqual(json.loads(buf.getvalue()), {"ok": False, "error": "timeout"})
