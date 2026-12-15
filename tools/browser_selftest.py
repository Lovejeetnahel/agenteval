"""Open the in-browser runner in Chromium and check the reference solution solves every task."""

import json
import sys

from playwright.sync_api import sync_playwright

url = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.on("console", lambda m: print("console:", m.text))
    page.goto(url)
    page.wait_for_function("window.__agentevalDone", timeout=15 * 60 * 1000)
    done = page.evaluate("window.__agentevalDone")
    browser.close()

for r in done["results"]:
    print(f"{r['task']}  {r['passed']}/{r['total']}  {'solved' if r['solved'] else 'FAILED'}  {r['error'] or ''}")
print(json.dumps({"solved": done["solved"], "tasks": done["tasks"]}))
if done["solved"] != done["tasks"]:
    sys.exit("The reference solution should solve every task in the browser.")
