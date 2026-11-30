import json
import unittest
from unittest.mock import patch
from scripts import media_pipeline as m, public_http as net, opportunities as o
from scripts.connectors import opportunities as c

class MediaOpportunityTests(unittest.TestCase):
    def test_private_and_mixed_dns_rejected(self):
        for ip in ("127.0.0.1","10.0.0.1","169.254.169.254","::1","224.0.0.1"):
            with patch.object(net.socket,"getaddrinfo",return_value=[(None,None,None,None,("8.8.8.8",443)),(None,None,None,None,(ip,443))]):
                with self.assertRaises(net.PolicyError):net.public_addresses("example.com")
        for u in ("http://example.com","https://127.0.0.1/a","https://example.com:444/a","https://a:b@example.com"):
            with self.assertRaises(ValueError):net.target(u)
    def test_image_candidate_and_mime(self):
        for u in ("https://avatars.githubusercontent.com/u/5","https://example.com/logo.png","https://example.com/screenshot.svg"):
            self.assertFalse(m.candidate_url(u))
        self.assertTrue(m.candidate_url("https://example.com/workbench.jpg"))
        with self.assertRaises(ValueError):
            m.verify_image("https://example.com/workbench.jpg",lambda *a,**k:net.Response(a[0],"image/jpeg",b"<html>error</html>",[]))
        body=bytes.fromhex("ffd8ffc0000b080001000101011100ffd9")
        self.assertEqual(m.verify_image("https://example.com/workbench.jpg",lambda *a,**k:net.Response(a[0],"image/jpeg",body,[]))["bytes"],len(body))
    def test_queue_preserves_history(self):
        q={"version":1,"items":{},"history":[]};media={"items":{}}
        item={"id":"n","kind":"news","url":"https://example.com/one","image":"https://example.com/pic.jpg"}
        m.plan({"items":[item]},q,media);m.plan({"items":[]},q,media)
        self.assertFalse(q["items"]["n"]["active"])
        m.plan({"items":[{**item,"url":"https://example.com/two"}]},q,media)
        self.assertEqual(len(q["history"]),1)
    def test_all_catalog_profiles_and_unknown_status(self):
        catalog=o.load_catalog()
        self.assertEqual(len(catalog),20)
        self.assertEqual(len({c.profile(x)[0] for x in catalog}),20)
        cfg=catalog[0];url="https://tuwaiq.edu.sa/bootcamp/ABC/view"
        markup='<h1>معسكر التقنية</h1><time itemprop="startDate" datetime="2026-12-20">20</time><a href="/register">Register now</a>'
        event=c.extract(cfg,markup,url)[0]
        row=o.event_record(event,url,cfg,"2026-11-30T03:00:00Z")
        self.assertEqual(row["status"],"unknown")
        self.assertNotIn("registrationUrl",row)
        self.assertEqual(c.extract(cfg,'<h1>Test</h1><button>Register now</button>',url),[])
        self.assertEqual(c.links(cfg,'<a href="/bootcamp/ABC/view">a</a><a href="https://evil.example/bootcamp/ABC/view">b</a>',cfg["url"]),[url])
    def test_ambiguous_date_and_history(self):
        cfg=o.load_catalog()[0];url="https://tuwaiq.edu.sa/bootcamp/ABC/view"
        self.assertEqual(c.extract(cfg,'<h1>Title</h1><time itemprop="startDate" datetime="2026-12-01"></time><time itemprop="startDate" datetime="2026-12-02"></time>',url),[])
        previous=[{"date":f"2024-{1+i//28:02d}-{1+i%28:02d}","active":1,"total":1} for i in range(336)]
        previous += [{"date":f"2025-01-{i:02d}","active":1,"total":1} for i in range(1,29)]
        previous += [{"date":f"2025-02-{i:02d}","active":1,"total":1} for i in range(1,10)]
        self.assertEqual(len(o.capture_history(previous,[],"2026-11-30T03:00:00Z")),len(previous)+1)

    def test_approval_requires_visual_rights_and_source(self):
        with self.assertRaises(ValueError):m.validate_approval({"url":"https://example.com/pic.jpg"})
    def test_redirect_to_private_or_unapproved_host(self):
        class Response:
            status=302;reason="Found"
            def getheader(self,key,default=None):return "https://private.example/a" if key=="Location" else default
        with patch.object(net,"public_addresses",return_value=["8.8.8.8"]),patch.object(net,"PinnedHTTPS") as conn:
            conn.return_value.getresponse.return_value=Response()
            with self.assertRaises(net.PolicyError):net.raw_fetch("https://example.com/a",hosts={"example.com"})
        self.assertEqual(conn.call_count,1)

    def test_attaa_official_table(self):
        cfg=next(x for x in o.load_catalog() if c.profile(x)[0]=="attaa")
        url="https://attaawebinar.mcit.gov.sa/view/1478"
        markup='<h1>التوعية الرقمية بالذكاء الاصطناعي والتقنيات الناشئة</h1><table><tr><td>الموعد</td><td>2026-12-01</td></tr><tr><td>التوقيت</td><td>09:00 صباحاً</td></tr><tr><td>نوع اللقاء</td><td>رقمي</td></tr><tr><td>الحالة</td><td>متاحة</td></tr></table>'
        e=c.extract(cfg,markup,url)[0]
        self.assertEqual(e["startDate"],"2026-12-01T09:00:00+03:00")
        r=o.event_record(e,url,cfg,"2026-11-30T03:00:00Z")
        self.assertEqual(r["status"],"unknown")
        self.assertEqual(r["attendanceMode"],"online")
    def test_kaust_distinct_stages(self):
        cfg=next(x for x in o.load_catalog() if c.profile(x)[0]=="kaust-academy")
        url="https://academy.kaust.edu.sa/programs/kaust-mathematics-competition/"
        markup='<h1>KAUST Mathematics Competition</h1><p>Phase one date: January 23, 2027</p><p>Final phase date: April 2 – 4, 2027</p>'
        e=c.extract(cfg,markup,url)[0]
        self.assertEqual(e["startDate"],"2027-01-23");self.assertEqual(e["endDate"],"2027-04-04")
        record=o.event_record(e,url,cfg,"2026-11-30T03:00:00Z")
        old={**record,"id":"manual-2027","officialUrl":cfg["url"],"sources":[{"title":"official","url":cfg["url"]}],"verification":"editor-reviewed","status":"open"}
        result=o.merge_records([old],[record],[])
        self.assertEqual(len(result),1);self.assertEqual(result[0]["id"],"manual-2027");self.assertEqual(result[0]["status"],"open")
    def test_misbar_deadline_is_evidence_not_open(self):
        cfg=next(x for x in o.load_catalog() if c.profile(x)[0]=="misbar")
        url="https://misbar.org.sa/aiic/register"
        evidence=c.review_evidence(cfg,"<p>يستمر التسجيل في المسابقة حتى الأحد 20 ديسمبر 2026م، الساعة 11:59 مساءً بتوقيت الرياض</p>",url)
        self.assertEqual(evidence[0]["value"],"2026-12-20T23:59:00+03:00")
        self.assertEqual(evidence[0]["status"],"review-required")
    def test_maarefathon_explicit_range(self):
        cfg=next(x for x in o.load_catalog() if c.profile(x)[0]=="maarefathon")
        event=c.extract(cfg,"<h1>هاكاثون نبض الابتكار</h1><p>الأربعاء – الخميس 9–10 ديسمبر 2026 (حضوري)</p>",cfg["url"])[0]
        self.assertEqual((event["startDate"],event["endDate"]),("2026-12-09","2026-12-10"))
