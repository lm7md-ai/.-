import unittest
from scripts import audit_scoreboard as scores, editorial_checkpoint as checkpoints, audit_tier1 as tier, publication_outcome as pub

class EngineeringAuditTests(unittest.TestCase):
    def test_legacy_scoreboard(self):
        import json
        events=scores.read_events((scores.ROOT/"audit_issues_log.md").read_text(encoding="utf-8"))
        self.assertEqual(scores.derive(events),json.loads((scores.ROOT/"models_scoreboard.json").read_text(encoding="utf-8")))

    def test_repeat_and_false_flag(self):
        t="2026-11-30T02:00:00Z"
        base={"event":"ISSUE","utc":t,"discovering_model":"A","offending_model":"B","severity":"CRITICAL","cycle_id":"c","defect_type":"link","affected_files_or_items":["x"],"evidence_before":"broken","fix_after":"verified","status":"verified_fixed"}
        e=[{"event":"INITIALIZATION","event_id":"init","utc":t},
           dict(base,event_id="one",root_cause_id="r1",is_repeat_offense=False),
           dict(base,event_id="two",root_cause_id="r2",is_repeat_offense=True),
           {"event":"DISPUTE","event_id":"d","utc":t,"issue_id":"two","claimant":"B","counter_evidence":"source"},
           {"event":"DISPUTE_RESOLUTION","event_id":"r","utc":t,"dispute_id":"d","reviewer":"C","outcome":"upheld","reason":"verified"}]
        m=scores.derive(e)["models"]
        self.assertEqual(m["A"]["score"],1)
        self.assertEqual(m["B"]["score"],-2)
        self.assertEqual(m["B"]["repeat_offenses"],0)
        self.assertEqual(m["A"]["false_flags"],1)
        with self.assertRaises(ValueError): scores.derive(e+[dict(e[-1],event_id="r2")])

    def test_duplicate_and_incomplete(self):
        with self.assertRaises(ValueError): tier.unique(["x","x"],"ids")
        with self.assertRaises(ValueError):
            scores.derive([{"event":"INITIALIZATION","event_id":"init","utc":"2026-11-30T02:00:00Z"},{"event":"CLEAN_RUN","event_id":"x","utc":"2026-11-30T02:00:00Z","discovering_model":"A","audited_model":"B","audited_cycle":"c","tier1_complete":True,"tier2_complete":False}])

    def test_image_source_contract(self):
        for value in ("", "صورة المصدر الأصلي", "https://example.com/source"):
            self.assertTrue(tier.image_source(value))
        for value in (None, 42, "unknown", "http://example.com", "https://", "https://example.com:444/source", "https://example.com:bad/source"):
            self.assertFalse(tier.image_source(value))

    def test_publication_outcome(self):
        for phase, expected in pub.FAILURES.items():
            self.assertEqual(pub.classify(phase, False, {}), expected)
        self.assertEqual(pub.classify("published", True, {"feed_new":0}), "SUCCESS_NO_ELIGIBLE_CONTENT")
        self.assertEqual(pub.classify("published", True, {"editorial_updated":1}), "SUCCESS_WITH_NEW_CONTENT")
        self.assertEqual(pub.classify("published", False, {"feed_new":2}), "FAILED_DEPLOYMENT")
        self.assertEqual(pub.classify("published", True, {"feed_new":2}, True), "FAILED_SOURCE_FETCH")

    def test_checkpoint(self):
        doc={"version":1,"units":{}}; sha="a"*40
        checkpoints.update(doc,"news:one","prepared",sha,"source")
        checkpoints.update(doc,"news:one","prepared",sha,"source")
        unit=next(iter(doc["units"].values()))
        self.assertEqual(len(unit["history"]),1)
        with self.assertRaises(ValueError): checkpoints.update(doc,"news:one","deployed",sha,"not verified")
        checkpoints.update(doc,"news:one","blocked",sha,"source unavailable")
        checkpoints.update(doc,"news:one","retry",sha,"retry")
        checkpoints.validate(doc)

if __name__=="__main__": unittest.main()
