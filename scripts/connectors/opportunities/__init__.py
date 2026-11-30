"""Organizer-specific discovery profiles; only explicit page-level evidence becomes records."""
import re
import datetime as dt
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,urlunsplit

# The host and route policy is deliberately source-specific. Unknown routes stay candidates,
# not invented API endpoints. The catalog remains the authoritative host allowlist.
PROFILES={
"tuwaiq.edu.sa":("tuwaiq",r"/bootcamp/[\w-]+/view/?",False),
"athkax.sdaia.gov.sa":("sdaia",r"/(?:programs|program)/[\w-]+/?",False),
"safcsp.org.sa":("safcsp",r"/(?:ar/|en/)?(?:events|programs|initiatives)/[^/]+/?",False),
"www.mcit.gov.sa":("mcit",r"/(?:ar|en)/(?:events/[^/]+|initiatives/[^/]+|programs/[^/]+|eti)/?",False),
"www.moe.gov.sa":("moe",r"/(?:ar|en)/(?:updates-and-media/updates|[^/]+/(?:events|initiatives|programs))/[^/]+/?",False),
"www.monshaat.gov.sa":("monshaat",r"/(?:ar|en)/(?:events|programs|initiatives)/[^/]+/?",False),
"hub.misk.org.sa":("misk",r"/(?:en/|ar/)?programs/[\w-]+/[\w-]+/?",False),
"ntdp.mcit.gov.sa":("ntdp",r"/(?:ar/|en/)?(?:programs|initiatives)/[^/]+/?",False),
"mcit.gov.sa":("code",r"/(?:ar/|en/)?code/[^/]+/?",False),
"academy.kaust.edu.sa":("kaust-academy",r"/(?:ar/)?(?:programs/[^/]+|program/[^/]+/[^/]+)/?",False),
"www.kaust.edu.sa":("kaust",r"/en/innovate/(?:[^/]+/)*[^/]+/?",False),
"telethon.aicksu.com":("telethon",r"/(?:about|registration|event)/?",True),
"misbar.org.sa":("misbar",r"/aiic(?:/register)?/?",True),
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
        super().__init__(convert_charrefs=True);self.links=[];self.headings=[];self.h1=None;self.fields={};self.current=None;self.parts=[];self.skip=0;self.row=None;self.cell=None;self.table={}
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):self.links.append(a["href"])
        if tag in ("script","style","template"):self.skip+=1
        if tag=="h1":self.h1=[]
        if tag=="tr":self.row=[]
        if tag in ("td","th") and self.row is not None:self.cell=[]
        prop=a.get("itemprop","")
        if prop in ("startDate","endDate","name","description","eventStatus","registrationDeadline","registrationStart"):
            value=a.get("datetime") or a.get("content") or a.get("href")
            if value:self.fields.setdefault(prop,[]).append(value)
    def handle_data(self,data):
        if self.skip:return
        self.parts.append(data)
        if self.h1 is not None:self.h1.append(data)
        if self.cell is not None:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("script","style","template"):self.skip=max(0,self.skip-1)
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row.append(" ".join(" ".join(self.cell).split()));self.cell=None
        if tag=="tr" and self.row is not None:
            if len(self.row)==2:self.table.setdefault(self.row[0],[]).append(self.row[1])
            self.row=None
        if tag=="h1" and self.h1 is not None:
            self.headings.append(" ".join(" ".join(self.h1).split()));self.h1=None

def links(config,markup,base):
    p=profile(config)
    if not p:return []
    parser=EvidencePage();parser.feed(markup)
    pattern=re.compile(p[1],re.I);out=[]
    for raw in parser.links:
        u=urlsplit(urljoin(base,raw))
        if u.scheme=="https" and u.hostname in config["hosts"] and not u.username and not u.password and u.port in (None,443) and pattern.fullmatch(u.path) and not re.search(r"\.(?:pdf|zip|png|jpg|svg)$",u.path,re.I):
            url=urlunsplit((u.scheme,u.netloc,u.path,"",""))
            if url!=base and url not in out:out.append(url)
    return out

def extract(config,markup,url):
    p=profile(config)
    if not p:return []
    detail=re.fullmatch(p[1],urlsplit(url).path,re.I)
    if not detail and not (p[2] and url.rstrip("/")==config["url"].rstrip("/")):return []
    page=EvidencePage();page.feed(markup)
    special=source_specific(p[0],page,url,config)
    if special:return special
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


DIGITS=str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹","01234567890123456789")
MONTHS={name.lower():i for i,name in enumerate(("January","February","March","April","May","June","July","August","September","October","November","December"),1)}
AR_MONTHS=dict(zip("يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split(),range(1,13)))
def unique_match(pattern,text):
    matches=list(dict.fromkeys(re.findall(pattern,text,re.I)))
    return matches[0] if len(matches)==1 else None
def valid_day(y,m,d):
    try:return dt.date(int(y),int(m),int(d)).isoformat()
    except (ValueError,TypeError):return None
def iso_day(text):
    match=re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})",text.translate(DIGITS).strip())
    return valid_day(*match.groups()) if match else None
def english_day(text):
    m=re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})",text.strip())
    return valid_day(m[3],MONTHS.get(m[1].lower()),m[2]) if m else None
