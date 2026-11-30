#!/usr/bin/env python3
"""Export an enrichment queue; validate and merge model-produced editorial JSON."""
from __future__ import annotations
import argparse
import datetime as dt
import json
from copy import deepcopy
try:
    from scripts import editorial_preservation as preservation, schema_contract
except ImportError:
    import editorial_preservation as preservation
    import schema_contract
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
FEED = ROOT / 'site/data/feed.json'
EDITORIAL = ROOT / 'site/data/editorial.json'
READING_INDEX = ROOT / 'site/data/editorial-index.json'
INBOX = ROOT / 'editorial/inbox'
INBOX_ARCHIVE = ROOT / 'editorial/incoming/imported'
TEXT_FIELDS = ('titleAr', 'summaryAr', 'whyItMatters', 'audience', 'overview', 'requirements', 'quickStart', 'limitations')
PROPOSAL_FIELDS = ('title', 'problem', 'approach', 'stack', 'metric', 'difficulty', 'risks')


def secure_url(value):
    try:
        url = urlparse(value)
        return url.scheme == 'https' and bool(url.hostname) and not url.username and not url.password
    except (ValueError, TypeError):
        return False


def text(value, name, maximum=6000):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f'{name}: expected nonempty text, at most {maximum} characters')


def sources(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 20:
        raise ValueError('sources: expected 1–20 references')
    for entry in value:
        if not isinstance(entry, dict) or not secure_url(entry.get('url')):
            raise ValueError('sources: each reference requires an HTTPS URL')
        text(entry.get('title'), 'source.title', 300)


def validate(document):
    schema_contract.contract('editorial',document)
    if not isinstance(document, dict) or document.get('version') != 1 or not isinstance(document.get('items'), dict):
        raise ValueError('expected {"version":1,"items":{id:entry}}')
    if len(document['items']) > 5000:
        raise ValueError('too many entries')
    for item_id, entry in document['items'].items():
        text(item_id, 'id', 100)
        if not isinstance(entry, dict) or not secure_url(entry.get('url')):
            raise ValueError(f'{item_id}: missing HTTPS original url')
        text(entry.get('titleAr'), 'titleAr', 300)
        text(entry.get('summaryAr'), 'summaryAr')
        text(entry.get('whyItMatters'), 'whyItMatters')
        sources(entry.get('sources'))
        reviewed = dt.datetime.fromisoformat(str(entry.get('reviewedAt', '')).replace('Z', '+00:00'))
        if reviewed.tzinfo is None or reviewed > dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10):
            raise ValueError('reviewedAt must include a timezone and cannot be in the future')
        if entry.get('basis') not in ('metadata', 'article', 'readme', 'code', 'tested'):
            raise ValueError('basis must describe what was actually inspected')
        if entry['basis'] == 'tested':
            evidence = entry.get('testEvidence')
            if isinstance(evidence, str): text(evidence, 'testEvidence')
            elif isinstance(evidence, list) and evidence:
                for item in evidence: text(item, 'testEvidence')
            else: raise ValueError('tested requires nonempty testEvidence')
        # Validate known historical representations without silently discarding fields.
        preservation.normalize_entry(item_id, entry)
        for key in TEXT_FIELDS:
            if key in entry: text(entry[key], key, 300 if key == 'titleAr' else 6000)
        for field in ('nextSteps',):
            if field in entry:
                if not isinstance(entry[field], list) or not 1 <= len(entry[field]) <= 10:
                    raise ValueError(f'{field}: expected 1–10 steps')
                for step in entry[field]: text(step, field, 1200)
        for field in ('improvements', 'spinoffs', 'religious'):
            if field not in entry: continue
            proposals = entry[field]
            if not isinstance(proposals, list) or len(proposals) > 10:
                raise ValueError(f'{field}: expected up to 10 proposals')
            titles = set()
            for proposal in proposals:
                if not isinstance(proposal, dict): raise ValueError('proposal must be an object')
                for key in PROPOSAL_FIELDS: text(proposal.get(key), key)
                if proposal['title'] in titles: raise ValueError('duplicate proposal title')
                titles.add(proposal['title'])
                steps = proposal.get('steps')
                if not isinstance(steps, list) or not 3 <= len(steps) <= 12:
                    raise ValueError('proposal.steps: expected 3–12 steps')
                for step in steps: text(step, 'step', 1200)
                sources(proposal.get('sources'))
    return document


