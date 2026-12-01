#!/usr/bin/env python3
"""Generate the public discovery document, or check it in CI."""
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT = '''# Nabdh (نَبض)

> An Arabic technology news and open-source discovery publication with a Saudi opportunities directory. Public, read-only static files; no authentication or backend API is required.

## Sections
- / — Daily Edition and technology news
- /?section=projects — open-source projects
- /?section=library — curated project library
- /?section=ideas — project ideas
- /?section=religious — religious-use ideas requiring human review
- /opportunities/ — Saudi hackathons and programmes; ?view=calendar opens the calendar

## Public JSON
All paths are relative to the deployed site root. JSON is UTF-8 and can change between updates; clients should tolerate additional and missing fields.
- /data/feed.json: generatedAt, timezone, items[]. Items include id, kind, title, description, url, source, category, publishedAt and optional repository metrics.
- /data/opportunities.json: schemaVersion, generatedAt, timeZone, items[], sources, history. Items include id, titleAr, organizer, category, registrationDeadline, startDate, officialUrl, status and reviewedAt. Dates and statuses can be unknown; consult official sources.
- /data/library.json: version, compiledAt, entries[] with repository metadata and editorial context.
- /data/editorial-index.json: version and items keyed by feed ID; compact Arabic editorial summaries and study availability.
- /data/editorial.json: version and items keyed by feed ID; full editorial entries and project studies.
- /data/media.json: version and items keyed by feed ID; media metadata.
- /data/research.json: reviewed research and general source guidance.
- /data/status.json: source collection status and last successful update.
- /snapshot.json: content hashes for datasets and individual editorial detail shards.

## Updates and limitations
The publication workflow attempts news refresh every ten minutes and opportunity refresh every three hours; upstream availability, review, failures and deployment can delay updates. Check generatedAt and status.json rather than assuming freshness. Content and links come from public sources; verify deadlines, licensing and claims at their official sources. Personal saves and notes are local to the reader's browser and are not public datasets.
'''

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    args=parser.parse_args()
    path=ROOT/'site/llms.txt'
    if args.check:
        if not path.exists() or path.read_text(encoding='utf-8')!=TEXT:
            raise SystemExit('site/llms.txt is out of date; run scripts/build_llms.py')
    else:
        path.write_text(TEXT,encoding='utf-8')

if __name__=='__main__': main()
