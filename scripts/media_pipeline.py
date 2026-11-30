"""Persistent discovery/review queue and verified editorial media snapshot.

Discovery is not approval. New media requires exact item identity, source-page
provenance, visual review, explicit reuse evidence and matching verified bytes.
Legacy feed media are not deleted or promoted to verified screenshots.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
import struct
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlsplit
from urllib.error import URLError
try:
    from . import public_http, schema_contract
except ImportError:
    import public_http, schema_contract

ROOT=Path(__file__).resolve().parents[1]
OUTPUT=ROOT/"site/data/media.json"
QUEUE=ROOT/"editorial/queues/media-repair-v1.json"
APPROVALS=ROOT/"editorial/media"
ASSETS=ROOT/"site/assets/editorial-media"
KINDS={"project-screenshot","official-news-image"}
MIME={"image/png","image/jpeg","image/gif","image/webp"}
BLOCKED=re.compile(r"(?:avatar|gravatar|badge|shield|logo|favicon|pixel|tracking|beacon|icon)(?:[./_-]|$)",re.I)
def stamp(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
def load(path,default):
    return json.loads(path.read_text(encoding="utf8")) if path.exists() else default
def save(path,doc):
    path.parent.mkdir(parents=True,exist_ok=True)
    s=json.dumps(doc,ensure_ascii=False,indent=2)+"\n"
    if path.exists() and path.read_text(encoding="utf8")==s:return
    tmp=path.with_suffix(".tmp");tmp.write_text(s,encoding="utf8");tmp.replace(path)
def candidate_url(url):
    try:
        p=public_http.target(url)
        return not BLOCKED.search(p.hostname+p.path) and p.hostname!="avatars.githubusercontent.com" and not p.path.lower().endswith(".svg")
    except (ValueError,TypeError): return False

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.images=[];self.in_head=True
    def handle_endtag(self,tag):
        if tag=="head":self.in_head=False
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if self.in_head and tag=="meta" and (a.get("property") or a.get("name") or "").lower() in {"og:image","og:image:url","twitter:image","twitter:image:src"}:
            if a.get("content"):self.images.append(a["content"])

def discover(item,fetch=public_http.fetch):
    source=item["url"]
    if item["kind"]=="project":
        p=urlsplit(source)
        if p.hostname!="github.com" or not re.fullmatch(r"/[\w.-]+/[\w.-]+/?",p.path):return []
        repo=p.path.strip("/")
        r=fetch("https://api.github.com/repos/"+repo+"/readme",hosts={"api.github.com"},accept="application/json")
        if r.mime!="application/json":return []
        doc=json.loads(r.body)
        import base64
        if doc.get("encoding")!="base64":return []
        body=base64.b64decode(doc["content"],validate=False).decode("utf8",errors="replace")
        base=doc.get("download_url","")
        if not base.startswith("https://raw.githubusercontent.com/"+repo+"/"):return []
        source=doc.get("html_url",source)
        pairs=re.findall(r"!\[([^\]]{1,200})\]\(([^\s)]+)",body)
        # Explicit screenshot/UI wording, not arbitrary README images.
        urls=[urljoin(base,v) for label,v in pairs if re.search(r"screenshot|screen shot|workbench|dashboard|interface|preview|界面|工作台|截图|لقطة|واجهة",label,re.I)]
        return [{"url":u,"sourceUrl":source,"kind":"project-screenshot","discovery":"official-readme-labelled"} for u in dict.fromkeys(urls) if candidate_url(u)][:5]
    p=public_http.target(source)
    if p.hostname in ("news.google.com","arxiv.org","export.arxiv.org"):return []
    r=fetch(source,hosts={p.hostname},limit=500000,accept="text/html")
    if r.mime not in ("text/html","application/xhtml+xml"):return []
    parser=Metadata();parser.feed(r.body.decode("utf8",errors="replace"))
    return [{"url":u,"sourceUrl":r.url,"kind":"official-news-image","discovery":"publisher-metadata"} for u in dict.fromkeys(urljoin(r.url,x) for x in parser.images) if candidate_url(u)][:3]

def image_signature(mime,body):
    if mime=="image/png" and body.startswith(b"\x89PNG\r\n\x1a\n") and len(body)>=33 and body[12:16]==b"IHDR":
        w,h=struct.unpack(">II",body[16:24])
        return 0<w<=12000 and 0<h<=12000 and w*h<=40000000
    if mime=="image/jpeg":
        if not body.startswith(b"\xff\xd8") or not body.endswith(b"\xff\xd9"):return False
        i=2
        while i+4<len(body):
            if body[i]!=255:return False
            while i<len(body) and body[i]==255:i+=1
            if i>=len(body):return False
            marker=body[i];i+=1
            if marker in (0xd8,0xd9,0xda):return False
            if i+2>len(body):return False
            length=int.from_bytes(body[i:i+2],"big")
            if length<2 or i+length>len(body):return False
            if marker in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf) and length>=8:
                h,w=struct.unpack(">HH",body[i+3:i+7])
                return 0<w<=12000 and 0<h<=12000 and w*h<=40000000
            i+=length
        return False
    if mime=="image/gif" and body[:6] in (b"GIF87a",b"GIF89a") and len(body)>13:
        w,h=struct.unpack("<HH",body[6:10]);return 0<w<=12000 and 0<h<=12000 and w*h<=40000000
    if mime=="image/webp":return len(body)>20 and body[:4]==b"RIFF" and body[8:12]==b"WEBP" and int.from_bytes(body[4:8],"little")+8==len(body)
    return False
def verify_image(url,fetch=public_http.fetch,with_body=False):
    if not candidate_url(url):raise ValueError("unsupported or non-content image")
    r=fetch(url,limit=8000000,accept="image/png,image/jpeg,image/gif,image/webp")
    if not candidate_url(r.url) or r.mime not in MIME or not image_signature(r.mime,r.body):
        raise ValueError("image MIME/signature or final URL rejected")
    evidence={"finalUrl":r.url,"mime":r.mime,"sha256":hashlib.sha256(r.body).hexdigest(),"bytes":len(r.body),"redirects":r.redirects,"verifiedAt":stamp()}
    return (evidence,r.body) if with_body else evidence

def validate_approval(row):
    for k in ("id","itemUrl","url","sourceUrl","kind","attribution","rightsUrl","rightsBasis","rightsNote","reviewedAt","reviewer","altAr","sha256"):
        if not isinstance(row.get(k),str) or not row[k].strip():raise ValueError("missing media "+k)
    if row["kind"] not in KINDS or row.get("visualReview") is not True or row["rightsBasis"] not in ("explicit-permission","licensed","public-domain"):raise ValueError("visual and reuse approval required")
    if not re.fullmatch(r"[0-9a-f]{64}",row["sha256"]):raise ValueError("invalid reviewed hash")
    date=dt.datetime.fromisoformat(row["reviewedAt"].replace("Z","+00:00"))
    if date.tzinfo is None or date>dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=10):raise ValueError("invalid review date")
    for k in ("itemUrl","sourceUrl","rightsUrl"):public_http.target(row[k])
    if not candidate_url(row["url"]):raise ValueError("invalid approved media URL")
    item=urlsplit(row["itemUrl"]);source=urlsplit(row["sourceUrl"])
    if row["kind"]=="project-screenshot" and (item.hostname!="github.com" or source.hostname!="github.com" or not source.path.startswith(item.path.rstrip("/")+"/")):raise ValueError("project source not same repository")
    if row["kind"]=="official-news-image" and item.hostname!=source.hostname:raise ValueError("news image source not same publisher")
    return row

def plan(feed,queue,media):
    rows=queue.setdefault("items",{})
    for item in feed["items"]:
        ident=item["id"];old=rows.get(ident)
        if old and old["itemUrl"]!=item["url"]:
            # Do not silently relabel previous evidence.
            queue.setdefault("history",[]).append(old);old=None
        row=old or {"id":ident,"itemUrl":item["url"],"kind":item["kind"],"attempts":0,"candidates":[],"status":"pending"}
        row["active"]=True
        row["legacyUrls"]=list(dict.fromkeys(row.get("legacyUrls",[])+[x for x in [item.get("image"),*item.get("gallery",[])] if x]))
        approved=media["items"].get(ident)
        if approved and approved["itemUrl"]==item["url"]:row["status"]="verified"
        rows[ident]=row
    active={x["id"] for x in feed["items"]}
    for ident,row in rows.items():row["active"]=ident in active
    return queue

def run(mode,limit=6,selected=()):
    feed=load(ROOT/"site/data/feed.json",{})
    queue=load(QUEUE,{"version":1,"items":{},"history":[]})
    media=load(OUTPUT,{"version":1,"items":{}})
    plan(feed,queue,media)
    approved=[]
    for path in sorted(APPROVALS.glob("*.json")):
        doc=load(path,{})
        if doc.get("version")!=1 or not isinstance(doc.get("items"),list):raise ValueError("invalid media approval batch")
        approved.extend(validate_approval(x) for x in doc["items"])
    if mode=="refresh":
        active={x["id"]:x for x in feed["items"]}
        for row in approved:
            item=active.get(row["id"])
            if not item or item["url"]!=row["itemUrl"] or (item["kind"]=="project")!=(row["kind"]=="project-screenshot"):continue
            try:
                # Re-fetch provenance and reuse evidence from the exact reviewed URLs.
                candidates=discover(item)
                if not any(c["url"]==row["url"] and c["sourceUrl"]==row["sourceUrl"] and c["kind"]==row["kind"] for c in candidates):
                    raise ValueError("image not present in current official source discovery")
                rights=public_http.fetch(row["rightsUrl"],limit=500000,accept="text/html,text/plain,application/json")
                if rights.mime not in ("text/html","text/plain","application/json","application/xhtml+xml"):raise ValueError("rights source inaccessible or unexpected MIME")
                evidence,body=verify_image(row["url"],with_body=True)
                if evidence["sha256"]!=row["sha256"]:raise ValueError("image differs from visually reviewed bytes")
                previous=media["items"].get(row["id"])
                if previous and previous["itemUrl"]!=row["itemUrl"]:raise ValueError("historical media identity conflict")
                records=list(previous["images"]) if previous else []
                # Serve immutable verified bytes, not a mutable remote URL.
                extension={"image/png":"png","image/jpeg":"jpg","image/gif":"gif","image/webp":"webp"}[evidence["mime"]]
                name=evidence["sha256"]+"."+extension
                ASSETS.mkdir(parents=True,exist_ok=True)
                asset=ASSETS/name
                if asset.exists() and asset.read_bytes()!=body:raise ValueError("local content-addressed image mismatch")
                if not asset.exists():
                    tmp=asset.with_suffix(".tmp");tmp.write_bytes(body);tmp.replace(asset)
                entry={**row,**evidence,"assetPath":"assets/editorial-media/"+name}
                if not any(x["sha256"]==entry["sha256"] for x in records):records.append(entry)
                media["items"][row["id"]]={"itemUrl":row["itemUrl"],"images":records}
            except (ValueError,URLError,TimeoutError,OSError) as exc:
                queue["items"][row["id"]]["lastError"]=str(exc)[:220]
        todo=sorted((r for r in queue["items"].values() if r["active"] and r["status"]!="verified" and (not selected or r["id"] in selected)),key=lambda x:(x.get("lastAttempt",""),x["id"]))[:max(0,min(limit,20))]
        for row in todo:
            row["attempts"]+=1;row["lastAttempt"]=stamp()
            try:
                candidates=discover(active[row["id"]])
                for c in candidates:
                    prior=next((x for x in row["candidates"] if x["url"]==c["url"]),None)
                    if prior is None:
                        c["rightsStatus"]="unverified";c["visualStatus"]="unverified"
                        row["candidates"].append(c);prior=c
                    if "network" not in prior or "error" in prior:
                        try:
                            prior["network"]=verify_image(c["url"]);prior.pop("error",None)
                        except (ValueError,URLError,TimeoutError,OSError) as exc:prior["error"]=str(exc)[:220]
                row["status"]="needs-review" if row["candidates"] else "no-candidate"
                row.pop("lastError",None)
            except (ValueError,URLError,TimeoutError,OSError) as exc:
                row["status"]="retry";row["lastError"]=str(exc)[:220]
            save(QUEUE,queue)
    plan(feed,queue,media)
    schema_contract.contract("media",media)
    schema_contract.contract("media-repair",queue)
    save(OUTPUT,media);save(QUEUE,queue)
    print(f"Media repair queue: {len(queue['items'])} identities; {len(media['items'])} approved media records")
    if mode=="refresh":
        for row in todo:
            print(json.dumps({"id":row["id"],"status":row["status"],"candidates":row["candidates"],"lastError":row.get("lastError")},ensure_ascii=False))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["plan","refresh"]);p.add_argument("--limit",type=int,default=6);p.add_argument("--id",action="append",default=[])
    a=p.parse_args();run(a.mode,a.limit,a.id)
