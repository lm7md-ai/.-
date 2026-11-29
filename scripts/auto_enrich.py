#!/usr/bin/env python3
"""Autonomous editorial research and Arabic enrichment runner for Nabdh.

Uses only Python's standard library. Fetches source articles / GitHub READMEs,
generates structured Arabic editorial entries via the Gemini API when
GEMINI_API_KEY is configured, validates against scripts/editorial.py, and drops
batches into editorial/inbox/ (or imports them directly).
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
from html.parser import HTMLParser
import importlib.util
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "TechPulseArabic/1.0 (+https://github.com; editorial enrichment)"
DEFAULT_MODEL = "gemini-2.5-flash"
MAX_FETCH_BYTES = 400_000
SKIP_HTML_HOSTS = {"news.google.com", "localhost"}


def _load_editorial_module():
    spec = importlib.util.spec_from_file_location("editorial", ROOT / "scripts/editorial.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


editorial = _load_editorial_module()


class _TextExtractor(HTMLParser):
    """Extract readable body text from HTML while skipping scripts and styles."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in ("script", "style", "noscript", "svg"):
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in ("script", "style", "noscript", "svg") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            self._chunks.append(data)

    def text(self, limit: int = 9000) -> str:
        raw = re.sub(r"\s+", " ", html.unescape(" ".join(self._chunks))).strip()
        return raw[:limit].rstrip()


def _is_public_https_url(url: str) -> bool:
    if not editorial.secure_url(url):
        return False
    host = (urlparse(url).hostname or "").lower()
    if host in SKIP_HTML_HOSTS or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return False
    except ValueError:
        pass
    return True


def _http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 12) -> bytes:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = Request(url, headers=req_headers)
    with urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}")
        return resp.read(MAX_FETCH_BYTES)


def fetch_article_context(item: dict) -> tuple[str, str]:
    """Fetch source article text when reachable, else fall back to feed metadata."""
    url = item.get("url", "")
    fallback = f"Title: {item.get('title', '')}\nSource: {item.get('source', '')}\nSummary: {item.get('description', '')}"
    if not _is_public_https_url(url):
        return fallback, "metadata"
    try:
        raw = _http_get(url, {"Accept": "text/html,application/xhtml+xml,*/*;q=0.8"})
        extractor = _TextExtractor()
        extractor.feed(raw.decode("utf-8", errors="replace"))
        body = extractor.text()
        if len(body) >= 300:
            return f"{fallback}\n\nExtracted article text:\n{body}", "article"
    except Exception as exc:
        logging.info("Article fetch fell back to metadata for %s: %s", item.get("id"), str(exc)[:100])
    return fallback, "metadata"


def fetch_project_context(item: dict, github_token: str = "") -> tuple[str, str]:
    """Fetch GitHub README text when available, else fall back to repository metadata."""
    repo = item.get("repo", "")
    fallback = (
        f"Project: {item.get('title', '')} ({repo})\n"
        f"URL: {item.get('url', '')}\n"
        f"Description: {item.get('description', '')}\n"
        f"Language: {item.get('language', '')}\n"
        f"License: {item.get('license', '')}\n"
        f"Topics: {', '.join(item.get('topics') or [])}\n"
        f"Stars: {item.get('stars', 0)} | Forks: {item.get('forks', 0)}"
    )
    if not re.fullmatch(r"[\w.\-]+/[\w.\-]+", repo or ""):
        return fallback, "metadata"
    headers = {"Accept": "application/vnd.github.raw+json", "X-GitHub-Api-Version": "2022-11-28"}
    if github_token:
        headers["Authorization"] = f"Bearer {github_token}"
    try:
        raw = _http_get(f"https://api.github.com/repos/{repo}/readme", headers)
        readme = raw.decode("utf-8", errors="replace")[:9000].strip()
        if len(readme) >= 120:
            return f"{fallback}\n\nREADME:\n{readme}", "readme"
    except Exception as exc:
        logging.info("README fetch fell back to metadata for %s: %s", repo, str(exc)[:100])
    return fallback, "metadata"


def select_candidates(feed_items: list[dict], existing_ids: set[str], news_limit: int, project_limit: int) -> list[dict]:
    """Pick highest-scoring unenriched news (balanced across categories) and projects."""
    unenriched_news = sorted(
        (x for x in feed_items if x.get("kind") == "news" and x.get("id") not in existing_ids),
        key=lambda x: (x.get("score") or 0, x.get("publishedAt", "")),
        reverse=True,
    )
    selected_news: list[dict] = []
    seen_cats: set[str] = set()
    for item in unenriched_news:
        if len(selected_news) >= news_limit:
            break
        cat = item.get("category", "general")
        if cat not in seen_cats:
            selected_news.append(item)
            seen_cats.add(cat)
    for item in unenriched_news:
        if len(selected_news) >= news_limit:
            break
        if item not in selected_news:
            selected_news.append(item)

    unenriched_projects = sorted(
        (x for x in feed_items if x.get("kind") == "project" and x.get("id") not in existing_ids),
        key=lambda x: (x.get("score") or 0, x.get("stars") or 0),
        reverse=True,
    )[:project_limit]
    return selected_news + unenriched_projects


