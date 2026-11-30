"""Chromium network assertions on the actual generated snapshot and exact detail shards."""
import functools,json,threading
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from playwright.sync_api import sync_playwright,expect

ROOT=Path(__file__).resolve().parents[1]
site=ROOT/"site";data=site/"data"
manifest=json.loads((site/"snapshot.json").read_text())
feed=json.loads((data/"feed.json").read_text())["items"]
reviewed=next(x for x in feed if x["kind"]=="news" and x["id"] in manifest["details"])
project=next(x for x in feed if x["kind"]=="project" and x["id"] in manifest["details"])
server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(SimpleHTTPRequestHandler,directory=str(site)))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":390,"height":844},reduced_motion="reduce")
        hits=[]
        page.on("request",lambda r:hits.append(r.url))
        page.route("**/*",lambda r:r.continue_() if r.request.url.startswith(base) else r.abort())
        page.goto(base)
        expect(page.locator(".article-card").first).to_be_visible()
        page.wait_for_function("window.NabdSnapshots?.version()!==null")
        page.evaluate("Promise.all(['feed','editorial-index','library','research','media','status','opportunities'].map(x=>NabdSnapshots.get(x)))")
        assert not any(x.endswith("/data/editorial.json") for x in hits),hits
        count=len([x for x in hits if "/data/" in x])
        page.locator("#refreshButton").click()
        expect(page.locator("#refreshButton")).to_be_enabled()
        assert len([x for x in hits if "/data/" in x])==count,hits
        for row in (reviewed,project):
            page.evaluate("id=>location.hash='item='+encodeURIComponent(id)",row["id"])
            expect(page.locator("#detailTitle")).to_be_visible()
            expect(page.locator(".editorial-context")).to_be_visible()
            expect(page.locator(".editorial-context")).to_contain_text("مصادر الشرح")
            assert any(x.endswith("/editorial-details/"+manifest["details"][row["id"]]+".json") for x in hits),hits
            assert not any(x.endswith("/data/editorial.json") for x in hits),hits
            page.locator("#closeDetail").click()
        page.locator('[data-nav="ideas"]').click()
        expect(page.locator(".article-card").first).to_be_visible()
        assert any(x.endswith("/data/editorial.json") for x in hits),hits
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(json.dumps({"unchangedRefreshDatasetRequests":0,"initialDatasetRequests":count,"individualDetails":2,"aggregateIdeasFullFallback":True}))
        browser.close()
finally:server.shutdown()
