"""Browser regression test: news items (kind: "news") that carry editorial
improvements/spinoffs/religious ideas render the three study sections in the
detail panel, support showProposal(), and appear in the navigable ideas /
religious views.

Run with Playwright + Chromium:
  NBD... none required; serves site/ over a local ThreadingHTTPServer.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import functools
import json
import os
import threading
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def _idea(title, kind):
    base = {
        "problem": "مشكلة تجريبية usada في الاختبار الآلي لواجهة الأخبار.",
        "approach": "نهج تجريبي لتنفيذ الفكرة والتحقق منها.",
        "stack": "بايثون، واجهة ويب",
        "metric": "مقياس تجريبي قابل للتحقق",
        "difficulty": "منخفضة؛ تقدير أسبوع",
        "risks": "مخاطر تجريبية فقط، لا أثر لها على بيانات حقيقية.",
        "steps": ["الخطوة الأولى", "الخطوة الثانية", "الخطوة الثالثة"],
        "sources": [{"title": "المصدر التجريبي", "url": "https://example.com"}],
    }
    return dict(base, title=title)


def run():
    base = os.getenv("NABD_BROWSER_URL")
    server = None
    if not base:
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(ROOT / "site"))
        )
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/"
    base = base.rstrip("/") + "/"
    origin = urlsplit(base).netloc

    feed = json.loads((ROOT / "site/data/feed.json").read_text(encoding="utf-8"))["items"]
    news = next(item for item in feed if item["kind"] == "news")
    news_id = news["id"]

    real_editorial = json.loads((ROOT / "site/data/editorial.json").read_text(encoding="utf-8"))
    real_index = json.loads((ROOT / "site/data/editorial-index.json").read_text(encoding="utf-8"))

    # Full editorial entry for the news item (10 ideas per group).
    full_entry = {
        "url": news["url"],
        "titleAr": "عنوان خبر تجريبي للأخبار",
        "summaryAr": "ملخص الخبر التجريبي المستخدم في اختبار واجهة الأخبار.",
        "whyItMatters": "لماذا يهم هذا الخبر التجريبي",
        "reviewedAt": "2026-11-30T00:00:00+00:00",
        "basis": "readme",
        "sources": [{"title": "المصدر", "url": news["url"]}],
        "improvements": [_idea(f"تحسين-أخبار-تجريبي رقم {i+1}", "improvements") for i in range(10)],
        "spinoffs": [_idea(f"مشروع-أمامي-أخبار رقم {i+1}", "spinoffs") for i in range(10)],
        "religious": [_idea(f"خدمة-أخبار-دينية رقم {i+1}", "religious") for i in range(10)],
    }
    editorial_items = dict(real_editorial["items"])
    editorial_items[news_id] = full_entry
    full_editorial = {"version": 1, "items": editorial_items}

    # Index entry so loadDetailEditorial is triggered for this news item.
    index_items = dict(real_index["items"])
    index_items[news_id] = {
        "url": news["url"],
        "titleAr": "عنوان خبر تجريبي للأخبار",
        "summaryAr": "ملخص الخبر التجريبي المستخدم في اختبار واجهة الأخبار.",
        "hasStudy": True,
    }
    full_index = {"version": 1, "items": index_items}

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = browser.new_context(viewport={"width": 1440, "height": 1000})
        page = context.new_page()

        def handle_index(route):
            route.fulfill(json=full_index)

        def handle_editorial(route):
            route.fulfill(json=full_editorial)

        # Playwright matches routes last-registered-first, so the catch-all that
        # blocks external hosts has to be registered *before* the JSON mocks.
        # With the old order the catch-all shadowed both editorial mocks, the real
        # editorial.json was served, and the three study sections never appeared.
        page.route(
            "**/*",
            lambda route: route.continue_()
            if urlsplit(route.request.url).netloc == origin
            else route.abort(),
        )
        page.route("**/snapshot.json", lambda route: route.fulfill(status=404, body="legacy fixture"))
        page.route("**/data/editorial-index.json", handle_index)
        page.route("**/data/editorial.json", handle_editorial)

        page.goto(base, wait_until="domcontentloaded")
        page.wait_for_selector(".article-card")

        # Open the news item detail via its item hash (progressive detail load).
        page.evaluate("id => location.hash = 'item=' + encodeURIComponent(id)", news_id)
        expect(page.locator("#detailTitle")).to_be_visible()

        # The three editorial idea sections must render once the full editorial
        # loads (progressive detail loading re-renders the panel).
        expect(page.locator("#study-improvements")).to_be_visible()
        expect(page.locator("#study-spinoffs")).to_be_visible()
        expect(page.locator("#study-religious")).to_be_visible()

        expect(page.locator("#study-improvements h3")).to_contain_text("تطويرات للمشروع نفسه")
        expect(page.locator("#study-spinoffs h3")).to_contain_text("مشاريع جديدة مستقلة")
        expect(page.locator("#study-religious h3")).to_contain_text("استخدامات دينية نافعة")

        expect(page.locator("#study-improvements .study-entry")).to_have_count(10)
        expect(page.locator("#study-spinoffs .study-entry")).to_have_count(10)
        expect(page.locator("#study-religious .study-entry")).to_have_count(10)

        # Opening a study entry must invoke showProposal() and render a proposal.
        page.locator("#study-improvements .study-entry").first.click()
        expect(page.locator(".proposal-header")).to_be_visible()
        expect(page.locator("#detailTitle")).to_contain_text("تحسين-أخبار-تجريبي رقم 1")
        page.locator("#backToProject").click()
        expect(page.locator("#study-improvements")).to_be_visible()

        # The Reader makes the page behind it inert while it is open, so it has to
        # be dismissed before the nav can be driven. Clicking through the modal
        # background is not behaviour we want to support.
        page.keyboard.press("Escape")
        expect(page.locator("#detailWrap")).to_be_hidden()

        # The navigable ideas view must include news items with editorial ideas.
        # The list holds every project and news proposal and is paged eight at a
        # time, so rank is not a contract: search for the item rather than
        # assuming it lands on the first page.
        page.locator('[data-nav="ideas"]').click()
        expect(page.locator("#sectionTitle")).to_have_text("أفكار للمشاريع")
        page.wait_for_selector(".article-card")
        page.fill("#searchInput", "مشروع-أمامي-أخبار")
        expect(page.locator(".article-card").first).to_contain_text("مشروع-أمامي-أخبار رقم 1")

        # The navigable religious view must include news items with editorial ideas.
        page.locator('[data-nav="religious"]').click()
        expect(page.locator("#sectionTitle")).to_have_text("استخدامات دينية")
        page.wait_for_selector(".article-card")
        page.fill("#searchInput", "خدمة-أخبار-دينية")
        expect(page.locator(".article-card").first).to_contain_text("خدمة-أخبار-دينية رقم 1")

        page.close()
        browser.close()

    if server:
        server.shutdown()


if __name__ == "__main__":
    run()
