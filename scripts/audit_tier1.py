#!/usr/bin/env python3
"""Offline structural audit. Live source evidence is a separate mandatory gate."""
import argparse
import hashlib
import datetime as dt
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
try:
    from . import editorial, update_feed, opportunities, news_inbox, schema_contract, media_pipeline
except ImportError:
    import editorial, update_feed, opportunities, news_inbox, schema_contract, media_pipeline

ROOT = Path(__file__).resolve().parents[1]
# shell.json is build-time input for scripts/build_shell.py (the shared header
# and footer), not a published client dataset, so it is validated separately.
EXPECTED = {"feed", "editorial", "editorial-index", "library", "opportunities", "research", "seen", "status", "media"}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def unique(values, label):
    seen = set()
    for value in values:
        require(isinstance(value, str) and bool(value.strip()), f"{label}: missing identity")
        require(value not in seen, f"{label}: duplicate {value}")
        seen.add(value)

def url(value):
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        return False
    try:
        p = urlsplit(value)
        port = p.port  # rejects malformed/out-of-range ports
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password
    except ValueError:
        return False

def image_source(value):
    return isinstance(value, str) and (value in ("", "صورة المصدر الأصلي") or news_inbox.https(value))

def timestamp(value):
    if not isinstance(value, str):
        return False
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).tzinfo is not None
    except ValueError:
        return False

def strict_json(path):
    def pairs(entries):
        out = {}
        for key, value in entries:
            require(key not in out, f"{path}: duplicate object key {key}")
            out[key] = value
        return out
    def invalid(value):
        raise ValueError(f"{path}: invalid JSON number {value}")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=invalid)

SHELL_KEYS = {"version", "note", "nav", "footer", "schedule"}


def validate_shell(shell):
    """The global header/footer contract: labels, hrefs and the schedule."""
    require(set(shell) <= SHELL_KEYS and shell.get("version") == 1, "shell.version: expected 1")
    nav = shell.get("nav")
    require(isinstance(nav, list) and 5 <= len(nav) <= 9, "shell.nav: expected 5-9 links")
    for entry in nav:
        require(isinstance(entry, dict), "shell.nav: entry must be an object")
        editorial.text(entry.get("label"), "shell.nav.label")
        href = entry.get("href")
        require(isinstance(href, str) and href and not href.startswith("http"), "shell.nav.href: expected a relative path")
        require(entry.get("nav") is None or isinstance(entry.get("nav"), str), "shell.nav.nav: expected a string")
    footer = shell.get("footer")
    require(isinstance(footer, dict), "shell.footer: expected an object")
    for key in ("copyright", "timezone", "review"):
        editorial.text(footer.get(key), f"shell.footer.{key}")
    schedule = shell.get("schedule")
    require(isinstance(schedule, dict), "shell.schedule: expected an object")
    for key, low, high in (("newsMinutes", 1, 120), ("opportunitiesHours", 1, 48)):
        value = schedule.get(key)
        require(type(value) is int and low <= value <= high, f"shell.schedule.{key}: out of range")


def normalize_words(text):
    """Lowercase, strip punctuation, split into words for similarity comparison."""
    value = re.sub(r"[^\w\u0600-\u06ff\s]", " ", str(text or "").casefold())
    return set(w for w in value.split() if len(w) >= 2)


