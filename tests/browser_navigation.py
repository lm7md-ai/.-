"""Regression: directory links navigate, theme sticks, decorations stay contained."""
import functools, os, threading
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
        for width in (375,1280):
            page=browser.new_page(viewport={'width':width,'height':812})
            page.add_init_script("sessionStorage.setItem('nabdh_intro_seen','1')")
            for start in ('opportunities/','opportunities/?view=calendar'):
                for label,slug in [('all',''),('مفتوح المصدر','projects'),('library','library'),('ideas','ideas'),('religious','religious'),('saved','saved')]:
                    page.goto(base+start,wait_until='domcontentloaded')
                    page.locator(f'.primary-nav [data-nav="{label}"]').click()
                    page.wait_for_url(lambda u:'/opportunities/' not in u)
                    assert page.url==base+('?'+'section='+slug if slug else ''),page.url
                page.goto(base+start,wait_until='networkidle')
                page.evaluate("localStorage.setItem('nabdh-theme','dark')")
                page.reload(wait_until='domcontentloaded')
                page.locator('#theme').click()
                expect(page.locator('html')).to_have_attribute('data-theme','light')
                page.mouse.wheel(0,700);page.wait_for_timeout(500)
                assert page.evaluate('scrollY')>0
                expect(page.locator('html')).to_have_attribute('data-theme','light')
            page.goto(base,wait_until='networkidle')
            box=page.locator('.status-beam .pulse-beam').bounding_box()
            assert box['width']<=100 and box['height']<=20,box
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.close()
        browser.close()
    print('Navigation, calendar scroll, theme and pulse containment passed')
finally: server.shutdown()
