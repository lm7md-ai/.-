"""Bounded HTTPS-only public fetches: DNS pinning, TLS hostname checks, robots, redirects."""
import http.client
import ipaddress
import socket
import ssl
import urllib.robotparser
from dataclasses import dataclass
from urllib.parse import urlsplit, urljoin, quote
from urllib.error import HTTPError, URLError
from functools import lru_cache

AGENT="NabdPublicResearch/1.0"
class PolicyError(ValueError): pass

def target(url):
    if not isinstance(url,str) or any(c.isspace() or ord(c)<32 for c in url):
        raise PolicyError("invalid URL")
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username is not None or p.password is not None or p.port not in (None,443) or "." not in p.hostname or "%" in p.netloc or "\\" in p.netloc:
        raise PolicyError("only public HTTPS port 443 permitted")
    try: ipaddress.ip_address(p.hostname)
    except ValueError: pass
    else: raise PolicyError("IP literal forbidden")
    return p

def public_addresses(host):
    addresses=sorted({a[4][0] for a in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)})
    if not addresses: raise PolicyError("no DNS addresses")
    for raw in addresses:
        ip=ipaddress.ip_address(raw)
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_loopback or ip.is_link_local or getattr(ip,"ipv4_mapped",None):
            raise PolicyError("non-public DNS answer")
    return sorted(addresses,key=lambda raw:(ipaddress.ip_address(raw).version,raw))

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, ip, timeout):
        super().__init__(host,443,timeout=timeout,context=ssl.create_default_context())
        self.ip=ip
    def connect(self):
        raw=socket.create_connection((self.ip,443),self.timeout)
        try: self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except BaseException:
            raw.close()
            raise

@dataclass
class Response:
    url:str
    mime:str
    body:bytes
    redirects:list

def raw_fetch(url, *, hosts=None, limit=1500000, timeout=6, redirects=4, accept="text/html,application/json", check=None):
    chain=[]
    for _ in range(redirects+1):
        p=target(url)
        if hosts is not None and p.hostname not in hosts: raise PolicyError("outside approved host")
        if check is not None: check(url)
        addresses=public_addresses(p.hostname)
        conn=None
        response=None
        path=quote(p.path or "/",safe="/%:@!        conn=PinnedHTTPS(p.hostname,addresses[0],timeout)
        try:
            path=p.path or "/"
            if p.query: path+="?"+p.query
            conn.request("GET",path,headers={"User-Agent":AGENT,"Accept":accept,"Accept-Encoding":"identity","Connection":"close"})
            response=conn.getresponse()'()*+,;=-._~")
        if p.query: path+="?"+quote(p.query,safe="%:/?@!        conn=PinnedHTTPS(p.hostname,addresses[0],timeout)
        try:
            path=p.path or "/"
            if p.query: path+="?"+p.query
            conn.request("GET",path,headers={"User-Agent":AGENT,"Accept":accept,"Accept-Encoding":"identity","Connection":"close"})
            response=conn.getresponse()'()*+,;=-._~")
        last=None
        for ip in addresses[:3]:
            candidate=PinnedHTTPS(p.hostname,ip,timeout)
            try:
                candidate.request("GET",path,headers={"User-Agent":AGENT,"Accept":accept,"Accept-Encoding":"identity","Connection":"close"})
                response=candidate.getresponse()
                conn=candidate
                break
            except (OSError,http.client.HTTPException) as exc:
                last=exc;candidate.close()
        if response is None: raise URLError(str(last))
        try:
            if response.status in (301,302,303,307,308):
                location=response.getheader("Location")
                if not location: raise PolicyError("redirect without location")
                next_url=urljoin(url,location)
                target(next_url)
                if next_url==url or next_url in chain: raise PolicyError("redirect loop")
                chain.append(url);url=next_url
                continue
            if response.status!=200:
                raise HTTPError(url,response.status,response.reason,response.headers,None)
            if response.getheader("Content-Encoding","identity").lower()!="identity": raise PolicyError("unexpected encoding")
            size=response.getheader("Content-Length")
            if size and (not size.isdigit() or int(size)>limit): raise PolicyError("response too large")
            body=response.read(limit+1)
            if len(body)>limit: raise PolicyError("response too large")
            mime=response.getheader("Content-Type","").split(";",1)[0].strip().lower()
            return Response(url,mime,body,chain)
        except (OSError,http.client.HTTPException) as exc:
            if isinstance(exc,HTTPError): raise
            raise URLError(str(exc)) from exc
        finally: conn.close()
    raise PolicyError("too many redirects")

@lru_cache(maxsize=256)
def robots_for(origin):
    parser=urllib.robotparser.RobotFileParser()
    try:
        r=raw_fetch(origin+"/robots.txt",hosts={urlsplit(origin).hostname},limit=256000,accept="text/plain")
        if r.mime not in ("text/plain","application/octet-stream"): raise PolicyError("unexpected robots response")
        parser.parse(r.body.decode("utf8",errors="replace").splitlines())
    except HTTPError as exc:
        if exc.code in (404,410): parser.parse(["User-agent: *","Disallow:"])
        else: raise PolicyError("robots unavailable or restricted") from exc
    return parser

def robots_check(url):
    p=target(url)
    robot=robots_for("https://"+p.hostname)
    if not robot.can_fetch(AGENT,url): raise PolicyError("robots disallows path")

def fetch(url,**kwargs):
    return raw_fetch(url,check=robots_check,**kwargs)
