"""Production-only Chromium diagnostic. Never substitute local fixtures for the public URL."""
import json
import hashlib
import time
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE="https://lm7md-ai.github.io/.-/"
OUT=Path(os.getenv("NABD_AUDIT_DIR","/tmp/nabd-public-audit"))
OUT.mkdir(parents=True,exist_ok=True)
def run():
    report={"url":BASE,"checks":[],"pageErrors":[]}
    expected_path=os.getenv("NABD_EXPECT_SNAPSHOT")
    expected=json.loads(Path(expected_path).read_text()) if expected_path else None
    report["expectedSnapshot"]=expected["snapshot"] if expected else None
    def check(name,fn):
        try:
            result=fn()
            report["checks"].append({"name":name,"ok":True,"detail":result})
        except Exception as exc:
            report["checks"].append({"name":name,"ok":False,"detail":str(exc)[:800]})
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True,args=["--no-sandbox"])
        if expected:
            request=p.request.new_context()
            def live_snapshot():
                for _ in range(6):
                    try:
                        response=request.get(BASE+"snapshot.json",headers={"Cache-Control":"no-cache"},timeout=20000)
                        if response.ok and response.json()==expected:break
                    except Exception:pass
                    time.sleep(5)
                else:raise RuntimeError("Public snapshot does not match the generated deployment")
                for name,key in expected["files"].items():
                    r=request.get(BASE+"data/"+name+".json",headers={"Cache-Control":"no-cache"},timeout=20000)
                    assert r.ok and hashlib.sha256(r.body()).hexdigest()==key, "Public dataset mismatch: "+name
                return {"snapshot":expected["snapshot"],"datasets":len(expected["files"])}
            check("exact-public-snapshot-and-datasets",live_snapshot)
            request.dispose()
        for width,height in [(1440,1000),(390,844),(320,800)]:
            context=browser.new_context(viewport={"width":width,"height":height},locale="ar-SA",reduced_motion="reduce",bypass_csp=True)
            page=context.new_page()
            page.on("pageerror",lambda e:report["pageErrors"].append(str(e)))
            for section,selector in [("home",".article-card"),("opportunities",".card")]:
                name=f"{section}-{width}"
                def visit():
                    response=page.goto(BASE+("opportunities/" if section=="opportunities" else ""),wait_until="domcontentloaded",timeout=30000)
                    assert response and response.ok, "HTTP failure"
                    expect(page.locator(selector).first).to_be_visible(timeout=20000)
                    assert page.evaluate("getComputedStyle(document.documentElement).direction")=="rtl","RTL missing"
                    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),"horizontal overflow"
                    page.screenshot(path=str(OUT/(name+".png")),animations="disabled")
                    return {"http":response.status,"cards":page.locator(selector).count(),"width":width,
                            "images":page.locator("img").count(),"loadedImages":page.locator("img").evaluate_all("xs=>xs.filter(x=>x.complete&&x.naturalWidth>0).length")}
                check(name,visit)
                if not report["checks"][-1]["ok"]:continue
                def search():
                    q=page.locator("#searchInput" if section=="home" else "#query")
                    q.fill("zzzz-no-such-nabd-result-83904")
                    expect(page.locator(selector)).to_have_count(0)
                    page.locator("#resetFilters" if section=="home" else "#reset").click()
                    expect(page.locator(selector).first).to_be_visible()
                check(name+"-search-reset",search)
                def a11y():
                    axe=os.getenv("NABD_AXE")
                    if not axe:raise RuntimeError("axe runtime missing")
                    page.add_script_tag(path=axe)
                    result=page.evaluate("""async()=>{const r=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}});return {passes:r.passes.length,violations:r.violations.map(x=>({id:x.id,impact:x.impact,targets:x.nodes.map(n=>n.target)}))}}""")
                    if result["violations"]:raise AssertionError(json.dumps(result,ensure_ascii=False))
                    return result
                check(name+"-axe",a11y)
                if expected and section=="home" and width in (1440,390):
                    def details():
                        rows=page.request.get(BASE+"data/feed.json").json()["items"]
                        ids=[next(x["id"] for x in rows if x["kind"]==kind and x["id"] in expected["details"]) for kind in ("news","project")]
                        for ident in ids:
                            key=expected["details"][ident]
                            response=page.request.get(BASE+"editorial-details/"+key+".json")
                            assert response.ok and hashlib.sha256(response.body()).hexdigest()==key, "Public detail shard mismatch"
                            page.evaluate("id=>location.hash='item='+encodeURIComponent(id)",ident)
                            expect(page.locator("#detailTitle")).to_be_visible()
                            expect(page.locator(".editorial-context")).to_contain_text("مصادر الشرح")
                            page.locator("#closeDetail").click()
                        return ids
                    check(name+"-real-editorial-details",details)
            context.close()
        browser.close()
    report["accessible"]=any(x["ok"] for x in report["checks"] if x["name"]=="home-1440")
    report["allChecksPassed"]=all(x["ok"] for x in report["checks"]) and not report["pageErrors"]
    (OUT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(report,ensure_ascii=False))
    if os.getenv("NABD_REQUIRE_PUBLIC")=="1" and not report["allChecksPassed"]:raise SystemExit(1)
if __name__=="__main__":run()
