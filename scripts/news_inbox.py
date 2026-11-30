#!/usr/bin/env python3
"""Validate and import paired, independently researched news batches.

Use the collector's URL identity and title fingerprint rules. Only the publisher
writes feed/seen; routine editorial agents submit immutable inbox batches.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from urllib.parse import urlparse

if __package__:
    from . import editorial, update_feed as collector, schema_contract
else:
    import editorial
    import schema_contract
    import update_feed as collector

ROOT = collector.ROOT
INBOX = ROOT / "editorial/news-inbox"
ARCHIVE = ROOT / "editorial/news-archive"
NAME = re.compile(r"\d{4}-\d{2}-\d{2}-\d{4}Z-[A-Za-z0-9_-]+\.json")
REQUIRED = {"id", "kind", "title", "description", "impact", "url", "source",
            "category", "region", "publishedAt", "image", "points", "comments",
            "metric", "ideaDomain"}
OPTIONAL = {"hnUrl", "imageSource", "backfill", "historical"}


def load(path):
    # Reject duplicate object keys rather than silently losing an entry.
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"{path}: duplicate JSON key {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def https(value):
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        return False
    try:
        p = urlparse(value)
        return bool(collector.valid_url(value) and p.hostname and p.port in (None, 443))
    except (ValueError, TypeError):
        return False


def utc_stamp(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|\+00:00)", value):
        raise ValueError("publishedAt must be an explicit UTC ISO-8601 timestamp")
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_item(item, now, *, allow_stale=False):
    if not isinstance(item, dict) or not REQUIRED <= item.keys() or item.keys() - REQUIRED - OPTIONAL:
        raise ValueError("news row does not match the collector input schema")
    if item["kind"] != "news":
        raise ValueError("news inbox accepts news only")
    if not https(item["url"]) or item["id"] != collector.stable_id(item["url"]):
        raise ValueError("source URL must be HTTPS and ID must be collector.stable_id(url)")
    for key in ("backfill", "historical"):
        if key in item and type(item[key]) is not bool:
            raise ValueError(f"{key} must be a boolean")
    for key, limit in (("title", 180), ("description", 800), ("impact", 6000),
                       ("source", 180), ("category", 80), ("region", 80),
                       ("metric", 180), ("ideaDomain", 80)):
        value = item[key]
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f"invalid {key}")
    if item["category"] not in {*collector.KEYWORDS, "السعودية"} or item["region"] not in ("عالمي", "السعودية"):
        raise ValueError("unknown category or region")
    if item["ideaDomain"] != "general":
        raise ValueError("news ideaDomain must be general")
    for key in ("points", "comments"):
        if type(item[key]) is not int or item[key] < 0:
            raise ValueError(f"invalid {key}")
    if item["image"] != "" and not https(item["image"]):
        raise ValueError("image must be an HTTPS URL or empty string")
    for key in ("hnUrl", "imageSource"):
        if key in item and item[key] != "" and not https(item[key]):
            raise ValueError(f"invalid {key}")
    published = utc_stamp(item["publishedAt"])
    backfill = item.get("backfill") is True or item.get("historical") is True
    if published > now + dt.timedelta(minutes=10) or (
            not allow_stale and not backfill and published < now - dt.timedelta(days=21)):
        raise ValueError("news publication time is outside the 21-day freshness window")
    return item


def plan(feed, seen, batches, pairs, now, *, strict=True):
    """Validate all batches before writing. Runtime races skip duplicates, never overwrite."""
    if not isinstance(feed.get("items"), list) or not isinstance(seen.get("ids"), list) or not isinstance(seen.get("titles"), list):
        raise ValueError("invalid existing feed/seen snapshot")
    rows = feed["items"]
    ids = {x["id"] for x in rows}
    urls = {collector.canonical(x["url"]) for x in rows}
    known_ids = ids | set(seen["ids"]) | {collector.stable_id(x["url"]) for x in rows}
    known_titles = set(seen["titles"]) | {collector.title_fingerprint(x["title"]) for x in rows if x["kind"] == "news"}
    batch_ids, batch_urls, batch_titles = set(), set(), set()
    additions, skipped = [], []
    for name, doc in batches:
        schema_contract.contract('news-inbox',doc)
        if not NAME.fullmatch(name):
            raise ValueError(f"invalid news batch filename: {name}")
        if not isinstance(doc, dict) or set(doc) != {"version", "items"} or type(doc["version"]) is not int or doc["version"] != 1:
            raise ValueError(f"{name}: expected version:1 and items array")
        if not isinstance(doc["items"], list) or not 1 <= len(doc["items"]) <= 5:
            raise ValueError(f"{name}: expected 1–5 news records")
        for item in doc["items"]:
            # A delayed publisher may receive a previously CI-validated stale item.
            # Keep its archive, but do not publish or invent a fresh date. Explicit
            # backfills may be older, but still pass the same URL/date/editorial checks.
            backfill = item.get("backfill") is True or item.get("historical") is True
            validate_item(item, now, allow_stale=not strict or backfill)
            ident, url = item["id"], collector.canonical(item["url"])
            finger = collector.title_fingerprint(item["title"])
            if ident in batch_ids or url in batch_urls or (finger and finger in batch_titles):
                raise ValueError(f"{name}: duplicate ID, URL or title in submitted batches: {ident}")
            batch_ids.add(ident); batch_urls.add(url)
            if finger:
                batch_titles.add(finger)
            pair = pairs.get(ident)
            if not pair or pair["url"] != item["url"]:
                raise ValueError(f"{name}: missing exact Arabic editorial pair for {ident}")
            editorial.validate({"version": 1, "items": {ident: pair}})
            if not all(re.search(r"[\u0600-\u06ff]", pair[k]) for k in ("titleAr", "summaryAr", "whyItMatters")):
                raise ValueError(f"{name}: Arabic title, summary and explanation required")
            if not all(pair.get(k) for k in ("audience", "nextSteps", "limitations")):
                raise ValueError(f"{name}: incomplete editorial pair")
            if pair.get("basis") != "article" or not any(s["url"] == item["url"] for s in pair["sources"]):
                raise ValueError(f"{name}: original article review and exact source required")
            duplicate = ident in known_ids or url in urls or (finger and finger in known_titles)
            stale = not backfill and utc_stamp(item["publishedAt"]) < now - dt.timedelta(days=21)
            if duplicate or stale:
                reason = "already known ID/URL/title" if duplicate else "expired during publication queue"
                if strict:
                    raise ValueError(f"{name}: {reason}: {ident}")
                skipped.append((ident, reason))
                continue
            entry = dict(item)
            # These flags govern inbox validation only; the published feed schema
            # intentionally has no backfill-specific fields.
            entry.pop("backfill", None)
            entry.pop("historical", None)
            entry["publishedAt"] = utc_stamp(item["publishedAt"]).isoformat(timespec="seconds")
            entry["firstSeenAt"] = now.isoformat(timespec="seconds")
            entry["score"] = collector.score_item(entry)
            additions.append(entry)
    return additions, skipped


def queued_pairs(inbox, wanted):
    pairs = {}
    for path in editorial.iter_inbox_files(inbox):
        doc = editorial.validate(load(path))
        for ident, entry in doc["items"].items():
            if ident not in wanted:
                continue
            if ident in pairs and pairs[ident] != entry:
                raise ValueError(f"conflicting pending editorial records for {ident}")
            pairs[ident] = entry
    return pairs


def run(command, *, feed_path=None, seen_path=None, inbox=None, archive=None,
        editorial_inbox=None, now=None):
    feed_path = feed_path or collector.OUTPUT
    seen_path = seen_path or collector.SEEN
    inbox, archive = inbox or INBOX, archive or ARCHIVE
    editorial_inbox = editorial_inbox or editorial.INBOX
    now = now or dt.datetime.now(dt.timezone.utc)
    files = sorted(inbox.glob("*.json"))
    if not files:
        print("News inbox: no pending batches")
        return 0, 0
    feed, seen = load(feed_path), load(seen_path)
    batches = [(p.name, load(p)) for p in files]
    wanted = {x.get("id") for _, doc in batches if isinstance(doc, dict)
              for x in doc.get("items", []) if isinstance(x, dict)}
    additions, skipped = plan(feed, seen, batches, queued_pairs(editorial_inbox, wanted),
                              now, strict=command == "validate")
    if command == "validate":
        print(f"Validated {len(additions)} new news records and Arabic pairs")
        return len(additions), 0
    for path in files:
        dest = archive / path.name
        if dest.exists() and dest.read_bytes() != path.read_bytes():
            raise ValueError(f"archive name collision: {path.name}")
    if additions:
        # Do not apply the RSS quota here: immediate publication must preserve
        # all existing active records and add these new ones.
        feed["items"] = sorted(feed["items"] + additions,
                               key=lambda x: (x.get("score", 0), x.get("publishedAt", "")), reverse=True)
        feed["generatedAt"] = now.isoformat(timespec="seconds")
        feed["newItems"] = len(additions)
        known = set(seen["ids"])
        known.update(x["id"] for x in additions)
        known.update(collector.stable_id(x["url"]) for x in feed["items"] if x["kind"] == "news")
        seen["ids"] = sorted(known)
        seen["titles"] = sorted((set(seen["titles"]) | {collector.title_fingerprint(x["title"]) for x in additions}) - {""})
        collector.write_json(feed_path, feed)
        collector.write_json(seen_path, seen)
    archive.mkdir(parents=True, exist_ok=True)
    for path in files:
        dest = archive / path.name
        if dest.exists():
            if dest.read_bytes() != path.read_bytes():
                raise ValueError(f"archive name collision: {path.name}")
            path.unlink()
        else:
            path.replace(dest)
    for ident, reason in skipped:
        print(f"Skipped {ident}: {reason}")
    print(f"News inbox: imported {len(additions)}, skipped {len(skipped)}, archived {len(files)} batches")
    return len(additions), len(skipped)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["validate", "import"])
    args = parser.parse_args()
    try:
        run(args.command)
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SystemExit(f"News inbox validation failed: {error}")
