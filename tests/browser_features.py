"""Browser checks for local-only sharing, calendar export and feed controls."""
import functools, json, os, threading, sys, traceback

# GitHub annotations retain the actionable traceback even when raw job logs
# are inaccessible; never suppress the exception or change the exit status.
if os.getenv("GITHUB_ACTIONS"):
    def report_error(kind, value, trace):
        message="".join(traceback.format_exception(kind,value,trace)).replace("%", "%25").replace("\n", "%0A").replace("\r", "%0D")
        print("::error::"+message, flush=True)
        sys.__excepthook__(kind,value,trace)
    sys.excepthook=report_error
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory='site'))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':os.environ['NABD_CHROMIUM']} if os.getenv('NABD_CHROMIUM') else {}))
        for width,height in [(375,812),(1280,800)]:
            for theme in ('light','dark'):
                ctx=browser.new_context(viewport={'width':width,'height':height},permissions=['clipboard-read','clipboard-write'])
                ctx.add_init_script(f"localStorage.setItem('nabdh-theme','{theme}');localStorage.setItem('nabdh-saved',JSON.stringify(['op:telethon-2026']));sessionStorage.setItem('nabdh_intro_seen','1')")
                page=ctx.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(base,wait_until='networkidle');expect(page.locator('#reading-streak')).to_be_visible()
                expect(page.locator('#edition-availability bdi')).to_have_count(1)
                page.locator('#copy-digest').click();expect(page.locator('.motion-notice')).to_contain_text('تم نسخ موجز اليوم')
                assert 'أبرز الأخبار' in page.evaluate('navigator.clipboard.readText()')
                assert sum('أنثروبيك' in title and 'تدريب' in title for title in page.locator('#edition-stories strong').all_text_contents()) <= 1
                page.goto(base+'?section=projects',wait_until='networkidle')
                buttons=page.locator('[data-project-compare]');buttons.nth(0).click();buttons.nth(1).click();page.locator('#compare-selected').click()
                expect(page.locator('.project-compare-grid article')).to_have_count(2);page.locator('[data-close-compare]').click()
                page.locator('#feedGrid .card-preferences summary').first.click()
                page.locator('[data-pin-topic]').first.click();expect(page.locator('#feed-pref-indicator')).to_be_visible()
                assert page.evaluate("JSON.parse(localStorage.getItem('nabdh-prefs-v1')).pinned.length") == 1
                page.locator('#reading-settings').click();page.locator('#feed-preferences-reset').click();page.locator('[data-close-preferences]').click()
                page.locator('#feedGrid').click(position={'x':1,'y':1});page.keyboard.press('j')
                assert page.evaluate("document.activeElement.matches('[data-card-open]')")
                page.keyboard.press('k');page.keyboard.press('?');expect(page.locator('#shortcuts-title')).to_be_visible();page.keyboard.press('Escape')
                page.locator('#feedGrid [data-open]').first.click();expect(page.locator('.reader-dock')).to_be_visible()
                page.locator('[data-dock="link"]').click();expect(page.locator('.motion-notice')).to_contain_text('تم نسخ رابط التفاصيل')
                page.locator('[data-dock="card"]').click();expect(page.locator('.share-card-dialog canvas')).to_be_visible()
                assert page.locator('.share-card-dialog canvas').evaluate('(c)=>[c.width,c.height]')==[1200,675]
                with page.expect_download() as dl: page.get_by_role('button',name='تحميل PNG').click()
                assert dl.value.suggested_filename.endswith('.png')
                page.keyboard.press('Escape');expect(page.locator('#detailWrap')).to_be_visible();page.locator('#closeDetail').click()
                page.goto(base+'opportunities/?view=calendar',wait_until='networkidle');expect(page.locator('#saved-count')).to_have_text('١');expect(page.locator('#saved-tab-count')).to_have_text('١')
                expect(page.locator('#calendar')).to_be_visible();assert '١ موعد' not in page.locator('#month-agenda').inner_text()
                page.goto(base+'opportunities/',wait_until='networkidle')
                with page.expect_download() as dl: page.locator('[data-card-ics]').first.click()
                content=open(dl.value.path(),encoding='utf-8').read();assert 'BEGIN:VCALENDAR' in content and 'BEGIN:VALARM' in content and 'Asia/Riyadh' in content and 'URL:' in content
                page.locator('[data-share-card]').first.click();expect(page.locator('.share-card-dialog canvas')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth-innerWidth')==0
                assert not errors,errors
                ctx.close()
        browser.close()
    print('Share, digest, streak, comparison, reader, calendar and saved counts passed in four viewports/themes')
finally: server.shutdown()
