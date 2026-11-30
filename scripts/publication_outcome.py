#!/usr/bin/env python3
"""Publication attempt evidence; never equate deployment with editorial research."""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
try:
    from . import editorial_preservation as preservation
except ImportError:
    import editorial_preservation as preservation

ROOT=Path(__file__).resolve().parents[1]
FAILURES={"validation":"FAILED_VALIDATION","import":"FAILED_IMPORT","source":"FAILED_SOURCE_FETCH","deployment":"FAILED_DEPLOYMENT"}
def load(path):
    return json.loads(path.read_text(encoding="utf-8"))
def write(path,doc):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(path)
def snapshot(root):
    data=root/"site/data"
    return {"feed":{x["id"]:x for x in load(data/"feed.json")["items"]},
            "editorial":load(data/"editorial.json")["items"],
            "opportunities":{x["id"]:x for x in load(data/"opportunities.json")["items"]}}
def counts(before,after):
    result={}
    for name,rows in after.items():
        result[name+"_new"]=len(rows.keys()-before[name].keys())
        if name=="editorial":
            result[name+"_updated"]=sum(preservation.normalize_entry(k,before[name][k])!=preservation.normalize_entry(k,rows[k]) for k in rows.keys()&before[name].keys())
        elif name!="feed":
            result[name+"_updated"]=sum(before[name][k]!=rows[k] for k in rows.keys()&before[name].keys())
    return result
def classify(phase, deployed, changes, source_failed=False):
    if phase!="published":
        return FAILURES.get(phase,"FAILED_VALIDATION")
    if not deployed:
        return "FAILED_DEPLOYMENT"
    if source_failed:
        return "FAILED_SOURCE_FETCH"
    return "SUCCESS_WITH_NEW_CONTENT" if any(changes.values()) else "SUCCESS_NO_ELIGIBLE_CONTENT"
def event(doc,phase,**detail):
    doc["phase"]=phase
    doc["history"].append({"phase":phase,"utc":dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),**detail})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("command",choices=["start","attempt","phase","compare","finish"])
    p.add_argument("value",nargs="?",default="")
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--public-audit",choices=["not-run","success","failure"],default="not-run")
    a=p.parse_args()
    path=a.file
    if a.command=="start":
        doc={"version":1,"run_id":os.getenv("GITHUB_RUN_ID","local"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT","1"),"history":[],"changes":{},"source_failed":False}
        event(doc,"validation")
    else:
        doc=load(path)
        if a.command=="attempt":
            write(path.with_name("before.json"),snapshot(a.root))
            doc["base_sha"]=a.value
            doc["changes"]={}
            doc["migration_only_records"]=0
            doc["source_failed"]=False
            event(doc,"import",base_sha=a.value)
        elif a.command=="phase":
            event(doc,a.value)
        elif a.command=="compare":
            before,after=load(path.with_name("before.json")),snapshot(a.root)
            doc["changes"]=counts(before,after)
            doc["migration_only_records"]=sum(before["editorial"][k]!=after["editorial"][k] and preservation.normalize_entry(k,before["editorial"][k])==preservation.normalize_entry(k,after["editorial"][k]) for k in before["editorial"].keys()&after["editorial"].keys())
            doc["source_failed"]=a.value=="source_failed"
            event(doc,"import",changes=doc["changes"],source_failed=doc["source_failed"])
        elif a.command=="finish":
            deployed=a.value=="success"
            doc["outcome"]=classify(doc["phase"],deployed,doc["changes"],doc["source_failed"])
            doc["deployment_confirmed"]=deployed
            doc["public_rendering_verified"]=deployed and a.public_audit=="success"
            doc["public_audit"]=a.public_audit
            if deployed and a.public_audit=="failure":doc["outcome"]="FAILED_DEPLOYMENT"
            print(json.dumps(doc,ensure_ascii=False))
            summary=os.getenv("GITHUB_STEP_SUMMARY")
            if summary:
                with open(summary,"a",encoding="utf-8") as f:
                    f.write("## Publication outcome\n\n**"+doc["outcome"]+"**\n\n")
                    f.write("Changes: "+json.dumps(doc["changes"])+"\n\nDeployment action: "+str(deployed)+"; public rendering verified: "+str(doc["public_rendering_verified"])+"; editorial Tier 2 requires separate verification.\n")
            write(path,doc)
            if doc["outcome"].startswith("FAILED_"):
                raise SystemExit(1)
            return
    write(path,doc)
if __name__=="__main__":
    main()
