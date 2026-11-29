"""Browser smoke tests for the editorial site and opportunity directory.

Run with Playwright and Chromium. Set NABD_BROWSER_URL for a deployed target,
NABD_CHROMIUM for an installed binary, and NABD_SCREENSHOTS to capture evidence.
"""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SCREENSHOTS = os.getenv("NABD_SCREENSHOTS")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def capture(page, name):
    if SCREENSHOTS:
        target=Path(SCREENSHOTS)
        target.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(target/(name+".png")),animations="disabled")


def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def metrics(page):
    return page.evaluate("""() => {
      const timing = performance.getEntriesByType('navigation')[0];
      const assets = performance.getEntriesByType('resource').filter(entry => entry.name.startsWith(location.origin));
      const lcp = performance.getEntriesByType('largest-contentful-paint').at(-1);
      return {dcl: Math.round(timing.domContentLoadedEventEnd), response: Math.round(timing.responseEnd),
        lcp: lcp ? Math.round(lcp.startTime) : null, cls: window.nabdCls || 0,
        localRequests: assets.length, localEncodedKB: Math.round(assets.reduce((sum,x)=>sum+x.encodedBodySize,0)/1024)};
    }""")


def run():
    base=os.getenv("NABD_BROWSER_URL")
    server=None
    if not base:
        server=ThreadingHTTPServer(("127.0.0.1",0),functools.partial(QuietHandler,directory=str(ROOT/"site")))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        base=f"http://127.0.0.1:{server.server_port}/"
    base=base.rstrip("/")+"/"
    origin=urlsplit(base).netloc
    with sync_playwright() as p:
        executable=os.getenv("NABD_CHROMIUM")
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"],**({"executable_path":executable} if executable else {}))
        context=browser.new_context(viewport={"width":1440,"height":1000}, reduced_motion="reduce",color_scheme="light")
        page=context.new_page()
        context.grant_permissions(["clipboard-read","clipboard-write"])
        if server:
            page.route("**/*",lambda route:route.continue_() if urlsplit(route.request.url).netloc==origin else route.abort())
        page.add_init_script("""window.nabdCls=0; new PerformanceObserver(list=>{
          for(const entry of list.getEntries()) if(!entry.hadRecentInput) window.nabdCls+=entry.value;
        }).observe({type:'layout-shift',buffered:true});""")
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(base,wait_until="domcontentloaded")
        page.wait_for_selector(".article-card")
        no_overflow(page)
        capture(page,"after-home-desktop")
        results={"home":metrics(page)}
        for section in ["مفتوح المصدر","library","ideas","religious","saved","all"]:
            page.locator(f'[data-nav="{section}"]').click()
            assert page.locator(f'[data-nav="{section}"]').get_attribute("aria-current")=="page"
            if section!="saved":
                assert page.locator(".article-card").count()>0, section
        first=page.locator(".title-open").first
        first.focus()
        page.keyboard.press("Enter")
        assert page.locator(".app-shell").evaluate("e=>e.inert")
        page.keyboard.press("Escape")
        assert first.evaluate("e=>e===document.activeElement")
        page.locator("#searchInput").fill("no-match-0987654321")
        page.wait_for_selector(".empty")
        page.locator("#resetFilters").click()
        page.wait_for_selector(".article-card")
        page.locator('[data-nav="مفتوح المصدر"]').click()
        page.locator(".title-open").first.click()
        page.locator('[data-proposal-type="improvements"]').first.click()
        page.locator("#saveProposal").click()
        shared_project=page.url
        page.goto(shared_project)
        page.wait_for_selector(".proposal-header")
        page.keyboard.press("Escape")
        page.locator('[data-nav="saved"]').click()
        assert page.locator(".article-card").count()==1
        page.locator('[data-nav="all"]').click()
        page.set_viewport_size({"width":390,"height":844})
        no_overflow(page)
        capture(page,"after-home-mobile")
        page.keyboard.press("Control+k")
        page.locator("#site-query").fill("Telethon")
        page.locator("#site-search-results a").first.click()
        page.wait_for_selector("#detail-title")
        assert "تيليثون" in page.locator("#detail-title").inner_text()
        assert page.locator("#details").get_by_text("مرشد باقات قابل للتفسير").count()==1
        capture(page,"opportunity-detail-mobile")
        page.locator('[data-share]').click()
        assert "#op=telethon-2026" in page.evaluate("navigator.clipboard.readText()")
        with page.expect_download() as download:
            page.locator('[data-ics="deadline"]').click()
        assert "BEGIN:VCALENDAR" in Path(download.value.path()).read_text()
        page.keyboard.press("Escape")
        page.wait_for_selector("#dialog",state="hidden")
        no_overflow(page)
        capture(page,"opportunities-mobile")
        results["opportunities_mobile"]=metrics(page)
        page.locator("#query").fill("تيليثون")
        assert page.locator(".card").count()==1
        page.locator("#reset").click()
        page.locator("#category").select_option("competition")
        assert page.locator(".card").count()>=2
        page.locator('[data-layout="list"]').click()
        assert page.locator(".cards").evaluate("element=>element.classList.contains('list')")
        page.locator("#reset").click()
        page.locator('.card [data-save="telethon-2026"]').click()
        page.locator('[data-view="saved"]').click()
        assert page.locator(".card").count()==1
        page.reload()
        page.locator('[data-view="saved"]').click()
        assert page.locator(".card").count()==1
        page.locator('[data-view="archive"]').click()
        assert page.locator(".card").count()>0
        page.locator('[data-view="calendar"]').click()
        assert page.locator("[data-day]").count()>=28
        no_overflow(page)
        page.locator('[data-view="stats"]').click()
        assert page.locator("meter").count()>0
        no_overflow(page)
        page.locator('.bar-row[data-chart="city"]').first.click()
        assert page.locator("#filter-city").input_value()
        page.locator("#theme").click()
        assert page.locator("html").get_attribute("data-theme")=="dark"
        no_overflow(page)
        page.locator('[data-view="all"]').click()
        capture(page,"opportunities-dark-mobile")
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator("#theme").click()
        page.locator('[data-layout="grid"]').click()
        no_overflow(page)
        capture(page,"opportunities-desktop")
        page.locator('[data-view="calendar"]').click()
        capture(page,"opportunity-calendar")
        page.locator('[data-view="stats"]').click()
        capture(page,"opportunity-analytics")
        assert not errors,errors
        print(json.dumps(results,ensure_ascii=False))
        browser.close()
    if server:
        server.shutdown()


if __name__=="__main__":
    run()
