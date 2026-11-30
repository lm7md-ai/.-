"""Real Chromium checks with deterministic media routes; no claim of upstream live availability."""
import functools
import json
import base64
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
import threading
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
data=ROOT/"site/data"
feed=json.loads((data/"feed.json").read_text())
project=next(x for x in feed["items"] if x["kind"]=="project" and x.get("avatar") and not x.get("image"))
news=next(x for x in feed["items"] if x["kind"]=="news" and x.get("image"))
avatar=project["avatar"]
png=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=")
handler=functools.partial(SimpleHTTPRequestHandler,directory=str(ROOT/"site"))
server=ThreadingHTTPServer(("127.0.0.1",0),handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        page=browser.new_page()
        def route(r):
            if r.request.resource_type=="image" and not r.request.url.startswith(base):
                if r.request.url==avatar:r.fulfill(status=200,content_type="image/png",body=png)
                else:r.fulfill(status=404,content_type="text/plain",body="missing")
            else:r.continue_()
        page.route("**/*",route)
        page.route("**/snapshot.json",lambda r:r.fulfill(status=404,body="legacy fixture"))
        page.goto(base+"#item="+quote(project["id"]))
        expect(page.locator(".detail-picture figcaption")).to_contain_text("ليست لقطة للمنتج")
        expect(page.locator(".detail-picture img")).to_be_visible()
        page.wait_for_function("document.querySelector('.detail-picture img')?.naturalWidth > 0")
        page.goto(base+"#item="+quote(news["id"]))
        expect(page.locator(".detail-picture figcaption")).to_have_text("تعذّر تحميل صورة المصدر")
        expect(page.locator(".detail-picture img")).to_be_hidden()
        # The verified index fixture must take precedence over a legacy avatar.
        sha="a"*64
        path="assets/editorial-media/"+sha+".png"
        page.route("**/data/media.json",lambda r:r.fulfill(json={"version":1,"items":{project["id"]:{"itemUrl":project["url"],"images":[{"assetPath":path,"visualReview":True,"kind":"project-screenshot","attribution":"fixture","altAr":"لقطة تجريبية","rightsUrl":"https://example.com/rights"}]}}}))
        page.route("**/"+path,lambda r:r.fulfill(status=200,content_type="image/png",body=png))
        page.goto(base+"#item="+quote(project["id"]));page.reload()
        expect(page.locator(".detail-picture figcaption")).to_contain_text("لقطة واجهة موثقة")
        expect(page.locator(".detail-picture img")).to_have_attribute("alt","لقطة تجريبية")
        page.wait_for_function("document.querySelector('.detail-picture img')?.naturalWidth > 0")
        browser.close()
        print("Chromium verified legacy avatar label, broken-image handling and approved local image precedence")
finally:
    server.shutdown()
