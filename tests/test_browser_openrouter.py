"""Run the wrapper and real Jev client, faking only the browser and transport."""
import contextlib
import hashlib
import inspect
import io
import json
import os
import sys
import types
import unittest
from unittest.mock import patch

from jevkit import client
from test_browser_runner import runner

SNAPSHOT_FIXTURE = "null"


def choose(*args):
    raise AssertionError("stock TypeSafe chooser must not be called")


class Agent:
    actions = []
    labels = {}
    refresh_url = None
    live_url = None
    live_marker = "observed"
    live_guards = None
    executed = []
    native_inputs = []
    navigated = []
    hrefs = {}
    requests = []

    def __init__(self, url, goal):
        self.goal = goal
        self.browser = self
        self.state = {"page": {"url": url, "title": "Public reference", "text": "body stays local",
                               "actions": self.actions, "fingerprint": "fixture", "marker": "observed",
                               "guards": {str(a["node"]): [a["node"], "fixture"] for a in self.actions}},
                      "status": "ready", "history": [], "text_calls": []}

    def command(self, name, body=None):
        page = self.state["page"]
        if name == "predict":
            if self.refresh_url:
                page = self.state["page"] = {**page, "url": self.refresh_url, "fingerprint": "refreshed"}
            self.state["decision"] = choose(page, self.goal, self.state["history"])
        else:
            assert body["fingerprint"] == page["fingerprint"]
            choice = self.state["decision"]["choice"]
            if choice == "DONE":
                self.state["status"] = "done"
            else:
                self.browser.act(next(a for a in page["actions"] if a["id"] == choice), page)
                self.executed.append(choice)
                self.state["history"].append({"text": "typed history stays local"})

    def evaluate(self, expr):
        if expr.startswith("((url, nodes"):
            return {"url": self.live_url or self.state["page"]["url"], "labels": self.labels, "hrefs": self.hrefs,
                    "marker": self.live_marker, "guards": self.state["page"]["guards"]
                    if self.live_guards is None else self.live_guards}
        return self.state["page"]["title"]

    def fresh(self, page, action=None):
        return True  # Stock fresh can remain true after ARIA or event-handler edits.

    def act(self, action, page, text=None):
        self.native_inputs.append(action["id"])

    def call(self, method, *, url):
        assert method == "Page.navigate"
        self.navigated.append(url)
        return {"frameId": "fixture"}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


