"""Browser smoke tests for the editorial site and opportunity directory.

Run with Playwright and Chromium. Set NABD_BROWSER_URL for a deployed target,
NABD_CHROMIUM for an installed binary, and NABD_SCREENSHOTS to capture evidence.
"""
from datetime import datetime, timedelta, timezone
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import threading
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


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
      const lcp = window.nabdLcp;
      return {dcl: Math.round(timing.domContentLoadedEventEnd), response: Math.round(timing.responseEnd),
        lcp: lcp ? Math.round(lcp) : null, cls: window.nabdCls || 0,
        localRequests: assets.length, localEncodedKB: Math.round(assets.reduce((sum,x)=>sum+x.encodedBodySize,0)/1024)};
    }""")


def audit(page,name,results):
    axe=os.getenv("NABD_AXE")
    if axe:
        page.add_script_tag(path=axe)
        results[name+"_axe"]=page.evaluate("""async () => {
          const result=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}});
          return {passes:result.passes.length,violations:result.violations.map(x=>({id:x.id,targets:x.nodes.map(n=>n.target)}))};
        }""")

def check_delayed_data(context, base):
    page=context.new_page()
    held={"library":[], "editorial":[]}
    page.route("**/snapshot.json",lambda route:route.fulfill(status=404,body='legacy fixture'))
    page.route("**/data/library.json",lambda route:held["library"].append(route))
    page.route("**/data/editorial.json",lambda route:held["editorial"].append(route))
    try:
        page.goto(base,wait_until="domcontentloaded")
        expect(page.locator(".article-card").first).to_be_visible()

        page.locator("#global-search").click()
        page.locator('[data-search-type="فرصة سعودية"]').click()
        page.locator("#site-query").fill("Telethon")
        expect(page.locator("#site-search-results a").first).to_contain_text("فرصة سعودية")
        page.keyboard.press("Escape")
        expect(page.locator("#search-dialog")).not_to_be_visible()

        data_folder=ROOT/"site/data"
        items=json.loads((data_folder/"feed.json").read_text(encoding="utf8"))["items"]
        indexed=json.loads((data_folder/"editorial-index.json").read_text(encoding="utf8"))["items"]
        reviewed=next(item for item in items if item["kind"]=="news" and indexed.get(item["id"],{}).get("url")==item["url"])
        page.evaluate("id => location.hash = 'item=' + encodeURIComponent(id)",reviewed["id"])
        expect(page.locator("#detailTitle")).to_be_visible()
        expect(page.get_by_role("link",name="اقرأ الخبر من المصدر")).to_be_visible()
        expect(page.locator("#news-editorial")).to_contain_text("جارٍ تحميل الشرح المخصص")
        page.locator("#closeDetail").click()

        page.locator('[data-nav="ideas"]').click()
        expect(page.locator("#sectionTitle")).to_have_text("أفكار للمشاريع")
        expect(page.locator("#feedGrid")).to_contain_text("جارٍ تحميل الدراسات")
        held["editorial"].pop().continue_()
        expect(page.locator(".article-card").first).to_be_visible()

        page.locator('[data-nav="library"]').click()
        expect(page.locator("#feedGrid")).to_contain_text("جارٍ تحميل المكتبة")
        held["library"].pop().continue_()
        expect(page.locator(".article-card").first).to_be_visible()
    finally:
        for routes in held.values():
            for route in routes:
                route.abort()
        page.close()

def check_motion(browser, base):
    context=browser.new_context(reduced_motion="no-preference",viewport={"width":390,"height":850})
    try:
        page=context.new_page()
        page.goto(base,wait_until="domcontentloaded")
        expect(page.locator(".article-card").first).to_be_visible()
        band=page.locator(".masthead").evaluate("""element => {
          const style=getComputedStyle(element,'::after');
          return [style.backgroundImage,style.animationName];
        }""")
        assert "conic-gradient" in band[0] and band[1]=="nabd-draw-band",band
        expect(page.locator("#edition")).to_have_attribute("data-signal-visible","")
        assert page.locator(".lead-media .motion-signal i").last.evaluate("(el)=>getComputedStyle(el).animationName")=="nabd-beat"
        art=page.locator("#edition-lead .scene-art")
        assert art.evaluate("(el)=>el.decode().then(()=>el.naturalWidth)")>0
        assert art.evaluate("(el)=>getComputedStyle(el).animationName")=="nabd-scene-open"
        marker=page.locator(".primary-nav .nav-motion-marker")
        expect(marker).to_have_attribute("style",re.compile("--nav-x:"))
        initial_marker=marker.get_attribute("style")
        page.locator('[data-nav="مفتوح المصدر"]').click()
        expect(page).to_have_url(re.compile(r"\?section=projects$"))
        expect(marker).not_to_have_attribute("style",initial_marker)
        project=page.locator("#feedGrid .article-card").first
        assert project.evaluate("""el => new Promise(resolve=>{
          let attempts=0;
          el.scrollIntoView({block:'center'});
          function check(){
            if(el.getAnimations().length>0){resolve(true);return;}
            if(++attempts===30){resolve(false);return;}
            requestAnimationFrame(check);
          }
          requestAnimationFrame(check);
        })""")
        expect(page.locator(".motion-progress")).to_have_attribute("style",re.compile("scaleX"))
        project.locator(".card-content").evaluate("""element=>{
          for(const [type,x] of [['pointerdown',50],['pointermove',115],['pointerup',115]]){
            element.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerType:'touch',isPrimary:true,pointerId:7,clientX:x,clientY:200}));
          }
        }""")
        expect(project.locator(".swipe-actions")).to_be_visible()
        project.locator(".swipe-actions").get_by_role("button",name="حفظ",exact=True).click()
        expect(page.locator("#saved-count")).to_have_text("١")
        expect(page.locator(".motion-notice")).to_contain_text("تمت الإضافة إلى المحفوظات")
        expect(project.locator("[data-save]")).to_have_attribute("aria-pressed","true")
        expect(project.locator(".motion-burst")).to_be_visible()
        page.locator("#global-search").click()
        expect(page.locator("#search-dialog")).to_be_visible()
        assert page.locator("#search-dialog").evaluate("(el)=>getComputedStyle(el).animationName")=="nabd-enter-panel"
        page.keyboard.press("Escape")
        page.reload(wait_until="domcontentloaded")
        expect(page.locator("#sectionTitle")).to_have_text("مشاريع مفتوحة المصدر")
        page.go_back(wait_until="domcontentloaded")
        expect(page.locator("#sectionTitle")).to_have_text("أخبار التقنية")

        page.goto(base+"opportunities/",wait_until="domcontentloaded")
        expect(page.locator("#cards .card").first).to_be_visible()
        assert page.locator(".directory-art .scene-art").evaluate("(el)=>el.decode().then(()=>el.naturalWidth)")>0
        page.locator("#cards [data-compare]").first.click()
        expect(page.locator("#comparison-count")).to_have_text("١")
        page.locator("#clear-comparison").click()
        assert page.evaluate("""() => {
          document.querySelector('.views [data-view="calendar"]').click();
          return document.querySelector('.calendar-grid').getAnimations().length > 0;
        }""")
        assert page.evaluate("""() => {
          document.querySelector('[data-month="-1"]').click();
          const animation=document.querySelector('.calendar-grid').getAnimations()[0];
          return animation.effect.getKeyframes()[0].transform.includes('-16px');
        }""")
        assert page.evaluate("""() => {
          document.querySelector('.views [data-view="stats"]').click();
          return document.querySelector('#dashboard .mini').getAnimations().length > 0;
        }""")
        page.locator("#reading-settings").click()
        page.locator("#motion-mode").select_option("off")
        expect(page.locator("html")).to_have_attribute("data-motion","off")
        page.goto(base,wait_until="domcontentloaded")
        expect(page.locator("html")).to_have_attribute("data-motion","off")
        expect(page.locator(".article-card").first).to_be_visible()
        page.locator("#reading-settings").click()
        expect(page.locator("#motion-mode")).to_have_value("off")
        page.locator("#motion-mode").select_option("system")
        expect(page.locator("html")).to_have_attribute("data-motion","on")
        page.emulate_media(reduced_motion="reduce")
        expect(page.locator("html")).to_have_attribute("data-motion","off")
        assert page.locator(".masthead").evaluate("(el)=>getComputedStyle(el,'::after').animationName")=="none"
        assert art.evaluate("(el)=>getComputedStyle(el).animationName")=="none"
        assert not page.locator("#preferences-dialog").evaluate("(el)=>el.getAnimations().length")
        expect(page.locator(".motion-progress")).to_be_hidden()
    finally:
        context.close()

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
        engine=os.getenv("NABD_BROWSER_ENGINE","chromium")
        browser=getattr(p,engine).launch(headless=True,args=["--no-sandbox"] if engine=="chromium" else [],
                                         **({"executable_path":executable} if executable else {}))
        context=browser.new_context(viewport={"width":1440,"height":1000}, reduced_motion="reduce",color_scheme="light",bypass_csp=bool(os.getenv("NABD_AXE")))
        page=context.new_page()
        if engine=="chromium":
            context.grant_permissions(["clipboard-read","clipboard-write"])
        if server:
            page.route("**/*",lambda route:route.continue_() if urlsplit(route.request.url).netloc==origin else route.abort())
            page.route("**/snapshot.json",lambda route:route.fulfill(status=404,body='legacy fixture'))
        page.add_init_script("""window.nabdCls=0; new PerformanceObserver(list=>{
          for(const entry of list.getEntries()) if(!entry.hadRecentInput) window.nabdCls+=entry.value;
        }).observe({type:'layout-shift',buffered:true});
        if(PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint')) new PerformanceObserver(list=>{window.nabdLcp=list.getEntries().at(-1)?.startTime;}).observe({type:'largest-contentful-paint',buffered:true});""")
        errors=[]
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(base,wait_until="domcontentloaded")
        page.wait_for_selector(".article-card")
        no_overflow(page)
        expect(page.locator("#edition-stories button").first).to_be_visible()
        expect(page.locator("#edition-lead h2 button")).to_be_visible()
        page.locator("#reading-settings").click()
        page.locator("#reading-size").select_option("large")
        expect(page.locator("html")).to_have_attribute("data-reading-size","large")
        page.reload()
        expect(page.locator("html")).to_have_attribute("data-reading-size","large")
        page.locator("#reading-settings").click()
        page.locator("#reading-size").select_option("standard")
        page.locator('[data-close-preferences]').click()
        page.wait_for_selector(".article-card")
        assert page.evaluate("fetch('./assets/riyadh-guide.webp').then(response=>response.ok)")
        page.wait_for_timeout(300)
        capture(page,"after-home-desktop")
        results={"home":metrics(page)}
        audit(page,'home',results)
        for section in ["مفتوح المصدر","library","ideas","religious","saved","all"]:
            page.locator(f'[data-nav="{section}"]').click()
            expect(page.locator(f'[data-nav="{section}"]')).to_have_attribute('aria-current','page')
            if section!="saved":
                expect(page.locator(".article-card").first).to_be_visible()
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
        page.reload()
        expect(page.locator("#edition")).to_be_visible()
        page.evaluate("window.scrollTo(0,0)")
        no_overflow(page)
        capture(page,"after-home-mobile")
        toggle=page.locator("#edition-digest-toggle")
        expect(page.locator("#edition-stories")).not_to_be_visible()
        toggle.click()
        expect(page.locator("#edition-stories button").first).to_be_visible()
        toggle.click()
        page.keyboard.press("Control+k")
        page.locator('[data-search-type="فرصة سعودية"]').click()
        page.locator("#site-query").fill("Telethon")
        result=page.locator("#site-search-results a").first
        expect(result).to_contain_text("فرصة سعودية")
        page.locator("#site-query").press("ArrowDown")
        expect(result).to_be_focused()
        result.press("Enter")
        page.wait_for_selector("#detail-title")
        assert "تيليثون" in page.locator("#detail-title").inner_text()
        assert page.locator("#details").get_by_text("مرشد باقات قابل للتفسير").count()==1
        capture(page,"opportunity-detail-mobile")
        follow=page.locator('#details [data-follow="organizers"]')
        follow.click()
        expect(follow).to_have_attribute("aria-pressed","true")
        page.locator('[data-share]').click()
        if engine=="chromium":
            assert "#op=telethon-2026" in page.evaluate("navigator.clipboard.readText()")
        else:
            assert "#op=telethon-2026" in page.url
        with page.expect_download() as download:
            page.locator('[data-ics="deadline"]').click()
        assert "BEGIN:VCALENDAR" in Path(download.value.path()).read_text()
        page.keyboard.press("Escape")
        page.wait_for_selector("#dialog",state="hidden")
        no_overflow(page)
        page.goto(base+"opportunities/",wait_until="domcontentloaded")
        page.wait_for_selector('.card')
        page.wait_for_timeout(300)
        no_overflow(page)
        capture(page,"opportunities-mobile")
        results["opportunities_mobile"]=metrics(page)
        audit(page,"opportunities_light",results)
        page.locator('.intro [data-view="closing"]').click()
        expect(page.locator("#result-title")).to_contain_text("أقرب مهلة")
        expect(page.locator(".card").first).to_be_visible()
        assert "view=closing" in page.url
        page.locator('.views [data-view="following"]').click()
        expect(page.locator(".card")).to_have_count(1)
        expect(page.locator(".card").first).to_contain_text("تيليثون")
        page.locator('.views [data-view="all"]').click()
        page.locator('#cards [data-compare]').nth(0).click()
        expect(page.locator("#open-comparison")).to_be_disabled()
        page.locator('#cards [data-compare]').nth(1).click()
        page.locator('#open-comparison').click()
        expect(page.locator('#comparison-dialog')).to_be_visible()
        expect(page.locator('#comparison-dialog thead th')).to_have_count(3)
        expect(page.locator('#comparison-dialog')).to_contain_text("آخر التسجيل")
        page.locator('#close-comparison').click()
        page.locator('#clear-comparison').click()
        expect(page.locator('#comparison-bar')).not_to_be_visible()
        page.locator('.views [data-view="preparation"]').click()
        expect(page.locator('#preparation')).to_contain_text("تيليثون")
        page.locator('#preparation [data-analysis]').first.click()
        expect(page.locator('#analysis-section')).to_be_focused()
        page.locator('#dialog .reader-outline').get_by_role("button",name="المصادر",exact=True).click()
        expect(page.locator('#dialog [data-reader-title="المصادر"]')).to_be_focused()
        expect(page.locator('#dialog .reader-outline').get_by_role("button",name="المصادر",exact=True)).to_have_attribute("aria-current","location")
        page.keyboard.press("Escape")
        page.locator('.views [data-view="all"]').click()
        page.locator("#query").fill("تيليثون")
        expect(page.locator(".card")).to_have_count(1)
        page.locator("#reset").click()
        page.locator("#category").select_option("competition")
        assert page.locator(".card").count()>=2
        page.locator('[data-layout="list"]').click()
        assert page.locator(".cards").evaluate("element=>element.classList.contains('list')")
        page.locator("#reset").click()
        page.locator('.card [data-save="telethon-2026"]').click()
        page.locator('[data-view="saved"]').click()
        expect(page.locator(".card")).to_have_count(1)
        page.reload()
        page.locator('[data-view="saved"]').click()
        expect(page.locator(".card")).to_have_count(1)
        page.goto(base)
        page.locator('[data-nav="saved"]').click()
        expect(page.locator("#saved-opportunities")).to_contain_text("تيليثون")
        page.locator("#saved-opportunities a").last.click()
        expect(page.locator("#result-title")).to_contain_text("الفرص المحفوظة")
        expect(page.locator(".card")).to_have_count(1)
        page.locator('[data-view="archive"]').click()
        assert page.locator(".card").count()>0
        page.locator('[data-view="calendar"]').click()
        assert page.locator("[data-day]").count()>=28
        expect(page.locator("#month-agenda")).to_contain_text("جدول الشهر")
        no_overflow(page)
        page.locator('[data-view="stats"]').click()
        assert page.locator("meter").count()>0
        expect(page.locator(".trend")).to_contain_text("تطوّر الفرص مع الوقت")
        no_overflow(page)
        page.locator('.bar-row[data-chart="city"]').first.click()
        assert page.locator("#filter-city").input_value()
        page.locator("#theme").click()
        assert page.locator("html").get_attribute("data-theme")=="dark"
        no_overflow(page)
        page.locator('[data-view="all"]').click()
        page.locator("#refine").evaluate("element=>element.open=false")
        page.evaluate("window.scrollTo(0,0)")
        capture(page,"opportunities-dark-mobile")
        audit(page,"opportunities_dark",results)
        page.set_viewport_size({"width":1440,"height":1000})
        page.locator("#theme").click()
        page.locator('[data-layout="grid"]').click()
        page.locator("#refine").evaluate("x=>x.open=false")
        no_overflow(page)
        capture(page,"opportunities-desktop")
        page.locator('[data-view="calendar"]').click()
        capture(page,"opportunity-calendar")
        page.locator('[data-view="stats"]').click()
        capture(page,"opportunity-analytics")
        if server and engine=="chromium":
            context.grant_permissions(["clipboard-read","clipboard-write","notifications"])
            page.locator("#notifications").click()
            expect(page.locator("#notification-status")).to_contain_text("الإشعارات مفعّلة")
            assert page.evaluate("(async()=>Boolean((await navigator.serviceWorker.ready).active))()")
        if server:
            snapshot=json.loads((ROOT/"site/data/opportunities.json").read_text(encoding="utf8"))
            sample=next(item for item in snapshot["items"] if item["id"]=="telethon-2026")
            now=datetime.now(timezone.utc)
            sample.update(registrationStart=(now-timedelta(hours=1)).isoformat(),
                          registrationDeadline=(now+timedelta(hours=2)).isoformat(),
                          startDate=(now+timedelta(hours=15)).isoformat())
            page.add_init_script("""localStorage.setItem('nabd-op-saved','["telethon-2026"]');
              localStorage.removeItem('nabd-op-seen');""")
            page.route("**/data/opportunities.json",lambda route:route.fulfill(json=snapshot))
            page.goto(base+"opportunities/")
            expect(page.locator("#alert-summary")).to_contain_text("ينتهي التسجيل خلال 24 ساعة")
            expect(page.locator("#alert-summary")).to_contain_text("يبدأ البرنامج خلال 24 ساعة")

            stories=[
                {"id":"recent-english","kind":"news","category":"تقنيات","title":"Latest product deals",
                 "publishedAt":now.isoformat(),"url":"https://example.com/deals","image":"https://example.com/deals.webp"},
                {"id":"recent-arabic","kind":"news","category":"برمجة","title":"إصدار جديد من FastAPI 2.0 للمطورين",
                 "publishedAt":(now-timedelta(minutes=5)).isoformat(),"url":"https://example.com/release"},
            ]
            page.route("**/data/feed.json",lambda route:route.fulfill(json={"items":stories}))
            page.goto(base)
            expect(page.locator("#edition-lead h2")).to_have_text("إصدار جديد من FastAPI 2.0 للمطورين")
            expect(page.locator("#edition-lead h2 bdi")).to_have_text("FastAPI 2.0")
            check_delayed_data(context,base)
        assert not errors,errors
        check_motion(browser,base)
        print(json.dumps(results,ensure_ascii=False))
        browser.close()
    if server:
        server.shutdown()


if __name__=="__main__":
    run()
