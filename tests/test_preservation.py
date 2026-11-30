import copy
import json
import tempfile
import unittest
from pathlib import Path
from scripts import editorial, editorial_preservation as p, schema_contract as sc

def entry(url="https://example.com/a", stamp="2026-01-01T00:00:00Z"):
    return dict(url=url,titleAr="عنوان",summaryAr="ملخص",whyItMatters="أهمية",reviewedAt=stamp,basis="readme",sources=[{"title":"المصدر","url":url}])
def idea(title):
    return dict(title=title,problem="p",approach="a",stack="s",steps=["a","b","c"],metric="m",difficulty="d",risks="r",sources=[{"title":"s","url":"https://example.com/a"}])

class PreservationTests(unittest.TestCase):
    def test_migration_idempotent(self):
        old=entry();old.update(alternatives=["text",{"name":"original","url":"https://example.com/b","fit":"note"}],license="MIT",testEvidence=[],improvements=[idea("one")],unknown={"x":1})
        result=p.normalize_entry("n",old)
        self.assertEqual(result,p.normalize_entry("n",result))
        self.assertEqual(result["alternatives"][1],old["alternatives"][1])
        self.assertEqual(result["license"],{"text":"MIT"})
        self.assertEqual(result["testEvidence"],[])
        self.assertEqual(result["unknown"],old["unknown"])
        self.assertEqual(result["improvements"][0]["aliases"],["proposal:n:improvements:0"])
        self.assertNotIn("proposalId",old["improvements"][0])
    def test_preserving_merge(self):
        old=entry();old.update(improvements=[idea("first"),idea("second")],license={"spdx":"MIT"},extra="keep")
        new=entry(stamp="2026-01-02T00:00:00Z");new.update(improvements=[idea("third"),idea("first")],nextSteps=["عمل"])
        result=p.merge_entry("n",old,new)
        self.assertEqual([x["title"] for x in result["improvements"]],["first","second","third"])
        self.assertEqual(result["extra"],"keep")
        self.assertEqual(result["license"],old["license"])
        self.assertEqual(result,p.merge_entry("n",result,new))
        stale=entry();stale["titleAr"]="stale"
        self.assertEqual(p.merge_entry("n",result,stale)["titleAr"],result["titleAr"])
    def test_stable_rename(self):
        old=p.normalize_entry("n",{**entry(),"spinoffs":[idea("old")]})
        new=entry(stamp="2026-01-02T00:00:00Z")
        new["spinoffs"]=[{**idea("renamed"),"proposalId":old["spinoffs"][0]["proposalId"]}]
        result=p.merge_entry("n",old,new)
        self.assertEqual(result["spinoffs"][0]["proposalId"],old["spinoffs"][0]["proposalId"])
        self.assertEqual(result["spinoffs"][0]["aliases"],old["spinoffs"][0]["aliases"])
    def test_conflicts(self):
        old={**entry(),"improvements":[idea(str(i)) for i in range(10)]}
        with self.assertRaises(ValueError): p.merge_entry("n",old,{**entry(stamp="2026-01-02T00:00:00Z"),"improvements":[idea("extra")]})
        with self.assertRaises(ValueError): p.merge_entry("n",old,entry("https://example.com/b"))
        with self.assertRaises(ValueError): p.merge_entry("n",old,{**entry(),"titleAr":"different"})
    def test_exact_queue_and_legacy_seen(self):
        f={"items":[{"id":"a","url":"https://example.com/a","kind":"news","title":"a","publishedAt":"2026-01-01"},{"id":"b","url":"https://example.com/b","kind":"news","title":"b","publishedAt":"2026-01-02"}]}
        q=editorial.coverage_queue(f,{"items":{"a":entry("https://example.com/wrong"),"archive":entry()}})
        self.assertEqual([x["enrichmentState"] for x in q],["MISSING","URL_MISMATCH"])
        sc.contract("seen",{"ids":["reuters-torchneuron-20261019"],"titles":["title"]})
        with self.assertRaises(ValueError): sc.contract("seen",{"ids":["dup","dup"],"titles":[]})
    def test_all_published_migrate_lossless(self):
        original=json.loads(editorial.EDITORIAL.read_text())
        normalized=p.normalize_document(original)
        self.assertEqual(set(original["items"]),set(normalized["items"]))
        for key,e in original["items"].items():
            n=normalized["items"][key]
            self.assertEqual(e["url"],n["url"])
            self.assertTrue(set(e)<=set(n))
            for group in p.GROUPS:
                self.assertEqual([x["title"] for x in e.get(group,[])],[x["title"] for x in n.get(group,[])])
        sc.contract("editorial-normalized",normalized)
        self.assertEqual(normalized,p.normalize_document(normalized))

    def test_full_tier1_contracts(self):
        from scripts import audit_tier1
        self.assertEqual(audit_tier1.audit()["parsed"],8)