def merge_documents(existing, incoming, feed):
    validate(existing)
    validate(incoming)
    active = {x['id']: x for x in feed['items']}
    merged = deepcopy(existing)
    for item_id, entry in incoming['items'].items():
        if item_id not in active or active[item_id]['url'] != entry['url']:
            raise ValueError(f'{item_id}: unknown item or original URL mismatch; export a fresh queue')
        previous = merged['items'].get(item_id)
        merged['items'][item_id] = preservation.merge_entry(item_id, previous, entry) if previous else preservation.normalize_entry(item_id, entry)
    return validate(merged)


def reading_index(feed, editorial):
    active = {item['id']: item.get('url') for item in feed['items']}
    entries = {}
    for item_id, item in editorial['items'].items():
        if active.get(item_id) != item['url']:
            continue
        entries[item_id] = {
            'url': item['url'], 'titleAr': item['titleAr'], 'summaryAr': item['summaryAr'],
            'hasStudy': any(isinstance(item.get(k), list) for k in ('improvements', 'spinoffs', 'religious')),
        }
    return {'version': 1, 'items': entries}


def iter_inbox_files(inbox_dir=INBOX):
    """Return sorted JSON batch files queued in the editorial inbox."""
    if not inbox_dir.exists():
        return []
    return sorted(p for p in inbox_dir.iterdir() if p.is_file() and p.suffix == '.json' and not p.name.startswith('.'))


def _archive_path(archive_dir, filename):
    candidate = archive_dir / filename
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    counter = 1
    while (archive_dir / f'{stem}-{counter}{suffix}').exists():
        counter += 1
    return archive_dir / f'{stem}-{counter}{suffix}'


def validate_inbox(inbox_dir=INBOX):
    """Validate every queued JSON batch inside editorial/inbox."""
    files = iter_inbox_files(inbox_dir)
    total_entries = 0
    for path in files:
        doc = validate(json.loads(path.read_text(encoding='utf-8')))
        total_entries += len(doc['items'])
    return len(files), total_entries


def import_inbox(editorial_path=EDITORIAL, feed_path=FEED, inbox_dir=INBOX, archive_dir=INBOX_ARCHIVE):
    """Validate and merge queued inbox batches into editorial.json, then archive processed files."""
    files = iter_inbox_files(inbox_dir)
    if not files:
        return 0, 0, 0
    feed = json.loads(feed_path.read_text(encoding='utf-8'))
    active = {x['id']: x for x in feed['items']}
    current = validate(json.loads(editorial_path.read_text(encoding='utf-8')))
    imported_count = 0
    skipped_count = 0
    for path in files:
        batch = validate(json.loads(path.read_text(encoding='utf-8')))
        matching = {}
        for item_id, entry in batch['items'].items():
            if item_id in active and active[item_id]['url'] == entry['url']:
                matching[item_id] = entry
            else:
                skipped_count += 1
        if matching:
            current = merge_documents(current, {'version': 1, 'items': matching}, feed)
            imported_count += len(matching)
    if imported_count:
        temp = editorial_path.with_suffix('.tmp')
        temp.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
        temp.replace(editorial_path)
    # Archive only after every candidate validated and the resulting snapshot was saved.
    for path in files:
        archive_dir.mkdir(parents=True, exist_ok=True)
        destination = archive_dir / path.name
        if destination.exists() and destination.read_bytes() == path.read_bytes():
            path.unlink()
        else:
            path.replace(_archive_path(archive_dir, path.name))
    return len(files), imported_count, skipped_count


