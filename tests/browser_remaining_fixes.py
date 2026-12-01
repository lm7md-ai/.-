"""Regress the remaining count/deadline, shortcut and positioning defects."""
import functools, json, os, threading
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from playwright.sync_api import sync_playwright, expect

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory='site'))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
fixtures=json.loads(Path('site/data/opportunities.json').read_text(encoding='utf-8'))
fixtures['items']=fixtures['items'][:7]
for i,item in enumerate(fixtures['items']):
    item.update(status='open',registrationStart='2026-11-29',registrationDeadline=('2026-12-03' if i==0 else '2026-12-30' if i==1 else f'2027-01-{i:02}'),startDate='2027-02-01',endDate='2027-02-02',reviewedAt='2026-11-30T09:00:00Z')
expected=fixtures['items'][0]['id']
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':os.environ['NABD_CHROMIUM']} if os.getenv('NABD_CHROMIUM') else {}))
        for width,height in [(375,812),(1280,800)]:
            for theme in ('light','dark'):
                ctx=browser.new_context(viewport={'width':width,'height':height},permissions=['clipboard-read','clipboard-write'])
                ctx.add_init_script(f"localStorage.setItem('nabdh-theme','{theme}');sessionStorage.setItem('nabdh_intro_seen','1')")
                page=ctx.new_page();page.clock.set_fixed_time('2026-12-01T09:00:00Z')
                page.route('**/snapshot.json',lambda route:route.fulfill(status=404))
                page.route('**/data/opportunities.json',lambda route:route.fulfill(json=fixtures))
                page.goto(base,wait_until='networkidle')
                figure=page.locator('#edition-availability bdi.num-iso');expect(figure).to_have_text('٧');expect(figure).to_have_attribute('dir','ltr')
                assert page.locator('#edition-availability').inner_text()=='مفتوحة للتسجيل: ٧ فرصة'
                screenshot=os.getenv('NABD_REMAINING_SCREENSHOTS')
                if screenshot:
                    Path(screenshot).mkdir(parents=True,exist_ok=True)
                    page.locator('#opportunity-brief').scroll_into_view_if_needed()
                    page.screenshot(path=str(Path(screenshot)/f'{width}-{theme}-home.png'))
                pill=page.locator('#reading-streak');assert pill.evaluate("e=>getComputedStyle(e).width!=='0px' && e.getBoundingClientRect().width < e.parentElement.getBoundingClientRect().width-10")
                for key,code,shift in [('?','Unidentified',False),('؟','Unidentified',False),('/','Slash',True)]:
                    page.locator('body').dispatch_event('keydown',{'key':key,'code':code,'shiftKey':shift,'bubbles':True})
                    expect(page.locator('#shortcuts-title')).to_be_visible();page.keyboard.press('Escape');expect(page.locator('#shortcuts-title')).to_have_count(0)
                page.keyboard.press('Shift+/');expect(page.locator('#shortcuts-title')).to_be_visible();page.keyboard.press('Escape')
                page.locator('#searchInput').focus();page.locator('#searchInput').dispatch_event('keydown',{'key':'؟','bubbles':True});expect(page.locator('#shortcuts-title')).to_have_count(0)
                page.evaluate("() => {const e=document.createElement('div');e.setAttribute('contenteditable','');e.id='editable-test';document.body.append(e)}")
                page.locator('#editable-test').focus();page.locator('#editable-test').dispatch_event('keydown',{'key':'?','bubbles':True});expect(page.locator('#shortcuts-title')).to_have_count(0)
                page.locator('#feedGrid [data-open]').first.click();page.locator('[data-dock="link"]').click()
                expect(page.locator('.motion-notice')).to_contain_text('تم نسخ رابط التفاصيل');page.wait_for_timeout(500)
                toast=page.locator('.motion-notice').bounding_box();dock=page.locator('.reader-dock').bounding_box()
                assert toast['y']+toast['height']<=dock['y'],(width,theme,toast,dock)
                if screenshot: page.screenshot(path=str(Path(screenshot)/f'{width}-{theme}-toast.png'))
                page.locator('[data-dock="card"]').click();dialog=page.locator('.share-card-dialog');expect(dialog).to_be_visible();page.wait_for_timeout(500);box=dialog.bounding_box()
                assert abs((box['x']+box['width']/2)-width/2)<2,(width,theme,box)
                assert abs((box['y']+box['height']/2)-height/2)<2,(height,theme,box)
                if screenshot: page.screenshot(path=str(Path(screenshot)/f'{width}-{theme}-share.png'))
                page.keyboard.press('Escape');page.locator('#closeDetail').click()
                page.goto(base+'opportunities/',wait_until='networkidle')
                expect(page.locator('#open-count')).to_have_text('٧');expect(page.locator('#next-registration')).to_have_attribute('href','#op='+expected)
                expect(page.locator('#next-registration bdi')).to_have_text('٣ ديسمبر')
                expect(page.locator('#deadline-track [data-open-opportunity]').first).to_have_attribute('data-open-opportunity',expected)
                expect(page.locator('#deadline-track .deadline-date').first).to_have_text('٣ ديسمبر')
                assert page.evaluate('document.documentElement.scrollWidth-innerWidth')==0
                screenshot=os.getenv('NABD_REMAINING_SCREENSHOTS')
                if screenshot:
                    Path(screenshot).mkdir(parents=True,exist_ok=True)
                    page.screenshot(path=str(Path(screenshot)/f'{width}-{theme}-opportunities.png'))
                ctx.close()
        browser.close()
    print('Remaining defects: count, earliest deadline, shortcuts and positioning pass in both themes and viewports')
finally: server.shutdown()
