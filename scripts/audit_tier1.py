#!/usr/bin/env python3
"""Offline structural audit. Live source evidence is a separate mandatory gate."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit
try:
    from . import editorial, update_feed
except ImportError:
    import editorial, update_feed

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"feed", "editorial", "editorial-index", "library", "opportunities", "research", "seen", "status"}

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
        return p.scheme == "https" and bool(p.hostname) and not p.username and not p.password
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

def audit(root=ROOT):
    data = root / "site/data"
    paths = sorted(data.rglob("*.json"))
    docs = {p.relative_to(data).as_posix(): strict_json(p) for p in paths}
    require(EXPECTED <= {p.stem for p in paths if p.parent == data}, "published dataset missing")
    require(all(isinstance(doc, (dict, list)) for doc in docs.values()), "invalid published JSON root")
    feed, ed, index, seen = (docs[x+".json"] for x in ("feed", "editorial", "editorial-index", "seen"))
    rows = feed["items"]
    require(isinstance(rows, list), "feed.items is not an array")
    for item in rows:
        require(isinstance(item, dict) and item.get("kind") in ("news", "project"), "invalid feed kind")
        require(url(item.get("url")), "invalid feed URL")
        for key in ("title", "description", "source", "category", "publishedAt"):
            require(isinstance(item.get(key), str), f"feed {item.get('id')}: invalid {key}")
        for key in ("image", "avatar", "hnUrl", "imageSource"):
            if item.get(key):
                require(url(item[key]), f"feed {item.get('id')}: invalid {key}")
        for image in item.get("gallery", []):
            require(url(image), f"feed {item.get('id')}: invalid gallery URL")
    unique([x["id"] for x in rows], "feed IDs")
    unique([update_feed.canonical(x["url"]) for x in rows], "feed URLs")
    editorial.validate(ed)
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
    research = docs["research.json"]
    for key in ("reviewed", "genericReligious", "genericSteps"):
        require(isinstance(research.get(key), dict), f"research.{key}: expected object")
    opp = docs["opportunities.json"]
    require(opp.get("schemaVersion") == 1 and opp.get("timeZone") == "Asia/Riyadh", "invalid opportunities envelope")
    require(isinstance(opp.get("items"), list) and isinstance(opp.get("sources"), list), "invalid opportunity arrays")
    unique([x["id"] for x in opp["items"]], "opportunity IDs")
    status = docs["status.json"]
    require(status.get("state") in ("ok", "partial", "empty", "error"), "invalid collector state")
    require(isinstance(status.get("sources"), list), "invalid collector sources")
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
    return {"datasets": list(docs), "parsed": len(docs), "feed": len(rows),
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
