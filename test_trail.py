import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlsplit,parse_qs
import trail

def example(i):
    return {"id":str(i), "pmid":str(i), "source":"MED","doi":"10.6789/"+str(i),"title":"Demo "+str(i)}

def fetch(url):
    if 'api.crossref.org/' in url: return '{"message":{"updated-by":[{"type":"correction","DOI":"10.6789/8"}]}}'
    params=parse_qs(urlsplit(url).query)
    q=params["query"][0]
    if q.startswith('DOI:'): group=[1]
    else: group={"CITES:1_med":[2,3],"CITES:2_med":[4,3],"CITES:3_med":[4,1],"CITES:4_med":[]}[q]
    return json.dumps({"hitCount":len(group),"resultList":{"result":[example(n) for n in group]}})

class TrailTests(unittest.TestCase):
    def test_diamond_and_cycle(self):
        g=trail.collect(["https://doi.org/10.6789/1","10.6789/1"],{},depth=4,fetch=fetch)
        self.assertEqual(len(g["roots"]),1)
        self.assertEqual(len(g["nodes"]),4)
        self.assertEqual(len(g["checks"]),4)
        self.assertEqual(len(g["edges"]),6)
        self.assertEqual(trail.distances(g,g["roots"][0])["10.6789/4"],2)
        self.assertEqual(g["notices"]["10.6789/1"][0]["type"],"correction")

    def test_xml_uses_open_flag_and_matches_source(self):
        xml=b'<article><body><p>Using the data from <xref rid="src">1</xref>.</p></body><back><ref id="src"><pub-id pub-id-type="doi">10.6789/1</pub-id></ref></back></article>'
        seen=[]
        def flagged(url):
            if url.endswith("/fullTextXML"):
                seen.append(url)
                return xml
            obj=json.loads(fetch(url))
            for row in obj.get("resultList",{}).get("result",[]):
                row.update(pmcid="PMC"+row["id"],isOpenAccess="Y" if row["id"]=="2" else "N")
            return json.dumps(obj)
        g=trail.collect(["10.6789/1"],{},depth=1,excerpts=3,fetch=flagged)
        self.assertEqual(seen,[trail.BASE+"PMC2/fullTextXML"])
        self.assertEqual(g["edges"][0]["excerpts"],["Using the data from 1."])
        self.assertNotIn("excerpts",g["edges"][1])

    def test_pages(self):
        def page(url):
            n=1 if parse_qs(urlsplit(url).query)["cursorMark"]==["*"] else 2
            return json.dumps(dict(hitCount=2,resultList=dict(result=[n]),nextCursorMark="next"))
        self.assertEqual(trail.search("text",2,page),([1,2],2))

    def test_partial(self):
        g=trail.collect(["10.6789/1"],{},budget=1,limit=1,fetch=fetch)
        self.assertEqual(len(g["warnings"]),2)
        self.assertEqual(g["skipped"],1)

    def test_review_and_changes(self):
        g=trail.collect(["10.6789/1"],{"links":[{"from":"10.6789/1","to":"10.6789/2"}]},fetch=fetch)
        self.assertEqual(len(g["edges"][0]["via"]),2)
        self.assertNotIn("review",g["edges"][1])
        old={**g,"edges":g["edges"][:-1],"notices":{}}
        self.assertEqual(len(trail.diff(g,old)["new_links"]),1)
        self.assertEqual(len(trail.diff(g,old)["changed_notices"]),1)

    def test_offline_render_and_escape(self):
        g=trail.collect(["10.6789/1"],{},depth=1,fetch=fetch)
        g["nodes"]["10.6789/1"]["title"]='</script><script>bad()'
        with TemporaryDirectory() as folder:
            trail.write(g,folder)
            self.assertNotIn("<script>bad()",Path(folder,"report.html").read_text(encoding="utf8"))
            self.assertEqual(trail.read(Path(folder,"snapshot.json")),g)

    def test_failure_is_visible(self):
        def failed(url): raise OSError('test timeout')
        g=trail.collect(["10.6789/1"],{},fetch=failed)
        self.assertIn("lookup failed",g["warnings"][0])
        self.assertEqual(g["edges"],[])

if __name__=="__main__":unittest.main()
