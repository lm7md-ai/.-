"""Validate editorial submissions and publish Saudi opportunities from approved sources."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener
try:
    from . import public_http
    from .connectors import opportunities as connectors
except ImportError:
    import public_http
    from connectors import opportunities as connectors

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "editorial/opportunities"
CATALOG = ROOT / "editorial/opportunity-sources.json"
OUTPUT = ROOT / "site/data/opportunities.json"
RIYADH = dt.timezone(dt.timedelta(hours=3))
UTC = dt.timezone.utc
CATEGORIES = set("hackathon competition bootcamp ai cyber training accelerator incubator entrepreneurship innovation student grant conference workshop funding".split())
STATUSES = {"open", "closed", "postponed", "cancelled", "unknown"}
LISTS = "objectives eligibility targetAudience requirements benefits skills technicalFields".split()
OPTIONAL = "titleEn summaryAr city region attendanceMode imageUrl organizerLogo registrationUrl startDate endDate registrationStart registrationDeadline experienceLevel notes".split()
IDEA_FIELDS = set("name problem solution audience technologies architecture steps estimatedCost difficulty duration advantages risks successCriteria".split())
ANALYSIS_FIELDS = set("goals tracks skills technologies team preparation mvp pitch judging competitionTips ideas".split())
ID = re.compile(r"^[a-z0-9][a-z0-9-]{2,79}$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?(Z|[+-]\d{2}:\d{2})$")
EVENT_TYPES = {"Event", "BusinessEvent", "EducationEvent", "ExhibitionEvent", "Festival", "Hackathon", "ConferenceEvent"}


def https_url(value):
    if not isinstance(value, str) or not value or any(c.isspace() or ord(c)<32 for c in value):
        return False
    try:
        u = urlsplit(value)
        return u.scheme == "https" and "." in (u.hostname or "") and u.username is None and u.password is None and u.port in (None, 443)
    except ValueError:
        return False


def canonical(value):
    u = urlsplit(value)
    return urlunsplit(("https", (u.hostname or "").removeprefix("www."), u.path.rstrip("/") or "/", "", ""))


def date_value(value, end=False):
    if not isinstance(value, str):
        raise ValueError("expected an ISO date or date-time")
    if DATE.fullmatch(value):
        return dt.datetime.combine(dt.date.fromisoformat(value), dt.time.max if end else dt.time.min, RIYADH)
    if not TIMESTAMP.fullmatch(value):
        raise ValueError("date-time must include a UTC offset")
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def valid_text(value, limit=2500):
    return isinstance(value, str) and 0 < len(value.strip()) <= limit


def structured_text(value):
    return valid_text(value) or isinstance(value, list) and 0 < len(value) <= 20 and all(valid_text(x) for x in value)


def validate(record, hosts):
    if not isinstance(record,dict):
        raise ValueError("record must be an object")
    if not ID.fullmatch(str(record.get("id",""))):
        raise ValueError("invalid id")
    for key in ("titleAr","organizer"):
        if not valid_text(record.get(key),200):
            raise ValueError("invalid " + key)
    if record.get("category") not in CATEGORIES or record.get("status","unknown") not in STATUSES:
        raise ValueError("unknown category or editorial status")
    if not https_url(record.get("officialUrl")) or urlsplit(record["officialUrl"]).hostname not in hosts:
        raise ValueError("officialUrl must use a catalogued organizer host")
    for key in ("registrationUrl","imageUrl","organizerLogo"):
        if record.get(key) is not None and not https_url(record[key]):
            raise ValueError("invalid " + key)
    for key in ("reviewedAt","updatedAt"):
        value = record.get(key)
        if not TIMESTAMP.fullmatch(value or ""):
            raise ValueError("expected timestamp for " + key)
        date_value(value)
    if date_value(record["reviewedAt"]) > date_value(record["updatedAt"]):
        raise ValueError("reviewedAt cannot follow updatedAt")
    for start, end in (("startDate","endDate"),("registrationStart","registrationDeadline")):
        a,b = (date_value(record[k],k == end) if record.get(k) is not None else None for k in (start,end))
        if a and b and a>b:
            raise ValueError(start + " follows " + end)
    for key in set(OPTIONAL)-{"registrationUrl","imageUrl","organizerLogo","startDate","endDate","registrationStart","registrationDeadline"}:
        if record.get(key) is not None and not valid_text(record[key]):
            raise ValueError("invalid " + key)
    for key,values in (("attendanceMode", {"onsite","online","hybrid"}),("experienceLevel", {"beginner","intermediate","advanced","all"})):
        if record.get(key) is not None and record[key] not in values:
            raise ValueError("invalid " + key)
    for key in LISTS:
        value = record.get(key,[])
        if not isinstance(value,list) or len(value)>30 or not all(valid_text(x,500) for x in value):
            raise ValueError("invalid " + key)
    for key in ("cost","prizes"):
        if record.get(key) is not None:
            value = record[key]
            if not isinstance(value,dict) or value.get("amount") is not None and (type(value["amount"]) not in {int,float} or not 0 <= value["amount"] <= 1_000_000_000):
                raise ValueError("invalid " + key)
            if value.get("amount") is not None and not re.fullmatch(r"[A-Z]{3}",str(value.get("currency",""))):
                raise ValueError("currency required for " + key)
            if value.get("text") is not None and not valid_text(value["text"],400):
                raise ValueError("invalid amount description")
            if key=="cost" and value.get("type") not in {"free","paid","unknown"}:
                raise ValueError("invalid cost type")
    sources = record.get("sources")
    if not isinstance(sources,list) or not 1<=len(sources)<=12 or not all(isinstance(x,dict) and valid_text(x.get("title"),200) and https_url(x.get("url")) for x in sources):
        raise ValueError("expected at least one labeled HTTPS source")
    if not any(canonical(x["url"])==canonical(record["officialUrl"]) for x in sources):
        raise ValueError("sources must include officialUrl")
    for tool in record.get("tools",[]):
        if not isinstance(tool,dict) or not all(valid_text(tool.get(k),500) for k in ("title","kind","use")) or not (https_url(tool.get("url")) or valid_text(tool.get("repository"),150)):
            raise ValueError("invalid tool reference")
    if "featured" in record and type(record["featured"]) is not bool:
        raise ValueError("featured must be boolean")
    analysis = record.get("analysis")
    if analysis is not None:
        if record["category"]!="hackathon" or not isinstance(analysis,dict) or set(analysis)!=ANALYSIS_FIELDS:
            raise ValueError("invalid hackathon analysis sections")
        if not all(structured_text(analysis[k]) for k in ANALYSIS_FIELDS-{"ideas"}):
            raise ValueError("invalid hackathon analysis text")
        ideas = analysis["ideas"]
        if not isinstance(ideas,list) or len(ideas)>10 or not all(isinstance(x,dict) and set(x)==IDEA_FIELDS and all(structured_text(v) for v in x.values()) for x in ideas):
            raise ValueError("invalid project ideas")
    return record


def load_catalog():
    config=json.loads(CATALOG.read_text(encoding="utf8"))
    for item in config:
        if not item.get("hosts") or not https_url(item.get("url")) or urlsplit(item["url"]).hostname not in item["hosts"] or item["category"] not in CATEGORIES:
            raise ValueError("invalid organizer source configuration")
    return config


def load_submissions(hosts):
    records=[]
    revisions={}
    for path in sorted(INCOMING.glob("*.json")):
        try:
            batch=json.loads(path.read_text(encoding="utf8"))
            if batch.get("schemaVersion")!=1 or not isinstance(batch.get("records"),list) or not 1<=len(batch["records"])<=100:
                raise ValueError("expected schemaVersion 1 and 1–100 records")
            for record in batch["records"]:
                validate(record,hosts)
                if record.get("verification","editor-reviewed")!="editor-reviewed":
                    raise ValueError("editorial records must be editor-reviewed")
                key=(record["id"],date_value(record["updatedAt"]))
                if key in revisions and revisions[key]!=record:
                    raise ValueError("conflicting editorial revisions for " + record["id"])
                revisions[key]=record
                records.append(record)
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
    return records


class OrganizerRedirects(HTTPRedirectHandler):
    def __init__(self, hosts):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not https_url(newurl) or urlsplit(newurl).hostname not in self.hosts:
            raise HTTPError(req.full_url, code, "redirect outside organizer hosts", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, hosts):
    for attempt in range(2):
        try:
            response=public_http.fetch(url,hosts=hosts,limit=1500000,accept="text/html,application/json")
            if response.mime not in ("text/html","application/xhtml+xml","application/json"):
                raise ValueError("unexpected source MIME")
            return response.body.decode("utf8",errors="replace")
        except (URLError,TimeoutError) as exc:
            if attempt or isinstance(exc,HTTPError) and exc.code not in {500,502,503,504}:
                raise
            time.sleep(1)


class EventPage(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.data=[]
        self.links=[]
        self.current=None

    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=="script" and (attrs.get("type") or "").lower()=="application/ld+json":
            self.current=[]
        if tag=="a" and attrs.get("href"):
            self.links.append(attrs["href"])

    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)

    def handle_endtag(self, tag):
        if tag=="script" and self.current is not None:
            try:
                self.data.append(json.loads("".join(self.current)))
            except ValueError:
                pass
            self.current=None


def event_objects(value):
    if isinstance(value,list):
        for item in value:
            yield from event_objects(item)
    if isinstance(value,dict):
        kind=value.get("@type") or []
        kind=[kind] if isinstance(kind,str) else kind
        if isinstance(kind,list) and any(str(k).split("/")[-1] in EVENT_TYPES for k in kind):
            yield value
        for item in value.values():
            if isinstance(item,(dict,list)):
                yield from event_objects(item)


def text_only(value):
    parser=PlainText()
    parser.feed(str(value or ""))
    return " ".join(" ".join(parser.parts).split())[:1000]


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts=[]

    def handle_data(self, data):
        self.parts.append(data)


def event_record(event, url, config, stamp):
    name=text_only(event.get("name"))
    if not name or not event.get("startDate"):
        return None
    raw_url=event.get("url")
    official=urljoin(url,raw_url) if isinstance(raw_url,str) else url
    if not https_url(official) or urlsplit(official).hostname not in config["hosts"]:
        return None
    location=event.get("location")
    address=location.get("address") if isinstance(location,dict) else None
    address=address if isinstance(address,dict) else {}
    country=address.get("addressCountry")
    if isinstance(country,dict):
        country=country.get("name")
    if country and str(country).casefold() not in {"sa","sau","saudi arabia","kingdom of saudi arabia","السعودية","المملكة العربية السعودية"}:
        return None
    start=event["startDate"]
    try:
        event_day=date_value(start).astimezone(RIYADH).date().isoformat()
    except ValueError:
        return None
    image=event.get("image")
    if isinstance(image,list):
        image=next(iter(image),None)
    if isinstance(image,dict):
        image=image.get("url")
    if isinstance(image,str):
        image=urljoin(official,image)
    description=text_only(event.get("description"))
    previous_start=event.get("previousStartDate")
    if previous_start:
        try:
            event_day=date_value(previous_start).astimezone(RIYADH).date().isoformat()
        except ValueError:
            pass
    title_is_arabic=bool(re.search(r"[\u0600-\u06ff]",name))
    attendance={"OfflineEventAttendanceMode":"onsite","OnlineEventAttendanceMode":"online","MixedEventAttendanceMode":"hybrid"}
    event_status={"EventCancelled":"cancelled","EventPostponed":"postponed"}
    # Do not infer a registration deadline from ticket sales or an event start date.
    record={
        "id":"auto-"+hashlib.sha256(f"{canonical(official)}|{event_day}".encode()).hexdigest()[:22],
        "titleAr":name[:200] if title_is_arabic else f"فعالية تقنية · {name}"[:200],
        "titleEn":None if title_is_arabic else name[:200],
        "summaryAr":description if re.search(r"[\u0600-\u06ff]",description) else None,
        "organizer":config["organizer"],"category":config["category"],"officialUrl":official,
        "city":text_only(address.get("addressLocality")) or None,"region":text_only(address.get("addressRegion")) or None,
        "attendanceMode":attendance.get(str(event.get("eventAttendanceMode")).split("/")[-1]),
        "status":event_status.get(str(event.get("eventStatus")).split("/")[-1],"unknown"),
        "startDate":start,"endDate":event.get("endDate") or None,"imageUrl":image if https_url(image) else None,
        "sources":[{"title":"إعلان الجهة المنظّمة","url":official}],
        "reviewedAt":stamp,"updatedAt":stamp,"verification":"organizer-structured",
    }
    return validate(record,set(config["hosts"]))


def collect_source(config, stamp):
    root=config["url"]
    hosts=set(config["hosts"])
    pages=[root]
    visited=set()
    records=[]
    errors=0
    examined=0
    reasons=[]
    discovered_links=[]
    review_candidates=[]
    adapter=connectors.profile(config)
    pattern=re.compile(config["detailPath"]) if config.get("detailPath") else None
    while pages and len(visited)<5:
        url=pages.pop(0)
        if url in visited:
            continue
        visited.add(url)
        try:
            parser=EventPage()
            markup=fetch(url,hosts)
            parser.feed(markup)
            examined+=1
            review_candidates.extend(connectors.review_evidence(config,markup,url))
            structured=list(event_objects(parser.data))
            events=structured or connectors.extract(config,markup,url)
            for event in events:
                try:
                    item=event_record(event,url,config,stamp)
                    if item:
                        records.append(item)
                except (ValueError,TypeError,AttributeError):
                    errors+=1
            if url==root:
                discovered_links=connectors.links(config,markup,url)
                for target in discovered_links:
                    if target not in pages:pages.append(target)
            if pattern and url==root:
                for href in parser.links:
                    candidate=urljoin(root,href)
                    parsed=urlsplit(candidate)
                    if https_url(candidate) and parsed.hostname in hosts and pattern.fullmatch(parsed.path):
                        target=urlunsplit((parsed.scheme,parsed.netloc,parsed.path,"",""))
                        if target not in pages:
                            pages.append(target)
        except (URLError,TimeoutError,ValueError) as exc:
            print(f"{config['organizer']}: {type(exc).__name__}: {exc}",file=sys.stderr)
            reasons.append({"url":url,"type":type(exc).__name__,"message":str(exc)[:220]})
            errors+=1
    state = "partial" if errors and examined else "error" if errors else "ok" if records else "unstructured"
    return records,{"organizer":config["organizer"],"url":root,"state":state,"pages":examined,"items":len(records),"errors":errors,"checkedAt":stamp,"connector":adapter[0] if adapter else "json-ld","candidateLinks":discovered_links[:30],"reviewCandidates":review_candidates,"errorDetails":reasons}


def identity(record):
    date=record.get("edition") or record.get("startDate") or record.get("registrationDeadline") or ""
    return canonical(record["officialUrl"]),str(date)[:10]


def merge_records(old, discovered, editorial):
    """Prefer reviewed editions and preserve published identifiers and history."""
    by_id={x["id"]:x for x in old}
    aliases={alias:x["id"] for x in old for alias in x.get("aliases",[])}
    by_edition={identity(x):x["id"] for x in old}
    by_day={canonical(x["officialUrl"]):[] for x in old}
    for item in old:
        by_day[canonical(item["officialUrl"])].append(item["id"])
    for item in sorted(discovered+editorial,key=lambda x:(x.get("verification")!="organizer-structured",date_value(x["updatedAt"]),x["id"])):
        key=identity(item)
        canonical_url=canonical(item["officialUrl"])
        previous_id=item["id"] if item["id"] in by_id else aliases.get(item["id"]) or by_edition.get(key)
        if previous_id is None and item.get("verification")!="organizer-structured":
            same_page=[i for i in by_day.get(canonical_url,[]) if by_id[i].get("verification")=="organizer-structured"
                       and (not by_id[i].get("startDate") or not item.get("startDate") or by_id[i]["startDate"][:10]==item["startDate"][:10])]
            if len(same_page)==1:
                previous_id=same_page[0]
        if previous_id is None and item.get('verification')=='organizer-structured' and item.get('titleEn') and item.get('startDate'):
            # Same organizer, explicit identical name and Riyadh edition day only; never merge unrelated editions.
            matches=[x['id'] for x in by_id.values() if x.get('organizer')==item['organizer'] and x.get('titleEn','') and x['titleEn'].casefold()==item['titleEn'].casefold() and x.get('startDate') and date_value(x['startDate']).astimezone(RIYADH).date()==date_value(item['startDate']).astimezone(RIYADH).date()]
            if len(matches)==1: previous_id=matches[0]
        previous=by_id.get(previous_id)
        incoming=dict(item)
        if previous:
            tracked_aliases=set(previous.get("aliases",[])) | {previous_id,item["id"]}
            prefer_previous = (
                previous.get("verification")!="organizer-structured" and item.get("verification")=="organizer-structured"
                or previous.get("verification","editor-reviewed")==item.get("verification","editor-reviewed") and date_value(previous["updatedAt"])>date_value(item["updatedAt"])
            )
            if prefer_previous:
                incoming=dict(previous)
            else:
                incoming.update({**previous, **item, "id":previous_id})
                if item.get("verification")=="organizer-structured" and all(previous.get(k)==v for k,v in item.items() if k not in {"updatedAt","reviewedAt","id"}):
                    incoming=dict(previous)
            alias_names=tracked_aliases-{incoming["id"]}
            if alias_names:
                incoming["aliases"]=sorted(alias_names)
                aliases.update(dict.fromkeys(alias_names,incoming["id"]))
            if identity(previous)!=identity(incoming):
                by_edition.pop(identity(previous),None)
        incoming_id=incoming["id"]
        by_id[incoming_id]=incoming
        by_edition[identity(incoming)]=incoming_id
        if incoming_id not in by_day.setdefault(canonical_url,[]):
            by_day[canonical_url].append(incoming_id)
    return sorted(by_id.values(), key=lambda x:x["id"])


def complete(item):
    return {**dict.fromkeys(OPTIONAL),**{key:[] for key in LISTS},"cost":None,"prizes":None,"status":"unknown",
            "verification":"editor-reviewed","tools":[],"analysis":None,"featured":False,**item}


def capture_history(previous, records, stamp):
    now = date_value(stamp)
    current_day = now.astimezone(RIYADH).date().isoformat()
    active = sum(
        item.get("status") not in {"cancelled", "postponed"} and
        (not item.get("endDate") or date_value(item["endDate"], True) >= now)
        for item in records
    )
    by_day = {row["date"]: row for row in previous}
    by_day[current_day] = {"date":current_day, "active":active, "total":len(records)}
    return [by_day[day] for day in sorted(by_day)]


def write_data(path, data):
    content=json.dumps(data,ensure_ascii=False,indent=2)+"\n"
    if path.exists() and path.read_text(encoding="utf8")==content:
        return
    temp=path.with_name("."+path.name+".tmp")
    temp.write_text(content,encoding="utf8")
    os.replace(temp,path)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("command",choices=("validate","build","refresh"))
    args=parser.parse_args()
    config=load_catalog()
    hosts={host for entry in config for host in entry["hosts"]}
    edited=load_submissions(hosts)
    previous=json.loads(OUTPUT.read_text(encoding="utf8")) if OUTPUT.exists() else {}
    old=[validate(item,hosts) for item in previous.get("items",[])]
    if len({x["id"] for x in old})!=len(old) or len({identity(x) for x in old})!=len(old):
        raise ValueError("duplicate records in published snapshot")
    if args.command=="validate":
        print(f"{len(edited)} editorial records and {len(old)} published opportunities valid")
        return
    stamp=dt.datetime.now(UTC).isoformat(timespec="seconds")
    discovered=[]
    health=previous.get("sources",[])
    if args.command=="refresh":
        with ThreadPoolExecutor(max_workers=5) as executor:
            results=list(executor.map(lambda entry: collect_source(entry,stamp),config))
        discovered=[x for rows,_ in results for x in rows]
        health=[state for _,state in results]
    records=[complete(x) for x in merge_records(old,discovered,edited)]
    for x in records:
        validate(x,hosts)
    refreshed = stamp if args.command=="refresh" or records!=old or not previous.get("generatedAt") else previous["generatedAt"]
    history = previous.get("history", [])
    if refreshed != previous.get("generatedAt") or not history:
        history = capture_history(history, records, refreshed)
    write_data(OUTPUT,{"schemaVersion":1,"generatedAt":refreshed,"timeZone":"Asia/Riyadh","items":records,"sources":health,"history":history})
    print(f"{len(records)} published opportunities, {len(discovered)} extracted, {len(health)} sources checked")


if __name__=="__main__":
    main()
