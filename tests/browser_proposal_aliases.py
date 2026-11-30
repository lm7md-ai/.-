"""Targeted browser regression for old and stable proposal links."""
import functools
import json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading
from urllib.parse import quote
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
data=ROOT/"site/data"
feed=json.loads((data/"feed.json").read_text(encoding="utf-8"))
editorial=json.loads((data/"editorial.json").read_text(encoding="utf-8"))
# Test an actual migrated project with a stable ID, not a generic fallback.
project=next(x for x in feed["items"] if x["kind"]=="project" and editorial["items"].get(x["id"],{}).get("url")==x["url"] and editorial["items"][x["id"]].get("improvements"))
idea=editorial["items"][project["id"]]["improvements"][0]
old=f"proposal:{project['id']}:improvements:0"
stable=f"proposal:{project['id']}:improvements:{idea['proposalId']}"
assert old in idea["aliases"]
handler=functools.partial(SimpleHTTPRequestHandler,directory=str(ROOT/"site"))
server=ThreadingHTTPServer(("127.0.0.1",0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        page=browser.new_page()
        page.goto(base)
        page.evaluate("(id) => localStorage.setItem('nabdh-saved',JSON.stringify([id]))",old)
        page.goto(base+"#item="+quote(old,safe=""))
        page.reload()
        expect(page.locator(".proposal-header h2")).to_have_text(idea["title"])
        expect(page.locator("#saveProposal")).to_have_attribute("aria-pressed","true")
        assert page.evaluate("decodeURIComponent(location.hash.slice(6))")==stable
        page.goto(base+"#item="+quote(stable,safe=""))
        expect(page.locator(".proposal-header h2")).to_have_text(idea["title"])
        page.locator("#saveProposal").click()
        expect(page.locator("#saveProposal")).to_have_attribute("aria-pressed","false")
        assert page.evaluate("JSON.parse(localStorage.getItem('nabdh-saved'))")==[]
        page.locator("#saveProposal").click()
        expect(page.locator("#saveProposal")).to_have_attribute("aria-pressed","true")
        page.goto(base+"#item="+quote(old,safe=""))
        expect(page.locator(".proposal-header h2")).to_have_text(idea["title"])
        expect(page.locator("#saveProposal")).to_have_attribute("aria-pressed","true")
        page.keyboard.press("Escape")
        page.locator('[data-nav="saved"]').click()
        expect(page.locator(".article-card")).to_have_count(1)
        browser.close()
        print("Stable proposal link, positional alias, legacy favorite and saved view passed in Chromium")
finally:
    server.shutdown()