def arabic_time(value):
    m=re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?\s*(صباحاً|صباحًا|صباحا|مساءً|مساء|مساءً|AM|PM)?",value.translate(DIGITS).strip(),re.I)
    if not m:return None
    hour,minute,second=int(m[1]),int(m[2]),int(m[3] or 0)
    if m[4]:
        if not 1<=hour<=12:return None
        hour=hour%12+(12 if m[4].lower() in ("مساءً","مساء","pm") else 0)
    try:return dt.time(hour,minute,second).isoformat()
    except ValueError:return None
def one(page,key):
    values=list(dict.fromkeys(page.table.get(key,[])))
    return values[0] if len(values)==1 else None
def source_specific(name,page,url,config):
    """Observed organizer-specific page contracts, never infer registration from CTA.
    All other organizers retain their own route allowlist + strict semantic parser.
    The source evidence distinguishes extracted dates from reviewed registration.
    """
    text=" ".join(" ".join(page.parts).split()).translate(DIGITS)
    if name=="attaa" and re.fullmatch(r"/view/\d+/?",urlsplit(url).path):
        # Official Ataa event pages expose Arabic date/time/status in a details table.
        # If template text repeats a date it is OK, conflicting dates are rejected.
        if len(set(page.headings))!=1:return []
        raw=one(page,"الموعد")
        day=iso_day(raw) if raw else None
        if not day:
            raw=unique_match(r"(?:^|\s)الموعد\s+(\d{4}-\d{2}-\d{2})(?:\s|$)",text)
            day=iso_day(raw) if raw else None
        if not day:return []
        time=arabic_time(one(page,"التوقيت") or "")
        start=day+"T"+time+"+03:00" if time else day
        event={"@type":"EducationEvent","name":page.headings[0],"url":url,"startDate":start}
        if one(page,"نوع اللقاء")=="رقمي":event["eventAttendanceMode"]="OnlineEventAttendanceMode"
        return [event]
    if name=="kaust-academy" and urlsplit(url).path.rstrip("/") == "/programs/kaust-mathematics-competition":
        # Official program labels distinguish Phase One from the final round.
        first=unique_match(r"Phase one date:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",text)
        final=unique_match(r"Final phase date:\s*([A-Za-z]+)\s+(\d{1,2})\s*[–—-]\s*(\d{1,2}),?\s*(\d{4})",text)
        if not first:return []
        day=english_day(first)
        if not day:return []
        event={"@type":"EducationEvent","name":"KAUST Mathematics Competition","url":url,"startDate":day}
        if final:
            end=valid_day(final[3],MONTHS.get(final[0].lower()),final[2])
            if end and end>=day:event["endDate"]=end
        return [event]
    if name=="maarefathon" and url.rstrip("/")==config["url"].rstrip("/"):
        # Exact Arabic range from the official event landing page; no registration claim.
        if "هاكاثون نبض الابتكار" not in text:return []
        period=unique_match(r"(\d{1,2})\s*[–—-]\s*(\d{1,2})\s+(ديسمبر|نوفمبر|يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر)\s+(\d{4})",text)
        if not period:return []
        a,b,month,year=period;start=valid_day(year,AR_MONTHS[month],a);end=valid_day(year,AR_MONTHS[month],b)
        if not start or not end or end<start:return []
        return [{"@type":"Hackathon","name":"هاكاثون نبض الابتكار","url":url,"startDate":start,"endDate":end}]
    return []

def review_evidence(config,markup,url):
    """Record explicit registration/date evidence as review candidates, never open status.
    Only matching source-specific paths and explicit labels are eligible.
    """
    p=profile(config)
    if not p:return []
    page=EvidencePage();page.feed(markup)
    text=" ".join(" ".join(page.parts).split()).translate(DIGITS)
    evidence=[]
    if p[0]=="misbar" and urlsplit(url).path.rstrip("/") == "/aiic/register":
        value=unique_match(r"يستمر التسجيل في المسابقة حتى (?:الأحد|الاثنين|الثلاثاء|الأربعاء|الخميس|الجمعة|السبت)\s+(\d{1,2})\s+(ديسمبر|نوفمبر|يناير|فبراير|مارس|أبريل|مايو|يونيو|يوليو|أغسطس|سبتمبر|أكتوبر)\s+(\d{4})م?،?\s+الساعة\s+(\d{1,2}:\d{2})\s+(مساءً|مساء|صباحاً|صباحًا)\s+بتوقيت الرياض",text)
        if value:
            d,month,y,t,period=value;day=valid_day(y,AR_MONTHS[month],d);time=arabic_time(t+" "+period)
            if day and time:evidence.append({"kind":"registration-deadline","value":day+"T"+time+"+03:00","sourceUrl":url,"status":"review-required"})
    if p[0]=="kaust-academy" and re.fullmatch(r"/programs/[^/]+/?",urlsplit(url).path):
        value=unique_match(r"Application deadline:\s*([A-Za-z]+\s+\d{1,2},?\s+\d{4})",text)
        day=english_day(value) if value else None
        if day:evidence.append({"kind":"registration-deadline","value":day,"sourceUrl":url,"status":"review-required"})
    return evidence
