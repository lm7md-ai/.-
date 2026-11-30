import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts import news_inbox as inbox, update_feed as collector

NOW = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
NAME = NOW.strftime("%Y-%m-%d-%H%MZ") + "-task00-test.json"


def item(url="https://example.org/research/new", title="Verified new robotics research"):
    return dict(id=collector.stable_id(url), kind="news", url=url, title=title,
                description="Verified research", impact="تحليل مبدئي", source="Example",
                category="أبحاث", region="عالمي", publishedAt=NOW.isoformat(), image="",
                points=0, comments=0, metric="التقدير: حداثة ومصدر", ideaDomain="general")


def pair(row):
    return dict(url=row["url"], titleAr="بحث جديد في الروبوتات",
                summaryAr="دراسة بحثية موثقة.", whyItMatters="تساعد الباحثين.",
                audience="الباحثون", nextSteps=["راجع الدراسة"], limitations="لم نختبرها.",
                basis="article", reviewedAt=NOW.isoformat(),
                sources=[{"title":"المصدر", "url":row["url"]}])


def batch(*items):
    return {"version":1, "items":list(items)}


class TestNewsInbox(unittest.TestCase):
    def setUp(self):
        self.feed = {"items":[]}
        self.seen = {"ids":[], "titles":[]}
        self.row = item()
        self.pairs = {self.row["id"]:pair(self.row)}

    def plan(self, rows, strict=True):
        return inbox.plan(self.feed, self.seen, [(NAME,batch(*rows))], self.pairs, NOW, strict=strict)

    def test_valid_exact_pair(self):
        rows, skipped = self.plan([self.row])
        self.assertEqual(len(rows),1)
        self.assertEqual(skipped,[])
        self.assertIn("score",rows[0])
        self.assertEqual(rows[0]["firstSeenAt"],NOW.isoformat())

    def test_explicit_backfill_flags_accept_old_article_and_keep_original_date(self):
        for flag in ("backfill", "historical"):
            with self.subTest(flag=flag):
                row = item("https://example.org/archive/" + flag, "Landmark historical report " + flag)
                original_date = (NOW - dt.timedelta(days=90)).isoformat()
                row["publishedAt"] = original_date
                row[flag] = True
                self.pairs = {row["id"]:pair(row)}
                rows, skipped = self.plan([row])
                self.assertEqual(len(rows), 1)
                self.assertEqual(skipped, [])
                self.assertEqual(rows[0]["publishedAt"], original_date)
                self.assertNotIn("backfill", rows[0])
                self.assertNotIn("historical", rows[0])

    def test_non_backfill_still_obeys_21_day_window(self):
        old = dict(self.row, publishedAt=(NOW - dt.timedelta(days=22)).isoformat())
        with self.assertRaisesRegex(ValueError, "21-day freshness window"):
            self.plan([old])
        rows, skipped = self.plan([old], strict=False)
        self.assertEqual(rows, [])
        self.assertEqual(skipped, [(old["id"], "expired during publication queue")])
        old["backfill"] = False
        with self.assertRaisesRegex(ValueError, "21-day freshness window"):
            self.plan([old])

    def test_backfill_flag_does_not_bypass_feed_or_seen_duplicates(self):
        row = item("https://example.org/archive/duplicate", "Old duplicate report")
        row["publishedAt"] = (NOW - dt.timedelta(days=90)).isoformat()
        row["backfill"] = True
        self.pairs = {row["id"]:pair(row)}

        self.feed["items"] = [dict(row, id="legacy", url=row["url"] + "?utm_source=old")]
        with self.assertRaisesRegex(ValueError, "already known"):
            self.plan([row])

        self.feed["items"] = []
        self.seen["ids"] = [row["id"]]
        with self.assertRaisesRegex(ValueError, "already known"):
            self.plan([row])

        self.seen["ids"] = []
        self.seen["titles"] = [collector.title_fingerprint(row["title"])]
        with self.assertRaisesRegex(ValueError, "already known"):
            self.plan([row])

    def test_backfill_does_not_bypass_original_source_review(self):
        row = item("https://example.org/archive/unverified", "Old unverified report")
        row["publishedAt"] = (NOW - dt.timedelta(days=90)).isoformat()
        row["backfill"] = True
        bad_pair = pair(row)
        bad_pair["basis"] = "metadata"
        self.pairs = {row["id"]:bad_pair}
        with self.assertRaisesRegex(ValueError, "original article review and exact source"):
            self.plan([row])

        bad_pair = pair(row)
        bad_pair["sources"] = [{"title":"Different page", "url":"https://example.org/other"}]
        self.pairs = {row["id"]:bad_pair}
        with self.assertRaisesRegex(ValueError, "original article review and exact source"):
            self.plan([row])

    def test_backfill_flags_must_be_booleans_and_do_not_allow_future_dates(self):
        for value in (1, "true", None):
            with self.subTest(value=value):
                row = dict(self.row, backfill=value)
                with self.assertRaisesRegex(ValueError, "expected boolean"):
                    self.plan([row])
        future = dict(self.row, publishedAt=(NOW + dt.timedelta(days=1)).isoformat(), historical=True)
        with self.assertRaisesRegex(ValueError, "outside the 21-day freshness window"):
            self.plan([future])

    def test_active_and_seen_duplicate_rejected(self):
        self.feed["items"] = [self.row]
        with self.assertRaisesRegex(ValueError,"already known"):
            self.plan([self.row])
        self.feed["items"] = []
        self.seen["ids"] = [self.row["id"]]
        with self.assertRaisesRegex(ValueError,"already known"):
            self.plan([self.row])

    def test_canonical_url_and_batch_duplicate_rejected(self):
        self.feed["items"] = [dict(self.row,id="legacy",url=self.row["url"]+"?utm_source=x")]
        with self.assertRaisesRegex(ValueError,"already known"):
            self.plan([self.row])
        self.feed["items"] = []
        with self.assertRaisesRegex(ValueError,"duplicate"):
            self.plan([self.row,self.row])

    def test_title_history_duplicate_rejected(self):
        self.seen["titles"] = [collector.title_fingerprint(self.row["title"])]
        with self.assertRaisesRegex(ValueError,"already known"):
            self.plan([self.row])

    def test_bad_url_id_image_timestamp_or_pair(self):
        for key,value in [("url","http://example.org"),("id","wrong"),("image","javascript:alert(1)"),
                          ("publishedAt","2026-01-01"),("points",True),("kind","project")]:
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    self.plan([dict(self.row,**{key:value})])
        self.pairs = {}
        with self.assertRaisesRegex(ValueError,"missing exact"):
            self.plan([self.row])

    def test_concurrent_duplicate_skipped_not_overwritten(self):
        self.feed["items"] = [dict(self.row,description="Original")]
        rows, skipped = self.plan([self.row], strict=False)
        self.assertEqual(rows,[])
        self.assertEqual(len(skipped),1)
        self.assertEqual(self.feed["items"][0]["description"],"Original")

    def test_import_archive_and_paired_editorial_without_loss(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            feed, seen = root/"feed.json",root/"seen.json"
            pending, archive, pairs = root/"news-inbox",root/"news-archive",root/"inbox"
            pending.mkdir(); pairs.mkdir()
            prior = item("https://example.org/prior","Prior original technical article")
            feed.write_text(json.dumps({"items":[prior],"timezone":"Asia/Riyadh","rankNote":"existing"}))
            seen.write_text(json.dumps(self.seen))
            (pending/NAME).write_text(json.dumps(batch(self.row)))
            (pairs/"pair.json").write_text(json.dumps({"version":1,"items":self.pairs}))
            kwargs=dict(feed_path=feed,seen_path=seen,inbox=pending,archive=archive,editorial_inbox=pairs,now=NOW)
            self.assertEqual(inbox.run("validate",**kwargs),(1,0))
            self.assertEqual(inbox.run("import",**kwargs),(1,0))
            updated=json.loads(feed.read_text())
            self.assertEqual(len(updated["items"]),2)
            self.assertEqual(updated["rankNote"],"existing")
            self.assertTrue((archive/NAME).is_file())
            self.assertIn(self.row["id"],json.loads(seen.read_text())["ids"])
            self.assertTrue((pairs/"pair.json").is_file())
            self.assertEqual(inbox.run("import",**kwargs),(0,0))
            with patch.object(collector,"MAX_NEWS",1), patch.object(collector,"MAX_INBOX_NEWS",1):
                merged,_=collector.merge([],updated["items"],{self.row["id"]})
            self.assertEqual({x["id"] for x in merged},{prior["id"],self.row["id"]})

    def test_import_backfill_flag_is_inbox_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            feed, seen = root/"feed.json",root/"seen.json"
            pending, archive, pairs = root/"news-inbox",root/"news-archive",root/"inbox"
            pending.mkdir(); pairs.mkdir()
            old = item("https://example.org/archive/landmark", "Landmark historical report")
            original_date = (NOW - dt.timedelta(days=365)).isoformat()
            old["publishedAt"] = original_date
            old["historical"] = True
            paired = pair(old)
            feed.write_text(json.dumps({"items":[],"timezone":"Asia/Riyadh","rankNote":"existing"}))
            seen.write_text(json.dumps({"ids":[],"titles":[]}))
            (pending/NAME).write_text(json.dumps(batch(old)))
            (pairs/"pair.json").write_text(json.dumps({"version":1,"items":{old["id"]:paired}}))
            kwargs=dict(feed_path=feed,seen_path=seen,inbox=pending,archive=archive,
                        editorial_inbox=pairs,now=NOW)
            self.assertEqual(inbox.run("validate",**kwargs),(1,0))
            self.assertEqual(inbox.run("import",**kwargs),(1,0))
            published=json.loads(feed.read_text())["items"][0]
            self.assertEqual(published["publishedAt"],original_date)
            self.assertNotIn("backfill",published)
            self.assertNotIn("historical",published)
            self.assertIn(old["id"],json.loads(seen.read_text())["ids"])

    def test_invalid_batch_does_not_write(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"bad.json"
            path.write_text('{"version":1,"version":2,"items":[]}')
            with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
                inbox.load(path)
