"""Offline evaluator for the explicitly supported JSON Schema 2020-12 keyword subset.
Unknown schema keywords fail closed; semantic validators still enforce date, URL,
identity, content and cross-dataset constraints.
"""
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
KEYWORDS={"$schema","$id","title","description","type","properties","required","additionalProperties","items","anyOf","enum","const","minLength","pattern","minItems","maxItems","uniqueItems"}
TYPES={"object":dict,"array":list,"string":str,"number":(int,float),"integer":int,"boolean":bool,"null":type(None)}
def validate(value, schema, path="$"):
    def need(ok,msg):
        if not ok: raise ValueError(f"{path}: {msg}")
    need(not set(schema)-KEYWORDS,"unsupported schema keyword")
    if "anyOf" in schema:
        for option in schema["anyOf"]:
            try: validate(value,option,path); break
            except ValueError: pass
        else: raise ValueError(f"{path}: no matching schema variant")
    if "type" in schema:
        t=schema["type"]
        need(isinstance(value,TYPES[t]) and not (t in ("integer","number") and isinstance(value,bool)),f"expected {t}")
    if "const" in schema: need(type(value)==type(schema["const"]) and value==schema["const"],"wrong constant")
    if "enum" in schema: need(value in schema["enum"],"unknown enum value")
    if isinstance(value,str):
        need(len(value)>=schema.get("minLength",0),"short string")
        if "pattern" in schema: need(re.search(schema["pattern"],value) is not None,"pattern mismatch")
    if isinstance(value,list):
        need(schema.get("minItems",0)<=len(value)<=schema.get("maxItems",len(value)),"array length")
        if schema.get("uniqueItems"): need(len({json.dumps(v,sort_keys=True) for v in value})==len(value),"duplicate array item")
        if "items" in schema:
            for i,v in enumerate(value): validate(v,schema["items"],f"{path}/{i}")
    if isinstance(value,dict):
        need(set(schema.get("required",[]))<=value.keys(),"missing required field")
        props=schema.get("properties",{})
        for k,v in value.items():
            if k in props: validate(v,props[k],f"{path}/{k}")
            else:
                extra=schema.get("additionalProperties",True)
                need(extra is not False,f"unknown property {k}")
                if isinstance(extra,dict): validate(v,extra,f"{path}/{k}")
    return value

def contract(name,value,root=ROOT):
    schema=json.loads((root/"schemas/v1"/(name+".schema.json")).read_text(encoding="utf-8"))
    return validate(value,schema,name)
