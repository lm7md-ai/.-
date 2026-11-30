"""Organizer-specific discovery profiles; only explicit page-level evidence becomes records."""
import re
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,urlunsplit

# The host and route policy is deliberately source-specific. Unknown routes stay candidates,
# not invented API endpoints. The catalog remains the authoritative host allowlist.
PROFILES={
"tuwaiq.edu.sa":("tuwaiq",r"/bootcamp/[\w-]+/view/?",False),
"athkax.sdaia.gov.sa":("sdaia",r"/(?:programs|program)/[\w-]+/?",False),
"safcsp.org.sa":("safcsp",r"/(?:ar/|en/)?(?:events|programs|initiatives)/[^/]+/?",False),
"www.mcit.gov.sa":("mcit",r"/(?:ar|en)/(?:events|initiatives|programs)/[^/]+/?",False),
"www.moe.gov.sa":("moe",r"/(?:ar|en)/(?:[^/]+/){1,4}(?:events|initiatives|programs)/[^/]+",False),
"www.monshaat.gov.sa":("monshaat",r"/(?:ar|en)/(?:events|programs|initiatives)/[^/]+/?",False),
"hub.misk.org.sa":("misk",r"/(?:en/|ar/)?programs/[\w-]+/[\w-]+/?",False),
"ntdp.mcit.gov.sa":("ntdp",r"/(?:ar/|en/)?(?:programs|initiatives)/[^/]+/?",False),
"mcit.gov.sa":("code",r"/(?:ar/|en/)?code/[^/]+/?",False),
"academy.kaust.edu.sa":("kaust-academy",r"/(?:ar/)?(?:programs/[^/]+|program/[^/]+/[^/]+)/?",False),
"www.kaust.edu.sa":("kaust",r"/en/innovate/(?:[^/]+/)*[^/]+/?",False),
"telethon.aicksu.com":("telethon",r"/(?:about|registration|event)/?",True),
"misbar.org.sa":("misbar",r"/aiic(?:/[^/]+)?/?",True),
"blackhatmea.com":("blackhat-mea",r"/(?:about-us/key-information|event|registration)/?",True),
"onegiantleap.com":("leap",r"/(?:about|event|registration)/?",True),
"thegarage.sa":("garage",r"/(?:ar/|en/)?(?:programs|accelerators|events)/[^/]+/?",False),
"taqadam.kaust.edu.sa":("taqadam",r"/(?:program|apply|about)/?",True),
"maarefathon.um.edu.sa":("maarefathon",r"/(?:about|registration|event)/?",True),
"www.sdb.gov.sa":("sdb",r"/(?:ar|en)/(?:[^/]+/){0,3}(?:events|hackathon|programs)/[^/]+/?",False),
"attaawebinar.mcit.gov.sa":("attaa",r"/view/\d+/?",False)
}

def profile(config):
    return PROFILES.get(urlsplit(config["url"]).hostname)

class EvidencePage(HTMLParser):
    """Read headings and explicitly identified semantic fields, not arbitrary dates."""
    def __init__(self):
        super().__init__(convert_charrefs=True);self.links=[];self.headings=[];self.h1=None;self.fields={};self.current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):self.links.append(a["href"])
        if tag=="h1":self.h1=[]
        prop=a.get("itemprop","")
        if prop in ("startDate","endDate","name","description","eventStatus","registrationDeadline","registrationStart"):
            value=a.get("datetime") or a.get("content") or a.get("href")
            if value:self.fields.setdefault(prop,[]).append(value)
    def handle_data(self,data):
        if self.h1 is not None:self.h1.append(data)
    def handle_endtag(self,tag):
        if tag=="h1" and self.h1 is not None:
            self.headings.append(" ".join(" ".join(self.h1).split()));self.h1=None

def links(config,markup,base):
    p=profile(config)
    if not p:return []
    parser=EvidencePage();parser.feed(markup)
    pattern=re.compile(p[1],re.I);out=[]
    for raw in parser.links:
        u=urlsplit(urljoin(base,raw))
        if u.scheme=="https" and u.hostname in config["hosts"] and not u.username and not u.password and u.port in (None,443) and pattern.fullmatch(u.path):
            url=urlunsplit((u.scheme,u.netloc,u.path,"",""))
            if url!=base and url not in out:out.append(url)
    return out

def extract(config,markup,url):
    p=profile(config)
    if not p:return []
    detail=re.fullmatch(p[1],urlsplit(url).path,re.I)
    if not detail and not (p[2] and url.rstrip("/")==config["url"].rstrip("/")):return []
    page=EvidencePage();page.feed(markup)
    # A listing with several dates is not a single event.
    f=page.fields
    if len(set(f.get("startDate",[])))!=1 or len(set(page.headings))!=1:return []
    name=page.headings[0]
    if not name:return []
    event={"@type":"Event","name":name,"url":url,"startDate":f["startDate"][0]}
    for k in ("endDate","description","eventStatus"):
        if len(set(f.get(k,[])))==1:event[k]=f[k][0]
    # Registration dates, price, eligibility and links are not inferred from buttons,
    # event start, tickets, generic page text or unrelated events. Leave unknown.
    return [event]