def coverage_queue(feed, editorial, kind="all"):
    entries=editorial["items"]
    rows=[]
    for item in feed["items"]:
        if kind!="all" and item["kind"]!=kind: continue
        existing=entries.get(item["id"])
        if existing and existing["url"]==item["url"]: continue
        rows.append({**item,"enrichmentState":"URL_MISMATCH" if existing else "MISSING"})
    # News first, newest first, stable ID tie-break; no score-based suppression.
    rows.sort(key=lambda x: (x["kind"]=="news", x.get("publishedAt") or "", x["id"]),reverse=True)
    return rows

def write_document(path, doc):
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix(".tmp")
    temporary.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temporary.replace(path)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['queue', 'validate', 'import', 'index', 'validate-inbox', 'import-inbox', 'migrate', 'coverage-queue'])
    parser.add_argument('file', nargs='?', type=Path)
    parser.add_argument('--limit', type=int, default=20)
    parser.add_argument('--kind', choices=['all','news','project'], default='all')
    args = parser.parse_args()
    if args.command == 'migrate':
        path=args.file or EDITORIAL
        original=validate(json.loads(path.read_text(encoding='utf-8')))
        migrated=validate(preservation.normalize_document(original))
        schema_contract.contract('editorial-normalized',migrated)
        if migrated!=original: write_document(path,migrated)
        print(f'Normalized {len(migrated["items"])} editorial records; preserved all identities')
    elif args.command == 'coverage-queue':
        feed=json.loads(FEED.read_text(encoding='utf-8'))
        editorial=validate(json.loads(EDITORIAL.read_text(encoding='utf-8')))
        rows=coverage_queue(feed,editorial,args.kind)
        result={'version':1,'feedGeneratedAt':feed.get('generatedAt'),'items':[{k:x[k] for k in ('id','url','kind','title','publishedAt','enrichmentState')} for x in rows]}
        schema_contract.contract('coverage-queue',result)
        if args.file:
            write_document(args.file,result)
            print(f'Coverage queue: {len(rows)} exact-unmatched records written to {args.file}')
        else: print(json.dumps(result,ensure_ascii=False,indent=2))
    elif args.command == 'index':
        data = reading_index(json.loads(FEED.read_text(encoding='utf-8')), validate(json.loads(EDITORIAL.read_text(encoding='utf-8'))))
        path = args.file or READING_INDEX
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'))+'\n', encoding='utf-8')
        temporary.replace(path)
    elif args.command == 'queue':
        feed = json.loads(FEED.read_text(encoding='utf-8'))
        editorial = validate(json.loads(EDITORIAL.read_text(encoding='utf-8')))
        # Unenriched items first; a bounded queue keeps scheduled work manageable.
        items = coverage_queue(feed,editorial,args.kind)
        matched = [x for x in feed['items'] if (args.kind=='all' or x['kind']==args.kind) and editorial['items'].get(x['id'],{}).get('url')==x['url']]
        items += sorted(matched,key=lambda x: -(x.get('score') or 0))
        result = {'generatedAt': feed.get('generatedAt'), 'items': items[:max(1, min(100, args.limit))]}
        output = json.dumps(result, ensure_ascii=False, indent=2) + '\n'
        if args.file: args.file.write_text(output, encoding='utf-8')
        else: print(output, end='')
    elif args.command == 'validate-inbox':
        file_count, entry_count = validate_inbox()
        print(f'Validated {entry_count} inbox entries across {file_count} file(s)')
    elif args.command == 'import-inbox':
        file_count, imported_count, skipped_count = import_inbox()
        print(f'Processed {file_count} inbox file(s): imported {imported_count}, skipped {skipped_count} out-of-feed')
    else:
        path = args.file or EDITORIAL
        incoming = validate(json.loads(path.read_text(encoding='utf-8')))
        if args.command == 'import':
            if not args.file: parser.error('import requires an input file')
            current = json.loads(EDITORIAL.read_text(encoding='utf-8'))
            merged = merge_documents(current, incoming, json.loads(FEED.read_text(encoding='utf-8')))
            temp = EDITORIAL.with_suffix('.tmp')
            temp.write_text(json.dumps(merged, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            temp.replace(EDITORIAL)
        print(f"Validated {len(incoming['items'])} editorial entries")


if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError, OSError, TypeError) as error:
        raise SystemExit(f'Editorial validation failed: {error}')
