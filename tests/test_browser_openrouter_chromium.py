"""Optional real-DOM test: point JEV_TEST_CHROME and JEV_TEST_ULTRAFAST at local installs.

Run in an offline namespace with a disposable HOME. For the executor fixture, use
Ultrafast's interpreter and make its checkout importable. No browser is downloaded.
"""
import contextlib
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import uuid
from unittest.mock import patch

from jevkit import browser_ultrafast, client
from test_browser_runner import runner


@unittest.skipUnless(os.getenv("JEV_TEST_CHROME") and os.getenv("JEV_TEST_ULTRAFAST"),
                     "requires local Chromium and stock Ultrafast")
class ChromiumProjectionTests(unittest.TestCase):
    def test_projection_rejects_popup_controls_and_newly_hidden_link(self):
        snapshot = (Path(os.environ["JEV_TEST_ULTRAFAST"]) / "jev_ultrafast/snapshot.js").read_text()
        probe = f"(url, nodes) => {browser_ultrafast._CLICK_LABELS}(url, nodes, () => {snapshot})"
        fixture = '''<!doctype html><meta charset="utf-8"><title>Public reference</title>
        <style>.hidden-fixture { opacity: 0 }</style>
        <a id="plain" href="https://example.org/">Open reference</a>
        <button aria-haspopup="listbox">Selected button marker</button>
        <a href="https://example.org/" aria-haspopup="listbox">Selected popup marker</a>
        <a href="https://example.org/" role="button combobox">Selected role marker</a>
        <div role="region listbox"><a href="https://example.org/">Selected ancestor marker</a></div>
        <a id="hide" href="https://example.org/">Hide me</a>
        <pre id="result"></pre>'''
        fixture += f'''<script>
        const before = {snapshot};
        const project = {probe};
        const nodes = before.actions.filter(a => a.kind === 'click').map(a => a.node);
        const first = project(location.href, nodes);
        const changing = document.getElementById('hide');
        changing.textContent = 'Hidden marker';
        changing.classList.add('hidden-fixture');
        const second = project(location.href, nodes);
        document.getElementById('plain').href = 'https://example.org/changed';
        const third = project(location.href, nodes);
        document.getElementById('result').textContent = JSON.stringify({{
            stockClicks: nodes.length, first: Object.values(first.labels), second: Object.values(second.labels),
            sameMarker: JSON.stringify(first.marker) === JSON.stringify(before.marker),
            changedMarker: JSON.stringify(second.marker) !== JSON.stringify(before.marker),
            sameMarkerAfterHrefEdit: JSON.stringify(second.marker) === JSON.stringify(third.marker),
            changedGuard: JSON.stringify(second.guards) !== JSON.stringify(third.guards),
        }});
        </script>'''
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "projection.html"
            page.write_text(fixture, encoding="utf-8")
            result = subprocess.run([os.environ["JEV_TEST_CHROME"], "--headless", "--no-first-run",
                                     "--disable-background-networking", "--disable-component-update",
                                     "--timeout=4000", "--virtual-time-budget=3000",
                                     f"--user-data-dir={tmp}/profile", "--dump-dom", page.as_uri()],
                                    capture_output=True, text=True, check=True, timeout=25)
        match = re.search(r'<pre id="result">([^<]+)</pre>', result.stdout)
        self.assertIsNotNone(match, "Chromium did not produce a DOM receipt")
        receipt = json.loads(html.unescape(match[1]))
        self.assertEqual(receipt["stockClicks"], 6)
        self.assertEqual(receipt["first"], ["Open reference", "Hide me"])
        self.assertEqual(receipt["second"], ["Open reference"])
        self.assertTrue(receipt["sameMarker"] and receipt["changedMarker"])
        self.assertTrue(receipt["sameMarkerAfterHrefEdit"] and receipt["changedGuard"])

    def test_pending_popup_mutation_cannot_click_or_post(self):
        if importlib.util.find_spec("jev_ultrafast") is None:
            self.skipTest("requires importable stock Ultrafast and its Browser Harness")
        from browser_harness import admin, helpers
        from jev_ultrafast import browser as vendor

        posts, landings = [], []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/landing":
                    landings.append(True)
                    body = b"<title>Reference opened</title><h1>Reference opened</h1>"
                else:
                    body = b'''<!doctype html><title>Fixture</title>
                    <a id="link" href="/landing">Open reference</a>
                    <script>document.addEventListener('click', () => navigator.sendBeacon('/post'))</script>'''
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                posts.append(True)
                self.send_response(204)
                self.end_headers()

            def log_message(self, *_args):
                pass

        with contextlib.ExitStack() as cleanup:
            server = cleanup.enter_context(ThreadingHTTPServer(("127.0.0.1", 0), Handler))
            threading.Thread(target=server.serve_forever, daemon=True).start()
            cleanup.callback(server.shutdown)
            chrome = cleanup.enter_context(runner.OwnedChrome(os.environ["JEV_TEST_CHROME"]))
            name = "jev-fixture-" + uuid.uuid4().hex
            env = {**os.environ, "BU_NAME": name, "BU_CDP_WS": chrome.websocket}
            daemon = cleanup.enter_context(subprocess.Popen([sys.executable, "-m", "browser_harness.daemon"],
                                                             env=env, stdout=subprocess.DEVNULL,
                                                             stderr=subprocess.DEVNULL))
            def stop_daemon():
                daemon.terminate()
                try:
                    daemon.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    daemon.kill()

            cleanup.callback(stop_daemon)
            deadline = time.monotonic() + 8
            while not admin.daemon_browser_ready(name):
                self.assertTrue(daemon.poll() is None and time.monotonic() < deadline,
                                "disposable Browser Harness failed to attach")
                time.sleep(.05)

            requests, inputs, links, navigations, mutation_checks = [], [], [], [], []
            stock_cdp, stock_observe = vendor.cdp, vendor.Browser.observe

            def cdp(method, *args, **kwargs):
                if method.startswith("Input."):
                    inputs.append(method)
                if method == "Page.navigate":
                    navigations.append(kwargs["url"])
                return stock_cdp(method, *args, **kwargs)

            def observe(browser, screenshot):
                page = stock_observe(browser, screenshot)
                links.append((browser, page))
                return page

            def run(mutate):
                def reply(body, _headers, _timeout):
                    query = json.loads(body)
                    choices = query["questions"]["operation"]["criteria"]
                    selected = "DONE" if requests else "CLICK"
                    requests.append(selected)
                    if mutate:
                        browser, page = links[-1]
                        action = next(a for a in page["actions"] if a["kind"] == "click")
                        installed = browser.evaluate("""(() => {
                            const link = document.getElementById('link');
                            link.setAttribute('aria-haspopup', 'listbox');
                            link.onclick = event => {
                                event.preventDefault(); event.stopPropagation(); navigator.sendBeacon('/post');
                            };
                            return link.getAttribute('aria-haspopup') === 'listbox' && typeof link.onclick === 'function';
                        })()""")
                        mutation_checks.append((installed, browser.fresh(page, action)))
                    return json.dumps({"answers": {"operation": {"type": "choice", "choice": selected,
                                      "confidence": 1, "probabilities": {k: int(k == selected) for k in choices}}}}).encode()

                requests.clear()
                out = io.StringIO()
                with patch.object(client, "_openrouter_transport", side_effect=reply), contextlib.redirect_stdout(out):
                    code = runner.main(["--decision-provider", "openrouter", "--allow-hosts", "127.0.0.1",
                                        "--url", f"http://127.0.0.1:{server.server_port}/", "--cdp", chrome.websocket,
                                        "--max-ticks", "1" if mutate else "2", "--goal", "Open the reference",
                                        "--expect", "Reference opened", "--json"])
                return code, json.loads(out.getvalue().splitlines()[-1])

            with patch.dict(os.environ, {"OPENROUTER_API_KEY": "fixture"}), patch.object(helpers, "NAME", name), \
                    patch.object(vendor, "ensure_daemon"), patch.object(vendor, "cdp", cdp), \
                    patch.object(vendor.Browser, "observe", observe):
                start = f"http://127.0.0.1:{server.server_port}/"
                code, result = run(mutate=True)
                self.assertEqual(mutation_checks, [(True, True)], "stock guard must miss the installed fixture edit")
                self.assertEqual((len(inputs), len(posts), len(landings)), (0, 0, 0),
                                 "pending mutation dispatched input, POST, or navigation")
                self.assertEqual(navigations, [start])
                self.assertEqual((code, result["steps"], requests), (4, 0, ["CLICK"]))
                self.assertEqual(result["error"], "ValueError")
                code, result = run(mutate=False)
                self.assertEqual((code, result["steps"], requests), (0, 1, ["CLICK", "DONE"]))
                self.assertTrue(result["verified"])
                self.assertEqual(inputs, [])
                self.assertEqual(posts, [])
                self.assertEqual(landings, [True])
                self.assertEqual(navigations, [start, start, start + "landing"])