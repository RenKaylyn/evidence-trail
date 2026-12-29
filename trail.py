"""Follow citations forward and compare snapshots. Python 3.10+, standard library."""
import argparse
import csv
import datetime as dt
import json
import re
import time
from collections import deque
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import context

BASE = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
HERE = Path(__file__).resolve().parent
DOI = r'10\.\d{4,9}/[^\s"<>]+'
FIELDS = ("source", "id", "pmid", "pmcid", "doi", "title", "journalTitle", "pubYear", "pubType", "firstPublicationDate", "isOpenAccess")

def normalize(s):
    s = re.sub(r'^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)', '', s.strip(), flags=re.I).lower()
    if not re.fullmatch(DOI,s):
        raise ValueError("Expected a DOI or DOI link.")
    return s

def key(paper):
    return paper.get("key") or paper.get("doi","").lower() or (paper["source"]+":"+paper["id"]).lower()

def get(url):
    for attempt in range(3):
        time.sleep(0.36)
        try:
            with urlopen(Request(url,headers={"User-Agent":"EvidenceTrail/0.2 (research citation tracker)"}),timeout=28) as f:
                out=f.read(16000001)
                if len(out)>16000000:
                    raise ValueError("Response above 16 MB limit")
                return out
        except (OSError,HTTPError) as exc:
            code=getattr(exc,"code",None)
            if attempt==2 or code in (400,401,403,404): raise
            wait=exc.headers.get("Retry-After","") if code else ""
            if wait.isdigit() and int(wait)>60: raise
            time.sleep(int(wait) if wait.isdigit() else 2**(attempt+1))

def search(q,limit,fetch=get):
    result=[]; cursor="*"; seen=set()
    while cursor and cursor not in seen:
        seen.add(cursor)
        params=dict(query=q,format="json",pageSize=min(1000,limit),resultType="lite",cursorMark=cursor)
        reply=json.loads(fetch(BASE+"search?"+urlencode(params)))
        total=int(reply["hitCount"])
        batch=reply.get("resultList",{}).get("result",[])
        result.extend(batch)
        if len(result)>=min(total,limit) or not batch: break
        cursor=reply.get("nextCursorMark")
    return result[:limit],total

def crossref(doi,fetch=get):
    raw=json.loads(fetch("https://api.crossref.org/works/"+quote(doi,safe="/")))
    return [{"doi":v.get("DOI","").lower(),"type":v.get("type","unknown"),
             "date":v.get("updated",{}).get("date-time","")[:10],"source":v.get("source","")}
            for v in raw["message"].get("updated-by") or []]

def review_index(cases):
    return {(e["from"],e["to"]): e for e in cases.get("links",[])}

def collect(seeds, cases, depth=2, limit=1000, budget=70, excerpts=0, fetch=get):
    """One edge points from the cited work to the citing document. Never cascade a finding."""
    graph=dict(asof=dt.date.today().isoformat(),depth=depth,limit=limit,budget=budget,
               roots=[],nodes={},edges=[],checks={},warnings=[],notices={})
    nodes=graph["nodes"]; warnings=graph["warnings"]; reviewed=review_index(cases)
    guides=cases.get("roots",{})
    queue=deque(); found={}; expanded=set()
    def add(p):
        k=key(p)
        if k not in nodes:
            nodes[k]={f:p[f] for f in FIELDS if p.get(f)}
            if p.get("url"): nodes[k]["url"]=p["url"]
        return k
    def resolve(doi):
        if doi in nodes: return doi
        if doi in cases.get("documents",{}): return add(cases["documents"][doi])
        rows,_=search('DOI:"'+normalize(doi)+'"',1000,fetch)
        matches=[r for r in rows if r.get("doi","").lower()==doi]
        if not matches: raise ValueError("No exact DOI in Europe PMC: "+doi)
        return add(min(matches,key=lambda r:r.get("source")!="MED"))
    def edge(a,b,kind):
        if a==b: return
        item=found.setdefault((a,b),{"from":a,"to":b,"via":[]})
        if kind not in item["via"]: item["via"].append(kind)
        if (a,b) in reviewed:
            item["review"]=reviewed[a,b]
    exceptions=(OSError,ValueError,KeyError,TypeError)
    for doi in dict.fromkeys(normalize(s) for s in seeds):
        try: resolve(doi)
        except exceptions as e:
            warnings.append(f"{doi} • Europe PMC lookup failed ({e})")
            add(dict(doi=doi,title=doi))
        graph["roots"].append(doi)
        if doi in guides: nodes[doi]["case"]=guides[doi]
        queue.append((doi,0))
    while queue:
        a,level=queue.popleft()
        if level>=depth or a in expanded: continue
        expanded.add(a); src=nodes[a]
        if "source" in src:
            if len(graph['checks'])>=budget:
                graph["skipped"]=graph.get("skipped",0)+1
            else:
                q="CITES:"+src["id"]+"_"+src["source"].lower()
                chk={"query":q};graph["checks"][a]=chk
                try:
                    rows,total=search(q,limit,fetch)
                    chk.update(total=total,returned=len(rows))
                    if len(rows)<total:
                        warnings.append(f"{a} • retrieved {len(rows)} of {total} indexed records")
                    for paper in rows:
                        b=add(paper);edge(a,b,"Europe PMC")
                        if level+1<depth: queue.append((b,level+1))
                except exceptions as e:
                    chk["failed"]=True; warnings.append(f"{a} • citation scan incomplete ({e})")
        for x,y in reviewed:
            if x!=a:continue
            try: b=resolve(y)
            except exceptions as e:
                warnings.append(f"{y} • could not add reviewed link ({e})")
                continue
            edge(a,b,"Source check")
            if level+1<depth: queue.append((b,level+1))
    if graph.get("skipped"): warnings.append(f"Expansion budget skipped {graph['skipped']} records.")
    graph["edges"]=list(found.values())
    for a in dict.fromkeys(graph['roots']+[e["from"] for e in found.values() if "review" in e]):
        if nodes[a].get("doi"):
            try: graph["notices"][a]=crossref(a,fetch)
            except exceptions as e: warnings.append(f"{a} • notice check unavailable ({e})")
    if excerpts:
        seen={}
        for e in sorted(graph["edges"],key=lambda e:("review" not in e,e["from"] not in graph["roots"])):
            p=nodes[e["from"]]; pmc=nodes[e["to"]].get("pmcid","")
            if nodes[e["to"]].get("isOpenAccess")!="Y" or not re.fullmatch("PMC[0-9]+",pmc): continue
            if pmc not in seen:
                if len(seen)>=excerpts: continue
                try: seen[pmc]=fetch(BASE+pmc+"/fullTextXML")
                except exceptions: seen[pmc]=b""
            if seen[pmc]:
                passages=context.extract(seen[pmc],doi=p.get('doi',''),pmid=p.get('pmid',''))
                if passages: e["excerpts"]=passages
        graph["xml_attempts"]=len(seen)
    return graph