def build_prompt(item: dict, context_text: str, basis_hint: str) -> str:
    """Build strict Arabic JSON enrichment instructions grounded in fetched context."""
    is_project = item.get("kind") == "project"
    extra_schema = (
        '  "overview": "شرح آلية عمل المشروع ومتى يفيد",\n'
        '  "requirements": "متطلبات التشغيل والتكلفة المحتملة والقيود",\n'
        '  "quickStart": "خطوات بداية عملية متوافقة مع التوثيق",\n'
        '  "improvements": [{"title": "...", "problem": "...", "approach": "...", "stack": "...", '
        '"steps": ["1...", "2...", "3..."], "metric": "...", "difficulty": "تقدير الجهد والصعوبة", '
        '"risks": "...", "sources": [{"title": "...", "url": "' + item["url"] + '"}]}],\n'
        '  "spinoffs": [{"title": "...", "problem": "...", "approach": "...", "stack": "...", '
        '"steps": ["1...", "2...", "3..."], "metric": "...", "difficulty": "تقدير الجهد والصعوبة", '
        '"risks": "...", "sources": [{"title": "...", "url": "' + item["url"] + '"}]}]\n'
        if is_project
        else '  "audience": "الفئة المستفيدة",\n'
        '  "nextSteps": ["خطوة عملية قابلة للتنفيذ"]\n'
    )
    return (
        "أنت محرر وباحث المحتوى العربي لمشروع نبض. اكتب كائن JSON واحد فقط صالحاً دون أي نص خارجه.\n"
        "القواعد الإلزامية:\n"
        "- اعتمد فقط على النص المرفق ولا تختلق أرقاماً أو نتائج اختبارات غير مذكورة.\n"
        f'- استخدم القيمة "{basis_hint}" لحقل basis.\n'
        "- إذا كان basis يساوي metadata فوضّح في limitations أنه لم يتسنَّ فتح نص المقال الكامل.\n"
        f'- اجعل كل روابط sources روابط HTTPS حقيقية (منها {item["url"]}).\n'
        "- التزم بالمفاتيح التالية:\n"
        "{\n"
        f'  "url": "{item["url"]}",\n'
        '  "titleAr": "عنوان عربي دقيق (أقل من 250 حرفاً)",\n'
        '  "summaryAr": "ملخص عربي واضح ومفيد",\n'
        '  "whyItMatters": "لماذا يهم القارئ مع فصل الحقائق عن التحليل",\n'
        '  "limitations": "قيود المصدر أو ما لم يتم اختباره",\n'
        f'  "basis": "{basis_hint}",\n'
        f'  "sources": [{{"title": "المصدر الأصلي", "url": "{item["url"]}"}}],\n'
        f"{extra_schema}"
        "}\n\n"
        f"بيانات العنصر والمصدر:\n{context_text}"
    )


def call_gemini(prompt: str, api_key: str, model: str = DEFAULT_MODEL) -> dict:
    """Invoke Gemini generateContent REST API and parse the JSON response."""
    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }).encode("utf-8")
    req = Request(
        endpoint,
        data=payload,
        method="POST",
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
    )
    with urlopen(req, timeout=45) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    raw_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    if raw_text.startswith("```"):
        raw_text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.DOTALL).strip()
    return json.loads(raw_text)


def _normalize_proposals(proposals: object, fallback_url: str, fallback_title: str) -> list[dict]:
    if not isinstance(proposals, list):
        return []
    out: list[dict] = []
    seen_titles: set[str] = set()
    for p in proposals[:10]:
        if not isinstance(p, dict):
            continue
        title = str(p.get("title") or "").strip()
        if not title or title in seen_titles:
            continue
        steps = [str(s).strip()[:1200] for s in (p.get("steps") or []) if str(s).strip()][:12]
        if len(steps) < 3:
            continue
        srcs = [
            {"title": str(s.get("title") or fallback_title).strip()[:300], "url": s["url"]}
            for s in (p.get("sources") or [])
            if isinstance(s, dict) and editorial.secure_url(s.get("url"))
        ] or [{"title": fallback_title[:300], "url": fallback_url}]
        item = {k: str(p.get(k) or "").strip()[:6000] for k in editorial.PROPOSAL_FIELDS}
        if not all(item.values()):
            continue
        item["steps"] = steps
        item["sources"] = srcs[:20]
        seen_titles.add(title)
        out.append(item)
    return out


