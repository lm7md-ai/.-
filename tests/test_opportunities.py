import unittest
from urllib.error import HTTPError
from urllib.request import Request
from scripts import opportunities as mod


STAMP = "2026-11-29T08:00:00+03:00"
HOST = "academy.example.org"
URL = "https://" + HOST + "/events/program"
CONFIG = {"hosts":[HOST],"url":URL,"organizer":"أكاديمية","category":"training"}


def record(identifier="program-2026", stamp=STAMP):
    return {"id":identifier,"titleAr":"برنامج تقني","organizer":"أكاديمية","category":"training",
            "officialUrl":URL,"sources":[{"title":"الإعلان","url":URL}],"reviewedAt":stamp,
            "updatedAt":stamp,"startDate":"2026-12-03"}


class TestOpportunities(unittest.TestCase):
    def test_dates_require_offset_and_order(self):
        self.assertEqual(mod.date_value("2026-12-03").utcoffset().total_seconds(),10800)
        with self.assertRaises(ValueError):
            mod.validate({**record(),"startDate":"2026-12-03T13:00:00"}, {HOST})
        with self.assertRaises(ValueError):
            mod.validate({**record(),"endDate":"2026-12-02"}, {HOST})

    def test_source_policy_and_redirect(self):
        with self.assertRaises(ValueError):
            mod.validate({**record(),"officialUrl":"https://other.example.org/path"},{HOST})
        with self.assertRaises(HTTPError):
            mod.OrganizerRedirects({HOST}).redirect_request(Request(URL),None,302,"Found",{}, "https://other.example.org/path")
        self.assertTrue(mod.OrganizerRedirects({HOST}).redirect_request(Request(URL),None,302,"Found",{},URL+"/2"))

    def test_merges_concurrent_edits_without_losing_history(self):
        old=record()
        new={**record("alternate-2026","2026-11-29T08:15:00+03:00"),"status":"closed"}
        stale={**record("alternate-2026","2026-11-29T08:05:00+03:00"),"status":"open"}
        extra={**record("another-2026"),"startDate":"2026-12-04"}
        result=mod.merge_records([old],[],[stale,new,extra])
        matching=next(x for x in result if x["id"]==old["id"])
        self.assertEqual(matching["status"],"closed")
        self.assertIn(new["id"],matching["aliases"])
        self.assertEqual(len(result),2)
        self.assertEqual(mod.merge_records(result,[],[new,stale,extra]),result)

    def test_parse_structured_event_and_preserve_manual_dates(self):
        parser=mod.EventPage()
        parser.feed('<script type="application/ld+json">{"@graph":[{"@type":"EducationEvent","name":"برنامج تقني","startDate":"2026-12-03","location":{"address":{"addressCountry":"SA"}}}]}</script>')
        event=next(mod.event_objects(parser.data))
        row=mod.event_record(event,URL,CONFIG,STAMP)
        current={**record(),"registrationDeadline":"2026-12-02"}
        result=mod.merge_records([current],[row],[])
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]["registrationDeadline"],"2026-12-02")
        self.assertNotIn("registrationDeadline",row)
        self.assertIsNone(mod.event_record({**event,"location":{"address":{"addressCountry":"US"}}},URL,CONFIG,STAMP))

    def test_history_uses_riyadh_days_and_updates_same_day(self):
        ongoing = {**record(), "endDate": "2026-12-02"}
        cancelled = {**record("cancelled-example"), "status": "cancelled"}
        first = mod.capture_history([], [ongoing], "2026-11-29T20:55:00+00:00")
        second = mod.capture_history(first, [ongoing, cancelled], "2026-11-29T21:05:00+00:00")
        self.assertEqual(first, [{"date":"2026-11-29","active":1,"total":1}])
        self.assertEqual(second[-1], {"date":"2026-11-30","active":1,"total":2})
        self.assertEqual(mod.capture_history(second, [ongoing,cancelled], "2026-11-29T22:00:00+00:00"), second)

    def test_repository_data(self):
        hosts={host for item in mod.load_catalog() for host in item["hosts"]}
        records=mod.load_submissions(hosts)
        self.assertGreaterEqual(len(records),10)
        self.assertTrue(any((x.get("analysis") or {}).get("ideas") for x in records))