def jaccard_similarity(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def check_idea_similarity(entry, ident):
    """Flag near-duplicate ideas within the same item across all idea categories.

    Only applies to entries with an explicit kind (news/project). Historical
    entries (kind None) are preserved as-is and not subject to this check.
    """
    if entry.get("kind") not in ("news", "project"):
        return
    for field in ("improvements", "spinoffs", "religious"):
        proposals = entry.get(field)
        if not isinstance(proposals, list):
            continue
        seen_sets = []
        for proposal in proposals:
            title_words = normalize_words(proposal.get("title", ""))
            desc_words = normalize_words(proposal.get("problem", "") + " " + proposal.get("approach", ""))
            combined = title_words | desc_words
            for prior in seen_sets:
                sim = jaccard_similarity(combined, prior)
                if sim >= 0.80:
                    raise ValueError(
                        f"{ident}/{field}: near-duplicate idea (similarity {sim:.2f}) between "
                        f"'{proposal.get('title','')[:50]}' and a previous idea"
                    )
            seen_sets.append(combined)


def audit(root=ROOT):
    data = root / "site/data"
    paths = sorted(data.rglob("*.json"))
    docs = {p.relative_to(data).as_posix(): strict_json(p) for p in paths}
    require(set(docs) - {"shell.json"} == {name + ".json" for name in EXPECTED}, "published dataset inventory changed; add explicit validator before merging")
    shell = docs.get("shell.json")
    require(isinstance(shell, dict), "shell.json is missing")
    validate_shell(shell)
    require(all(isinstance(doc, (dict, list)) for doc in docs.values()), "invalid published JSON root")
    for name, doc in docs.items(): schema_contract.contract(Path(name).stem,doc,root)
    feed, ed, index, seen = (docs[x+".json"] for x in ("feed", "editorial", "editorial-index", "seen"))
    rows = feed["items"]
    require(isinstance(rows, list), "feed.items is not an array")
    for item in rows:
        require(isinstance(item, dict) and item.get("kind") in ("news", "project"), "invalid feed kind")
        require(url(item.get("url")), "invalid feed URL")
        for key in ("title", "description", "impact", "source", "category", "region", "metric", "ideaDomain"):
            require(isinstance(item.get(key), str), f"feed {item.get('id')}: invalid {key}")
        legacy = (item["id"], item["kind"], item["url"]) == ("b37a6534812561ec2b", "project", "https://github.com/Comfy-Org/ComfyUI")
        require(timestamp(item.get("publishedAt")) or (legacy and item.get("publishedAt") is None), f"feed {item['id']}: invalid publishedAt")
        require(timestamp(item.get("firstSeenAt")) or (legacy and "firstSeenAt" not in item), f"feed {item['id']}: invalid firstSeenAt")
        require(isinstance(item.get("image"), str), "feed image must be a string")
        require(type(item.get("score")) in (int, float), "invalid feed score")
        if "imageSource" in item:
            require(image_source(item["imageSource"]), f"feed {item['id']}: invalid imageSource")
        for key in ("image", "avatar", "hnUrl"):
            if item.get(key):
                require(url(item[key]), f"feed {item.get('id')}: invalid {key}")
        for image in item.get("gallery", []):
            require(url(image), f"feed {item.get('id')}: invalid gallery URL")
    unique([x["id"] for x in rows], "feed IDs")
    unique([update_feed.canonical(x["url"]) for x in rows], "feed URLs")
    editorial.validate(ed)
    # Similarity check: prevent near-duplicate ideas within the same item (news or project).
    for ident, entry in ed["items"].items():
        check_idea_similarity(entry, ident)
    # Historical IDs and URL aliases are preserved; only exact active matches render.
    expected = editorial.reading_index(feed, ed)
    require(index == expected, "editorial index differs from exact active matches")
    unique([x["url"] for x in index["items"].values()], "active editorial URLs")
    for key in ("ids", "titles"):
        require(isinstance(seen.get(key), list), f"seen.{key}: expected array")
        unique(seen[key], f"seen.{key}")
    library = docs["library.json"]
    require(library.get("version") == 1 and isinstance(library.get("entries"), list), "invalid library")
    unique([x["repository"] for x in library["entries"]], "library repositories")
    for entry in library["entries"]:
        require(url(entry.get("url")), "invalid library URL")
        for key in ("repository", "overviewShort", "classification", "licenseSummary", "reviewBasis"):
            editorial.text(entry.get(key), f"library.{key}")
        editorial.sources(entry.get("sources"))
        require(type(entry.get("archived")) is bool, "invalid library archive flag")
    research = docs["research.json"]
    for key in ("reviewed", "genericReligious", "genericSteps"):
        require(isinstance(research.get(key), dict), f"research.{key}: expected object")
    for key, entry in research["reviewed"].items():
        require(isinstance(entry, dict) and isinstance(entry.get("audited"), bool), f"research {key}: invalid record")
        editorial.text(entry.get("summary"), "research.summary")
        editorial.text(entry.get("verified"), "research.verified")
        editorial.sources(entry.get("sources"))
        for field in ("improvements", "spinoffs", "religious"):
            proposals = entry[field]
            require(isinstance(proposals, list) and len(proposals) <= 10, "invalid research ideas")
            unique([x["title"] for x in proposals], f"research {key}/{field}")
            for proposal in proposals:
                for prop in editorial.PROPOSAL_FIELDS:
                    editorial.text(proposal.get(prop), prop)
                steps = proposal.get("steps")
                require(isinstance(steps, list) and 3 <= len(steps) <= 12, "invalid research steps")
                for step in steps:
                    editorial.text(step, "research step")
                editorial.sources(proposal.get("sources"))
    opp = docs["opportunities.json"]
    require(opp.get("schemaVersion") == 1 and opp.get("timeZone") == "Asia/Riyadh", "invalid opportunities envelope")
    require(isinstance(opp.get("items"), list) and isinstance(opp.get("sources"), list), "invalid opportunity arrays")
    unique([x["id"] for x in opp["items"]], "opportunity IDs")
    catalog = strict_json(root / "editorial/opportunity-sources.json")
    hosts = {host for entry in catalog for host in entry["hosts"]}
    require(len(catalog) >= 20, "registered Saudi opportunity sources missing")
    for record in opp["items"]:
        opportunities.validate(record, hosts)
    unique([json.dumps(opportunities.identity(x), ensure_ascii=False) for x in opp["items"]], "opportunity identities")
    status = docs["status.json"]
    require(status.get("state") in ("ok", "partial", "empty", "error"), "invalid collector state")
    require(isinstance(status.get("sources"), list), "invalid collector sources")
    for row in status["sources"]:
        require(isinstance(row.get("name"), str) and row.get("state") in ("ok", "empty", "error") and type(row.get("items")) is int, "invalid collector source state")
    for ident, record in docs["media.json"]["items"].items():
        for image in record["images"]:
            media_pipeline.validate_approval(image)
            require(image["id"]==ident and image["itemUrl"]==record["itemUrl"],"media identity mismatch")
            asset=root/"site"/image["assetPath"]
            require(asset.is_file() and asset.stat().st_size==image["bytes"] and hashlib.sha256(asset.read_bytes()).hexdigest()==image["sha256"],"missing or altered approved media asset")
            require(media_pipeline.image_signature(image["mime"],asset.read_bytes()),"invalid approved image signature")
    # Recursively verify syntactic URLs in named link fields; repeated references are allowed.
    def scan(value, path):
        if isinstance(value, list):
            for i, child in enumerate(value):
                scan(child, f"{path}/{i}")
        elif isinstance(value, dict):
            for k, child in value.items():
                if k in ("url", "officialUrl", "registrationUrl", "imageUrl", "organizerLogo") and child not in ("", None):
                    require(url(child), f"{path}/{k}: invalid HTTPS URL")
                scan(child, f"{path}/{k}")
    for name, doc in docs.items():
        scan(doc, name)
    # "parsed" counts the nine *published* client datasets. shell.json is a
    # build-time input with its own schema and validator above, so it is listed
    # in "datasets" (what the audit actually read) but not counted as published.
    return {"datasets": list(docs), "parsed": len(set(docs) - {"shell.json"}), "feed": len(rows),
            "editorial": len(ed["items"]), "exact_active": len(index["items"]),
            "unenriched": len(rows)-len(index["items"]),
            "images": sum(bool(x.get("image")) for x in rows), "tier2": "REQUIRED_SEPARATELY"}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    args = p.parse_args()
    try:
        print(json.dumps(audit(args.root), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        raise SystemExit(f"FAILED_VALIDATION: {exc}")
