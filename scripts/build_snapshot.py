#!/usr/bin/env python3
"""Build and verify deployment-only snapshot manifest and exact active editorial shards."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
NAMES=("feed","editorial","editorial-index","library","opportunities","research","seen","status","media")
def digest(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
def read(path):return json.loads(path.read_text(encoding="utf-8"))
def expected(site):
    data=site/"data"
    # shell.json is the build-time source for the header/footer (consumed by
    # build_shell.py), not a client snapshot, so it is excluded from the check.
    assert {p.stem for p in data.glob("*.json")}-{"shell"}==set(NAMES),"unknown dataset"
    versions={name:digest((data/(name+".json")).read_bytes()) for name in NAMES}
    feed=read(data/"feed.json")["items"]
    editorial=read(data/"editorial.json")["items"]
    index=read(data/"editorial-index.json")["items"]
    shards={}
    for row in feed:
        ident=row["id"]
        e=editorial.get(ident)
        if e and e["url"]==row["url"]:
            assert ident in index and index[ident]["url"]==e["url"],"index mismatch"
            raw=encode({"version":1,"id":ident,"entry":e})
            shards[ident]=(digest(raw),raw)
    assert set(shards)==set(index),"index contains unmatched records"
    body={"version":1,"files":versions,"details":{k:v[0] for k,v in shards.items()}}
    manifest={**body,"snapshot":digest(encode(body))}
    return manifest,shards
def build(site):
    manifest,shards=expected(site)
    folder=site/"editorial-details"
    if folder.exists():shutil.rmtree(folder)
    folder.mkdir(parents=True)
    for key,raw in shards.values():(folder/(key+".json")).write_bytes(raw)
    (site/"snapshot.json").write_bytes(encode(manifest))
    verify(site)
def verify(site):
    manifest,shards=expected(site)
    assert read(site/"snapshot.json")==manifest,"snapshot manifest mismatch"
    folder=site/"editorial-details"
    assert {p.name for p in folder.iterdir()}=={key+".json" for key,_ in shards.values()},"detail inventory mismatch"
    for key,raw in shards.values():
        assert (folder/(key+".json")).read_bytes()==raw,"detail shard mismatch"
    print(json.dumps({"snapshot":manifest["snapshot"],"datasets":len(NAMES),"details":len(shards),"detail_bytes":sum(len(r) for _,r in shards.values()),"full_editorial_bytes":(site/"data/editorial.json").stat().st_size,"manifest_bytes":(site/"snapshot.json").stat().st_size}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--verify",action="store_true");p.add_argument("--site",type=Path,default=ROOT/"site")
    a=p.parse_args();(verify if a.verify else build)(a.site)
