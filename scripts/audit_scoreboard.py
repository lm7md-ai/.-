#!/usr/bin/env python3
"""Derive scores from append-only audit log; reject unrecognized scored events."""
import argparse
import datetime as dt
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOTS = [f"NABD-task-{i:02d}" for i in (0,10,20,30,40)]
FIELDS = ("score","critical_found","minor_found","critical_caused","minor_caused","repeat_offenses","clean_runs","false_flags")
MARKER = "<!-- NABD-AUDIT-EVENT "
BASELINE = "2026-11-29T10:59:09Z"

def check(ok, message):
    if not ok:
        raise ValueError(message)

def stamp(value):
    check(isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", value), "UTC timestamp required")
    dt.datetime.fromisoformat(value.replace("Z","+00:00"))
    return value

def read_events(log):
    # Legacy Markdown predates structured events. Parse exactly its three known
    # event sections, without using the mutable scoreboard as a score baseline.
    sections = re.split(r"^## ", log, flags=re.M)[1:]
    events = []
    for section in sections:
        heading = section.splitlines()[0]
        lines = [line for line in section.splitlines() if line.startswith(MARKER)]
        if lines:
            for line in lines:
                check(line.endswith(" -->"), "unterminated audit event")
                events.append(json.loads(line[len(MARKER):-4]))
            continue
        if heading == "Initialization — 2026-11-29T10:59:09Z":
            check("- event: `INITIALIZATION`" in section, "legacy initialization missing")
            events.append({"event_id":"bootstrap-20261129T105909Z","event":"INITIALIZATION","utc":BASELINE})
        elif heading == "manual-20261129T110442Z-NABD-task-00 — 2026-11-29T11:07:54Z":
            check("- event: `INCOMPLETE_AUDIT`" in section, "legacy run missing")
            events.append({"event_id":"manual-20261129T110442Z-NABD-task-00","event":"RUN","task":"NABD-task-00","utc":"2026-11-29T11:07:54Z","status":"INCOMPLETE_AUDIT"})
        elif heading == "manual-20261129T112444Z-NABD-task-10 — 2026-11-29T11:26:46Z":
            for line in ("- event_id: `clean-134-task00`","- event: `CLEAN_RUN`","- discovering_model: NABD-task-10","- audited_model: NABD-task-00","- audited_cycle: manual-20261129T110442Z-NABD-task-00"):
                check(line in section, "legacy clean evidence missing")
            events.append({"event_id":"clean-134-task00","event":"CLEAN_RUN","discovering_model":"NABD-task-10","audited_model":"NABD-task-00","audited_cycle":"manual-20261129T110442Z-NABD-task-00","utc":"2026-11-29T11:26:46Z","tier1_complete":True,"tier2_complete":True,"evidence":section})
            events.append({"event_id":"manual-20261129T112444Z-NABD-task-10","event":"RUN","task":"NABD-task-10","utc":"2026-11-29T11:26:46Z","status":"EDITORIAL_CANDIDATE"})
        else:
            raise ValueError("unrecognized audit section: "+heading)
    check(events and events[0]["event"] == "INITIALIZATION", "initialization missing")
    return events

def derive(events):
    check(bool(events) and events[0]["event"]=="INITIALIZATION", "initialization must be first")
    models = {name: dict.fromkeys(FIELDS,0) | {"last_run":BASELINE} for name in SLOTS}
    ids, defects, issues, disputes, resolved, clean, overturned = set(),set(),{}, {},set(),set(),set()
    last = BASELINE
    def model(name):
        check(isinstance(name,str) and name.strip() and name != "unknown", "attribution required")
        return models.setdefault(name, dict.fromkeys(FIELDS,0) | {"last_run":BASELINE})
    for e in events:
        ident, kind, utc = e["event_id"],e["event"],stamp(e["utc"])
        check(isinstance(ident,str) and ident and ident not in ids,"duplicate or missing event ID")
        ids.add(ident)
        last = max(last,utc)
        if kind == "INITIALIZATION":
            check(len(ids)==1,"reinitialization forbidden")
        elif kind == "RUN":
            m=model(e["task"]); m["last_run"]=max(m["last_run"],utc)
            check(bool(e.get("status")),"run status required")
        elif kind == "ISSUE":
            a,b=e["discovering_model"],e["offending_model"]
            check(a!=b,"self-award forbidden")
            check(e.get("severity") in ("CRITICAL","MINOR"),"invalid severity")
            check(e.get("status")=="verified_fixed" and all(e.get(k) for k in ("cycle_id","defect_type","affected_files_or_items","evidence_before","fix_after","root_cause_id")), "unverified issue")
            root=e["root_cause_id"]
            check(root not in defects,"duplicate root cause / anti-splitting")
            defects.add(root)
            repeat=any(old["offending_model"]==b and old["defect_type"]==e["defect_type"] and k not in overturned for k,(old,_) in issues.items())
            check(type(e.get("is_repeat_offense")) is bool and e["is_repeat_offense"]==repeat,"incorrect repeat flag")
            sev=e["severity"].lower(); points=2 if sev=="critical" else 1
            deltas=((a,"score",points),(b,"score",-points*(2 if repeat else 1)),(a,sev+"_found",1),(b,sev+"_caused",1),(b,"repeat_offenses",int(repeat)))
            for who,key,value in deltas: model(who)[key]+=value
            issues[ident]=(e,deltas)
        elif kind=="CLEAN_RUN":
            a,b=e["discovering_model"],e["audited_model"]; cycle=e["audited_cycle"]
            check(a!=b and cycle and cycle not in clean,"duplicate or self clean award")
            check(e.get("tier1_complete") is True and e.get("tier2_complete") is True and e.get("evidence"),"incomplete clean audit")
            model(a); model(b)["score"]+=1; model(b)["clean_runs"]+=1; clean.add(cycle)
        elif kind=="DISPUTE":
            issue=e["issue_id"]
            check(issue in issues and issue not in overturned and e.get("counter_evidence"),"invalid dispute")
            model(e["claimant"]); disputes[ident]=e
        elif kind=="DISPUTE_RESOLUTION":
            dispute=e["dispute_id"]
            check(dispute in disputes and dispute not in resolved,"unknown or resolved dispute")
            d=disputes[dispute]; issue=d["issue_id"]; old,deltas=issues[issue]
            reviewer=e["reviewer"]
            check(reviewer not in (old["discovering_model"],old["offending_model"],d["claimant"]) and e.get("reason"),"independent resolution evidence required")
            model(reviewer)
            outcome=e["outcome"]
            check(outcome in ("upheld","rejected","unresolved"),"invalid resolution")
            if outcome=="unresolved": continue
            resolved.add(dispute)
            if outcome=="upheld":
                check(issue not in overturned,"double reversal")
                overturned.add(issue)
                for who,key,value in deltas: model(who)[key]-=value
                model(old["discovering_model"])["score"]-=1
                model(old["discovering_model"])["false_flags"]+=1
        elif kind in ("PENDING","STYLE","INCOMPLETE_AUDIT"):
            check(bool(e.get("evidence")),"evidence required")
        else:
            raise ValueError("unsupported event "+kind)
    return {"last_updated":last,"models":models}

def markdown(scores, existing, events):
    # Preserve the entire prior run-history section byte-for-byte.
    separator="## Append-only run history\n"
    check(separator in existing,"missing Markdown history")
    history=existing.split(separator,1)[1]
    if not history.endswith("\n"):
        history+="\n"
    prefix="# NABD model performance & audit statistics\n\nLast updated (UTC): "+scores["last_updated"]+"\n\nStable labels are task slots, not necessarily separate LLMs. Initial timestamps are baseline values.\n\n"
    prefix+="| Model/task | Score | Critical found | Minor found | Critical caused | Minor caused | Repeat offenses | Clean runs | False flags | Last run (UTC) |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---|\n"
    for name,m in sorted(scores["models"].items()):
        prefix+="| "+" | ".join([name]+[str(m[k]) for k in FIELDS]+[m["last_run"]])+" |\n"
    for e in events:
        if e["event"]=="INITIALIZATION" or e["event_id"] in history: continue
        if e["event_id"]=="clean-134-task00": continue # represented in legacy row
        label=e.get("task",e.get("discovering_model",e.get("reviewer",e.get("claimant","—"))))
        values=[e["utc"],e["event_id"],label,e.get("status",e["event"]),"Derived from log","See audit_issues_log.md"]
        history+="| "+" | ".join(str(v).replace("|","/").replace("\n"," ") for v in values)+" |\n"
    return prefix+"\n"+separator+history

def check_history(base, root=ROOT):
    check(re.fullmatch(r"[0-9a-f]{40}", base) is not None, "pinned base SHA required")
    def previous(path):
        return subprocess.check_output(["git","show",base+":"+path],cwd=root).decode("utf-8")
    log="audit_issues_log.md"
    check((root/log).read_text(encoding="utf-8").startswith(previous(log)), "audit log must be append-only")
    md="models_scoreboard.md"
    sep="## Append-only run history\n"
    prior=previous(md).split(sep,1)[1]
    current=(root/md).read_text(encoding="utf-8").split(sep,1)[1]
    check(current.startswith(prior), "scoreboard run history must be append-only")
    old=json.loads(previous("models_scoreboard.json"))
    new=json.loads((root/"models_scoreboard.json").read_text(encoding="utf-8"))
    check(set(old["models"]) <= set(new["models"]), "previous model missing from scoreboard")

def main():
    p=argparse.ArgumentParser(description=__doc__); mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check",action="store_true"); mode.add_argument("--write",action="store_true")
    p.add_argument("--base-sha", help="verify append-only history against pinned Git base")
    args=p.parse_args()
    if args.base_sha: check_history(args.base_sha)
    events=read_events((ROOT/"audit_issues_log.md").read_text(encoding="utf-8"))
    result=derive(events); jp=ROOT/"models_scoreboard.json"; mp=ROOT/"models_scoreboard.md"
    if args.check:
        check(json.loads(jp.read_text(encoding="utf-8"))==result,"scoreboard differs from log")
        md=mp.read_text(encoding="utf-8")
        for name,m in result["models"].items():
            row="| "+" | ".join([name]+[str(m[k]) for k in FIELDS]+[m["last_run"]])
            check(any(line.startswith(row+" |") or line.startswith(row+" (baseline) |") for line in md.splitlines()), "Markdown scoreboard differs: "+name)
        for event in events:
            if event["event_id"] != "clean-134-task00":
                check(event["event_id"] in md, "missing Markdown history event "+event["event_id"])
        print("Scoreboard JSON and Markdown match immutable event history")
    else:
        text=markdown(result,mp.read_text(encoding="utf-8"),events)
        for path,content in ((jp,json.dumps(result,ensure_ascii=False,indent=2)+"\n"),(mp,text)):
            temp=path.with_suffix(path.suffix+".tmp"); temp.write_text(content,encoding="utf-8"); temp.replace(path)

if __name__=="__main__":
    try: main()
    except (ValueError, KeyError, TypeError, OSError) as exc: raise SystemExit(f"FAILED_VALIDATION: {exc}")