def distances(g,root):
    links={}
    for e in g["edges"]: links.setdefault(e["from"],[]).append(e["to"])
    levels={root:0}; q=deque([root])
    while q:
        a=q.popleft()
        if levels[a]>=g["depth"]:continue
        for b in links.get(a,[]):
            if b not in levels:
                levels[b]=levels[a]+1;q.append(b)
    return levels

def diff(g,old):
    if set(g["roots"])!=set(old["roots"]): raise ValueError("Use the same starting DOIs for comparison.")
    prev={(e['from'],e['to']) for e in old['edges']}
    return dict(since=old['asof'],
                new_links=[[e['from'],e['to']] for e in g['edges'] if (e['from'],e['to']) not in prev],
                changed_notices=[a for a,v in g['notices'].items() if v!=old['notices'].get(a)],
                different_limits=any(old.get(k)!=g.get(k) for k in ('depth','limit','budget')))

def read(file):
    return json.loads(Path(file).read_text(encoding="utf8"))

def write(g,out):
    import report
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/"snapshot.json").write_text(json.dumps(g,ensure_ascii=False),encoding='utf8')
    with (out/"citations.csv").open('w',newline='',encoding="utf-8-sig") as f:
        w=csv.writer(f)
        w.writerow(["Cited","Citing","Citing title","Year","Found via","Use","Review note","Evidence URL"])
        for e in g['edges']:
            r=e.get("review",{}); p=g['nodes'][e['to']]
            cells=[e['from'], e['to'], p['title'], p.get('pubYear',''), ' + '.join(e['via']),
                   r.get("use","Unreviewed"),r.get("note",""),r.get('source','')]
            w.writerow(["'"+str(v) if str(v).lstrip().startswith(('=','+','-','@')) else v for v in cells])
    (out/"report.html").write_text(report.build(g),encoding='utf8')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dois",nargs="*",help="One or more starting DOIs or use roots in --cases")
    ap.add_argument("--cases",type=Path,default=None,help="JSON source annotations and extra links")
    ap.add_argument("--depth",type=int,default=2,choices=range(1,6))
    ap.add_argument("--limit",type=int,default=2000,help="Max indexed hits per source")
    ap.add_argument("--budget",type=int,default=70,help="Max distinct sources to expand")
    ap.add_argument("--excerpts",type=int,default=0,help="Max full-text requests for local inspection")
    ap.add_argument("--previous",type=Path,help="Compare to an earlier snapshot.json")
    ap.add_argument("--offline",type=Path,help="Render a stored snapshot with no network")
    ap.add_argument("--out",type=Path,default=Path("run"))
    args=ap.parse_args()
    if min(args.limit,args.budget)<1 or args.excerpts<0: ap.error("Invalid limits")
    if args.offline:
        if args.dois: ap.error("Offline mode uses the snapshot's DOI list")
        g=read(args.offline)
    else:
        c=read(args.cases) if args.cases else {"roots":{}}
        if not args.dois and not c.get("roots"):ap.error("Supply a DOI, --cases with roots, or --offline.")
        g=collect(args.dois or list(c["roots"]),c,args.depth,args.limit,args.budget,args.excerpts)
    if args.previous: g['changes']=diff(g,read(args.previous))
    write(g,args.out)
    print(len(g["nodes"]),"documents and",len(g["edges"]),"links.",args.out/"report.html")
    if g["warnings"]: print("Coverage warnings:",*g["warnings"],sep="\n")
    if "changes" in g: print(len(g["changes"]["new_links"]),"new links in snapshot.",len(g["changes"]["changed_notices"]),"notice lists changed.")

if __name__=="__main__": main()
