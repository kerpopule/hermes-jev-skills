"""Optional real-DOM test: point JEV_TEST_CHROME and JEV_TEST_ULTRAFAST at local installs.

Run in an offline namespace with a disposable HOME. No browser is downloaded.
"""
import html
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from jevkit import browser_ultrafast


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