"""Chromium regression for private notes, thirty independent ideas and portability."""
import functools
import json
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory='site'))
Thread(target=server.serve_forever, daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}/'
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=['--no-sandbox'],**({'executable_path':os.environ['NABD_CHROMIUM']} if os.getenv('NABD_CHROMIUM') else {}))
        for width in (375, 1280):
            for theme in ('light','dark'):
                page=browser.new_page(viewport={'width':width,'height':900},accept_downloads=True)
                page.add_init_script(f"localStorage.setItem('nabdh-theme','{theme}'); sessionStorage.setItem('nabdh_intro_seen','1')")
                errors=[]
                page.on('pageerror',lambda error:errors.append(str(error)))
                page.goto(base+'?section=projects',wait_until='networkidle')
                card=page.locator('#feedGrid .article-card').first
                note=card.locator('.personal-note'); expect(note).to_be_visible()
                note.locator('[data-note-toggle]').click()
                note.locator('textarea').fill(f'ملاحظة {width} {theme}')
                note.locator('[data-note-save]').click()
                expect(page.locator('#detailWrap')).to_be_hidden()
                expect(note.locator('.note-dot')).to_be_visible()
                ident=note.get_attribute('data-note-id')
                card.locator('[data-open]').click()
                reader=page.locator('#detailContent .personal-note')
                expect(reader.locator('textarea')).to_have_value(f'ملاحظة {width} {theme}')
                reader.locator('textarea').fill('تحرير من القارئ')
                reader.locator('[data-note-save]').click()
                page.locator('#closeDetail').click()
                expect(note.locator('textarea')).to_have_value('تحرير من القارئ')
                page.reload(wait_until='networkidle')
                expect(page.locator('#feedGrid .personal-note').first.locator('.note-dot')).to_be_visible()
                page.goto(base+'?section=library',wait_until='networkidle')
                expect(page.locator('#feedGrid .personal-note').first).to_be_visible()
                page.goto(base+'?section=ideas',wait_until='networkidle')
                board=page.locator('#personal-ideas-board');expect(board).to_be_visible()
                idea_card=page.locator('#feedGrid .article-card').first
                idea_note=idea_card.locator('.personal-note')
                expect(idea_note).to_be_visible()
                idea_id=idea_note.get_attribute('data-note-id')
                idea_note.locator('[data-note-toggle]').click()
                idea_note.locator('textarea').fill('ملاحظة للفكرة')
                idea_note.locator('[data-note-save]').click()
                idea_card.locator('.title-open').click()
                idea_reader=page.locator('#detailContent .personal-note')
                expect(idea_reader).to_have_attribute('data-note-id',idea_id)
                expect(idea_reader.locator('textarea')).to_have_value('ملاحظة للفكرة')
                page.locator('#closeDetail').click()
                assert board.locator('[data-idea-toggle]').count()==30
                for i in range(1,31):
                    slot=board.locator(f'[data-idea-slot="{i}"]')
                    slot.locator('[data-idea-toggle]').click()
                    slot.locator('textarea').fill(f'فكرة رقم {i}')
                    slot.locator('[data-idea-save]').click()
                expect(board.locator('[data-idea-count]')).to_contain_text('٣٠ من ٣٠')
                assert len(page.evaluate("JSON.parse(localStorage.getItem('nabdh-30-ideas-v1'))"))==30
                page.reload(wait_until='networkidle')
                expect(board.locator('[data-idea-count]')).to_contain_text('٣٠ من ٣٠')
                page.goto(base+'?section=saved',wait_until='networkidle')
                page.locator('#notes-filter').click()
                expect(page.locator(f'.personal-note[data-note-id="{ident}"]')).to_be_visible()
                page.locator('#reading-settings').click()
                with page.expect_download() as download:
                    page.locator('[data-personal-export="json"]').click()
                data=json.loads(download.value.path().read_text())
                assert data['notes'][ident]['text']=='تحرير من القارئ' and len(data['ideas'])==30
                if width==1280 and theme=='dark':
                    page.evaluate("localStorage.removeItem('nabdh-notes-v1');localStorage.removeItem('nabdh-30-ideas-v1')")
                    page.locator('[data-personal-import]').set_input_files(str(download.value.path()))
                    page.wait_for_function("() => localStorage.getItem('nabdh-notes-v1') !== null")
                    assert page.evaluate("Object.keys(JSON.parse(localStorage.getItem('nabdh-30-ideas-v1'))).length")==30
                assert not errors,errors
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                page.close()
        browser.close()
    print('Personal notes and 30 slots: 4 theme/viewport combinations passed')
finally:
    server.shutdown()