def sanitize_entry(raw: object, item: dict, basis_hint: str, now_iso: str) -> dict:
    """Enforce schema invariants, safe URLs, and honest review metadata."""
    if isinstance(raw, list) and len(raw) == 1 and isinstance(raw[0], dict):
        raw = raw[0]
    if not isinstance(raw, dict):
        raise ValueError("expected JSON object from model")
    fallback_title = str(item.get("source") or item.get("title") or "المصدر الأصلي").strip()[:300]
    sources = [
        {"title": str(s.get("title") or fallback_title).strip()[:300], "url": s["url"]}
        for s in (raw.get("sources") or [])
        if isinstance(s, dict) and editorial.secure_url(s.get("url")) and str(s.get("title") or "").strip()
    ]
    if not sources:
        sources = [{"title": fallback_title, "url": item["url"]}]

    entry: dict = {
        "url": item["url"],
        "titleAr": str(raw.get("titleAr") or item.get("title") or "").strip()[:300],
        "summaryAr": str(raw.get("summaryAr") or "").strip()[:6000],
        "whyItMatters": str(raw.get("whyItMatters") or "").strip()[:6000],
        "basis": basis_hint if basis_hint in ("metadata", "article", "readme") else "metadata",
        "reviewedAt": now_iso,
        "sources": sources[:20],
    }
    for key in ("audience", "overview", "requirements", "quickStart", "limitations"):
        val = str(raw.get(key) or "").strip()
        if val:
            entry[key] = val[:6000]
    if isinstance(raw.get("nextSteps"), list):
        steps = [str(s).strip()[:1200] for s in raw["nextSteps"] if str(s).strip()][:10]
        if steps:
            entry["nextSteps"] = steps
    if item.get("kind") == "project":
        for p_key in ("improvements", "spinoffs", "religious"):
            cleaned = _normalize_proposals(raw.get(p_key), item["url"], fallback_title)
            if cleaned:
                entry[p_key] = cleaned

    editorial.validate({"version": 1, "items": {item["id"]: entry}})
    return entry


def enrich_batch(
    api_key: str,
    model: str = DEFAULT_MODEL,
    news_limit: int = 6,
    project_limit: int = 1,
    github_token: str = "",
    auto_import: bool = False,
) -> Path | None:
    """Select unenriched feed items, fetch sources, generate entries, and write to inbox."""
    feed = json.loads(editorial.FEED.read_text(encoding="utf-8"))
    current = editorial.validate(json.loads(editorial.EDITORIAL.read_text(encoding="utf-8")))
    candidates = select_candidates(feed["items"], set(current["items"]), news_limit, project_limit)
    if not candidates:
        logging.info("All active feed items are already enriched.")
        return None

    generated: dict[str, dict] = {}
    for item in candidates:
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        if item.get("kind") == "project":
            context_text, basis_hint = fetch_project_context(item, github_token)
        else:
            context_text, basis_hint = fetch_article_context(item)
        try:
            raw = call_gemini(build_prompt(item, context_text, basis_hint), api_key, model=model)
            generated[item["id"]] = sanitize_entry(raw, item, basis_hint, now_iso)
            logging.info("Enriched %s (%s)", item["id"], basis_hint)
        except (HTTPError, URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError) as exc:
            logging.warning("Skipped %s due to error: %s", item.get("id"), str(exc)[:160])

    if not generated:
        logging.warning("No valid editorial entries generated in this run.")
        return None

    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d-%H%M%S")
    editorial.INBOX.mkdir(parents=True, exist_ok=True)
    out_file = editorial.INBOX / f"auto-enrich-{stamp}.json"
    out_doc = editorial.validate({"version": 1, "items": generated})
    out_file.write_text(json.dumps(out_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logging.info("Wrote %d entries to %s", len(generated), out_file)

    if auto_import:
        files, imported, skipped = editorial.import_inbox()
        logging.info("Imported inbox (%d file(s)): %d imported, %d skipped", files, imported, skipped)
    return out_file


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--news-limit", type=int, default=6)
    parser.add_argument("--project-limit", type=int, default=1)
    parser.add_argument("--model", default=os.getenv("NABDH_GEMINI_MODEL", DEFAULT_MODEL))
    parser.add_argument("--import", dest="auto_import", action="store_true")
    parser.add_argument("--require-key", action="store_true")
    args = parser.parse_args()

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        msg = "GEMINI_API_KEY is not set; skipping automated enrichment. Add it to GitHub Repository Secrets to enable 24/7 enrichment."
        if args.require_key:
            logging.error(msg)
            return 1
        logging.info(msg)
        return 0

    enrich_batch(
        api_key=api_key,
        model=args.model,
        news_limit=max(0, min(20, args.news_limit)),
        project_limit=max(0, min(5, args.project_limit)),
        github_token=os.getenv("GITHUB_TOKEN", "").strip(),
        auto_import=args.auto_import,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
