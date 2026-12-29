"""Generate a local report with an offline text alternative."""
from html import escape
from pathlib import Path
import json

def alternative(g):
    nodes=g['nodes']
    lines=['<p>Open in a browser with JavaScript to search the full index. This text view shows the checked links.</p>']
    for k in g['roots']:
        root=nodes[k]
        case=root.get('case',{})
        lines.append('<article class="row"><h2>'+escape(case.get('name',root['title']))+'</h2><p>'+escape(case.get('issue',''))+'</p>')
        selected={k}
        for level in range(g['depth']):
            nxt=set()
            for entry in g['edges']:
                if entry['from'] not in selected or 'review' not in entry: continue
                r=entry['review']
                url=r['source']
                extra=('<a href="'+escape(url)+'">'+escape(r['locator'])+'</a>') if url.startswith('https://') else ''
                lines.append('<p><strong>'+escape(r['use'])+' · '+escape(nodes[entry['to']]['title'])+'</strong><br>'+escape(r["note"])+' '+extra+'</p>')
                nxt.add(entry['to'])
            selected=nxt
        lines.append('</article>')
    return ''.join(lines)

def build(graph):
    payload=json.dumps(graph,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    return Path(__file__).with_name("report.template").read_text(encoding="utf8").replace("@@STATIC@@",alternative(graph)).replace("@@PAYLOAD@@",payload)