class OpenRouterTests(unittest.TestCase):
    def setUp(self):
        Agent.executed.clear()
        Agent.requests.clear()
        Agent.native_inputs.clear()
        Agent.navigated.clear()
        Agent.actions = [
            {"id": "e1", "node": 1, "kind": "click", "label": "Open reference", "value": ""},
            {"id": "e2", "node": 2, "kind": "fill", "label": "Field label stays local"},
        ]
        Agent.labels = {"1": "Open reference"}
        Agent.hrefs = {"1": "https://example.org/reference"}
        Agent.refresh_url = None
        Agent.live_url = None
        Agent.live_marker = "observed"
        Agent.live_guards = None
        self.argv = ["--url", "https://example.org/?local-url-marker", "--goal", "Find the reference",
                     "--allow-hosts", "example.org", "--expect", "Public reference", "--json",
                     "--cdp", "ws://127.0.0.1:1/devtools/browser/test"]
        self.addCleanup(patch.stopall)
        self.env = patch.dict(os.environ, {"OPENROUTER_API_KEY": "fixture", "TYPESAFE_MODEL": "not-this-model",
                                          "TYPESAFE_BASE_URL": "https://unused.example.org"}, clear=True).start()
        patch.dict(sys.modules, {"jev_ultrafast": types.SimpleNamespace(Agent=Agent),
                                 "jev_ultrafast.browser": types.SimpleNamespace(READ_STATE=SNAPSHOT_FIXTURE)}).start()
        self.keychain = patch.object(runner, "keychain_get", return_value=None).start()
        patch.object(runner, "text_model_config", return_value={}).start()
        patch.object(client.keystore, "_from_keychain", return_value=None).start()
        patch.object(client.keystore, "_from_file", return_value=None).start()
        self.send = patch.object(client, "_openrouter_transport", side_effect=self.reply).start()
        patch.object(client, "_http_transport", side_effect=AssertionError("unexpected model endpoint")).start()

    def reply(self, body, headers, timeout):
        request = json.loads(body)
        Agent.requests.append(request)
        pick = "CLICK" if len(Agent.requests) == 1 else "DONE"
        criteria = request["questions"]["operation"]["criteria"]
        return json.dumps({"answers": {"operation": {"type": "choice", "choice": pick,
                           "confidence": 1.0, "probabilities": {k: float(k == pick) for k in criteria}}}}).encode()

    def run_openrouter(self, *, compatible=True, compatible_snapshot=True):
        from jevkit import browser_ultrafast
        out = io.StringIO()
        fingerprint = hashlib.sha256(inspect.getsource(Agent.command).encode()).hexdigest()
        snapshot = hashlib.sha256(SNAPSHOT_FIXTURE.encode()).hexdigest() if compatible_snapshot else ""
        with patch.object(browser_ultrafast, "_COMMAND_SHA256", fingerprint if compatible else ""), \
                patch.object(browser_ultrafast, "_SNAPSHOT_SHA256", snapshot), \
                contextlib.redirect_stdout(out):
            code = runner.main([*self.argv, "--decision-provider", "openrouter"])
        lines = out.getvalue().splitlines()
        return code, json.loads(lines[-1]) if code in (0, 4, 5) else None

    def test_cli_exposes_opt_in(self):
        self.assertIn("--decision-provider", runner.build_parser().format_help())

    def test_openrouter_executes_only_observed_choices_and_verifies_done(self):
        code, result = self.run_openrouter()
        self.assertEqual(code, 0)
        self.assertTrue(result["verified"])
        self.assertEqual(Agent.executed, ["e1"])
        self.assertEqual(Agent.native_inputs, [])
        self.assertEqual(Agent.navigated, ["https://example.org/reference"])
        self.assertEqual(result["text_calls"], 0)
        self.assertNotIn("TYPESAFE_API_KEY", os.environ)
        self.assertNotIn("TEXT_MODEL_API_KEY", os.environ)
        self.assertIs(Agent.command.__globals__["choose"], choose)
        self.keychain.assert_not_called()
        self.assertEqual(self.send.call_count, 2)
        for request in Agent.requests:
            self.assertEqual(request["model"], client.OPENROUTER_MODEL)
            self.assertEqual(set(request["questions"]), {"operation"})
            self.assertEqual(set(request["questions"]["operation"]["criteria"]), {"DONE", "BLOCKED", "CLICK"})
            self.assertNotIn("stays local", json.dumps(request))
            self.assertNotIn("local-url-marker", json.dumps(request))
            self.assertNotIn("https://example.org/reference", json.dumps(request))

    def test_openrouter_refuses_sensitive_goal_and_labels_without_a_request(self):
        for field in ("goal", "label"):
            with self.subTest(field=field):
                if field == "goal":
                    self.argv[3] = "Find the password"
                else:
                    self.argv[3] = "Find the reference"
                    Agent.actions[0]["label"] = "Reveal access token"
                    Agent.labels["1"] = "Reveal access token"
                code, _ = self.run_openrouter()
                self.assertEqual(code, 4)
        self.send.assert_not_called()
        self.assertEqual(Agent.executed, [])

    def test_singleton_label_is_available_for_operation_choice_but_scrubbed(self):
        Agent.actions[0]["label"] = "See person@example.org"
        Agent.labels["1"] = "See person@example.org"
        self.assertEqual(self.run_openrouter()[0], 0)
        self.assertEqual(Agent.requests[0]["state"]["targets"], {"CLICK": {"e1": "See [email]"}})
        self.assertNotIn("click_target", Agent.requests[0]["questions"])

    def test_stock_field_labels_never_enter_any_choice_head(self):
        Agent.actions.extend([
            {"id": "e3", "node": 2, "kind": "click", "role": "textbox", "label": "Open draft marker",
             "value": "draft marker"},
            {"id": "e4", "node": 3, "kind": "click", "role": "textbox", "label": "Open textarea marker",
             "value": "textarea marker"},
            {"id": "e5", "node": 4, "kind": "select", "role": "combobox",
             "label": "selected option marker Other → Other", "current_value": "selected option marker",
             "value": "other"},
            {"id": "e6", "node": 5, "kind": "click", "role": "button", "label": "Open spoofed marker",
             "value": "spoofed marker"},
        ])
        code, _ = self.run_openrouter()
        self.assertTrue(self.send.called)
        self.assertFalse(any(b" marker" in call.args[0] for call in self.send.call_args_list),
                         "stock value-derived label entered the decision request")
        self.assertEqual(code, 0)
        self.assertEqual(Agent.executed, ["e1"])

    def test_refreshed_out_of_allowlist_observation_cannot_reach_provider(self):
        Agent.refresh_url = "https://escapes.example.net/"
        code, result = self.run_openrouter()
        self.send.assert_not_called()
        self.assertEqual(code, 5)
        self.assertEqual(result["stop_reason"], "allowlist")
        self.assertEqual(Agent.executed, [])

    def test_navigation_between_refresh_and_projection_cannot_reach_provider(self):
        Agent.live_url = "https://escapes.example.net/"
        code, result = self.run_openrouter()
        self.send.assert_not_called()
        self.assertEqual(code, 5)
        self.assertEqual(result["stop_reason"], "allowlist")
        self.assertEqual(Agent.executed, [])

    def test_unavailable_local_projection_does_not_fall_back_to_stock_labels(self):
        Agent.labels = None
        code, _ = self.run_openrouter()
        self.send.assert_not_called()
        self.assertEqual(code, 4)
        self.assertEqual(Agent.executed, [])

    def test_same_url_marker_change_refuses_before_request(self):
        Agent.live_marker = "changed"
        Agent.labels = {"1": "hidden marker"}
        code, result = self.run_openrouter()
        self.assertFalse(self.send.called, "changed same-URL projection reached transport")
        self.assertEqual(code, 4)
        self.assertEqual(result["steps"], 0)

    def test_changed_link_guard_refuses_even_with_unchanged_marker(self):
        Agent.live_guards = {"1": [1, "changed destination"]}
        code, result = self.run_openrouter()
        self.send.assert_not_called()
        self.assertEqual(code, 4)
        self.assertEqual(result["steps"], 0)

    def test_pending_decision_loses_link_eligibility_without_dispatch(self):
        def reply(*args):
            response = self.reply(*args)
            Agent.labels = {}  # Newly added popup attribute, absent from stock freshness fields.
            return response

        self.send.side_effect = reply
        code, result = self.run_openrouter()
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(Agent.native_inputs, [])
        self.assertEqual(Agent.navigated, [])
        self.assertEqual(code, 4)
        self.assertEqual(result["steps"], 0)

    def test_resolved_destination_change_is_not_followed(self):
        def reply(*args):
            response = self.reply(*args)
            Agent.hrefs["1"] = "https://example.org/changed"
            return response

        self.send.side_effect = reply
        self.assertEqual(self.run_openrouter()[0], 4)
        self.assertEqual(Agent.navigated, [])
        self.assertEqual(Agent.native_inputs, [])

    def test_unapproved_destination_is_not_offered(self):
        def reply(body, *_args):
            wire = json.loads(body)
            criteria = wire["questions"]["operation"]["criteria"]
            self.assertNotIn("CLICK", criteria)
            self.assertNotIn("Open reference", json.dumps(wire))
            return json.dumps({"answers": {"operation": {"type": "choice", "choice": "DONE", "confidence": 1,
                               "probabilities": {k: int(k == "DONE") for k in criteria}}}}).encode()

        self.send.side_effect = reply
        for href in ("https://other.example.net/reference", "https://fixture@example.org/reference"):
            with self.subTest(href=href):
                Agent.hrefs["1"] = href
                self.assertEqual(self.run_openrouter()[0], 0)
        self.assertEqual(Agent.navigated, [])
        self.assertEqual(Agent.native_inputs, [])

    def test_disallowed_or_unexpected_provider_reply_cannot_act(self):
        for reply in (b'{"answers":{}}', b'{"answers":{"click_target":{}}}',
                      b'{"answers":{"operation":{"type":"choice","choice":"TYPE_TEXT",'
                      b'"confidence":1,"probabilities":{"TYPE_TEXT":1}}}}'):
            with self.subTest(reply=reply):
                self.send.side_effect = None
                self.send.return_value = reply
                code, result = self.run_openrouter()
                self.assertEqual(code, 4)
                self.assertFalse(result["verified"])
        self.assertEqual(Agent.executed, [])

    def test_multiple_targets_are_chosen_by_the_provider(self):
        Agent.actions.append({"id": "e3", "node": 3, "kind": "click", "label": "Other reference"})
        Agent.labels["3"] = "Other reference"
        Agent.hrefs["3"] = "https://example.org/other"

        def reply(body, headers, timeout):
            payload = json.loads(self.reply(body, headers, timeout))
            criteria = json.loads(body)["questions"]["click_target"]["criteria"]
            self.assertEqual(criteria, {"e1": "Open reference", "e3": "Other reference"})
            payload["answers"]["click_target"] = {"type": "choice", "choice": "e3", "confidence": .8,
                                                    "probabilities": {"e1": .2, "e3": .8}}
            return json.dumps(payload).encode()

        self.send.side_effect = reply
        self.assertEqual(self.run_openrouter()[0], 0)
        self.assertEqual(Agent.executed, ["e3"])

    def test_transport_failure_stops_without_retry_or_action(self):
        self.send.side_effect = client.JevError("network")
        code, result = self.run_openrouter()
        self.assertEqual(code, 4)
        self.assertFalse(result["verified"])
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(Agent.executed, [])

    def test_changed_ultrafast_contract_stops_before_browser_start(self):
        with patch.object(runner, "start_owned_browser") as start:
            self.argv = self.argv[:-2]
            self.assertEqual(self.run_openrouter(compatible=False)[0], 2)
            self.assertEqual(self.run_openrouter(compatible_snapshot=False)[0], 2)
        start.assert_not_called()
        self.send.assert_not_called()

    def test_openrouter_credential_is_not_a_typesafe_fallback(self):
        with contextlib.redirect_stdout(io.StringIO()), patch.object(runner, "ensure_importable") as load:
            self.assertEqual(runner.main(self.argv), 2)
        load.assert_not_called()
        self.send.assert_not_called()

    def test_typesafe_default_leaves_vendor_chooser_and_text_helper_in_place(self):
        self.env["TYPESAFE_API_KEY"] = "fixture"
        self.env["TEXT_MODEL"] = "original-text-model"
        self.env["JEV_PROVIDER"] = "openrouter"
        with patch(f"{__name__}.choose", side_effect=[{"choice": "e1"}, {"choice": "DONE"}]) as stock, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(self.argv), 0)
        self.assertEqual(stock.call_count, 2)
        self.assertEqual(Agent.native_inputs, ["e1"])
        self.assertEqual(Agent.navigated, [])
        self.assertEqual(os.environ["TEXT_MODEL"], "original-text-model")
        self.assertIn("TEXT_MODEL_API_KEY", os.environ)
        self.send.assert_not_called()

    def test_explicit_openrouter_without_its_credential_does_not_use_typesafe(self):
        self.env.pop("OPENROUTER_API_KEY")
        self.env["TYPESAFE_API_KEY"] = "fixture"
        self.assertEqual(self.run_openrouter()[0], 2)
        self.send.assert_not_called()
        self.keychain.assert_not_called()