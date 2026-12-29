"""Build a local, read-only ledger of claim use. Excludes fetched article text."""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit
from review import inventory, ROLES

LABELS={"pooled":"Data pooled","repeated":"Finding repeated","method":"Method cited",
        "removed":"Data removed","excluded":"Data excluded","corrected":"Corrected version",
        "background":"Background","critique":"Critique or notice","unclear":"Unresolved"}

def prepare(g,notes):
    links={(e["from"],e["to"]) for e in g["edges"]}
    roots=set(g["roots"]); indexed={}
    for item in notes:
        if "stage" in item or "model" in item or "passages" in item:
            raise ValueError("Keep raw predictions and excerpts outside the notes file.")
        a,b=item["from"],item["to"]
        if (a,b) not in links or (a,b) in indexed:
            raise ValueError("Unmatched or duplicate link: "+a+" -> "+b)
        if item["role"] not in ROLES or not all(item[x].strip() for x in ("note","locator","source")):
            raise ValueError("Missing role or evidence for "+b)
        u=urlsplit(item["source"])
        if u.scheme!="https" or not u.hostname: raise ValueError("Expected an HTTPS evidence URL")
        indexed[a,b]={k:item[k] for k in ("role","note","locator","source")}
    rows=inventory(g)
    for row in rows:
        b=row["key"]
        row["notes"]=[dict(parent=a,**indexed[a,b]) for a in row["cited"] if (a,b) in indexed]
        roles=[x["role"] for x in row["notes"] if row["step"]!=1 or x["parent"] in roots]
        row["role"]=roles[0] if len(set(roles))==1 else ("mixed" if roles else "pending")
    meta={k:{a:v[a] for a in ["title","doi","pubYear","journalTitle","id","source","url","isOpenAccess","pmcid","pmid","pubType","firstPublicationDate"] if a in v}
          for k,v in g["nodes"].items()}
    for k in roots:
        case=g["nodes"][k].get("case",{})
        if case.get("state"):
            meta[k]["state"]=case["state"]
            meta[k]["status_link"]=case.get("source","")
    snapshot={key:g[key] for key in ("asof","depth","limit","budget","roots","checks","notices","warnings") if key in g}
    snapshot["edges"]=[{"from":e["from"],"to":e["to"],"via":e.get("via",[])} for e in g["edges"]]
    return dict(snapshot=snapshot,roots=g["roots"],asof=g["asof"],nodes=meta,rows=rows,links=len(links),
                labels={**LABELS,"pending":"Unassessed","mixed":"Multiple uses"},warnings=g.get("warnings",[]))

def build(g,notes):
    obj=prepare(g,notes)
    desc=Counter(r["role"] for r in obj["rows"] if r["step"]==1)
    brief="".join("<li>"+escape(obj["labels"][a])+" · "+str(b)+"</li>" for a,b in desc.most_common())
    direct=[]
    for row in obj["rows"]:
        if row["step"]!=1:continue
        direct.append("<h3>"+escape(row["title"])+"</h3>")
        for note in row["notes"]:
            direct.append("<p>"+escape(note["note"])+" <a href=\""+escape(note["source"])+"\">"+
                          escape(note["locator"])+"</a></p>")
    data=json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    return (Path(__file__).with_name("ledger.template").read_text(encoding="utf8")
            .replace("@@FALLBACK@@","<ul>"+brief+"</ul>"+"".join(direct))
            .replace("@@DATA@@",data))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("snapshot",type=Path)
    ap.add_argument("notes",type=Path)
    ap.add_argument("--out",type=Path,default=Path("run/ledger.html"))
    args=ap.parse_args()
    read=lambda p:json.loads(p.read_text(encoding="utf8"))
    page=build(read(args.snapshot),read(args.notes))
    args.out.parent.mkdir(exist_ok=True,parents=True)
    args.out.write_text(page,encoding="utf8")
    print(args.out)
