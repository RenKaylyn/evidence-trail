import json
import unittest
from pathlib import Path
from unittest.mock import patch
import review
import ledger

def load(k):
    return json.loads(Path(__file__).with_name("examples").joinpath(k+".json").read_text(encoding="utf8"))

class TestReliance(unittest.TestCase):
    def setUp(self):
        self.g=load("snapshot")
        self.c=load("claims")
        self.notes=load("notes")

    def test_paths_do_not_double_count(self):
        rows=review.inventory(self.g)
        self.assertEqual(len(rows),5)
        r={x["key"]:x for x in rows}
        self.assertEqual(r["report"]["cited"],["correction","pooled"])
        self.assertEqual(r["pooled"]["exclusive_second"],1)
        self.assertEqual(r["correction"]["exclusive_second"],0)

    def test_no_automatic_propagation(self):
        work=list(review.tasks(self.g,{"original":self.c["original"]}))
        self.assertEqual(len(work),3)
        self.assertNotIn("report",[t["to"] for t in work])
        self.c["pooled"][0].pop("locator")
        with self.assertRaises(ValueError): list(review.tasks(self.g,self.c))

    def test_abstention(self):
        task=next(t for t in review.tasks(self.g,self.c) if t["to"]=="missing")
        r=review.propose(task,"demo",lambda *a:self.fail("No model call expected"))
        self.assertEqual(r['stage'],'missing_context')
        self.assertEqual(r['role'],'unclear')

    def test_model_needs_actual_passage(self):
        t=next(review.tasks(self.g,self.c))
        good={"role":"pooled","reason":"Analysis","quote":t["passages"][0]}
        self.assertEqual(review.grounded(good,t["passages"])["passage"],1)
        for bad in [None,"",dict(good,quote="Invented evidence from nowhere"),
                    dict(good,role="fraud"),dict(good,status="approved"),dict(good,quote="We")]:
            self.assertEqual(review.grounded(bad,t["passages"])["role"],"unclear")

    def test_local_protocol(self):
        task=next(review.tasks(self.g,self.c))
        fake={"role":"pooled","reason":"Analysis","quote":task["passages"][0]}
        with patch("review.http.client.HTTPConnection") as client:
            res=client.return_value.getresponse.return_value
            res.status=200
            res.read.return_value=json.dumps({"response":json.dumps(fake)})
            v=review.propose(task,"fake")
            self.assertEqual(v["stage"],"proposal")
            self.assertEqual(v['role'],'pooled')
            client.assert_called_once_with("127.0.0.1",11434,timeout=180)

    def test_mixed_uses_and_no_inheritance(self):
        r={x["key"]:x for x in ledger.prepare(self.g,self.notes[:-1])["rows"]}
        self.assertEqual(r["report"]["role"],"mixed")
        self.assertEqual(r["missing"]["role"],"pending")

    def test_invalid_annotations(self):
        for change in (dict(stage="proposal"),dict(source="javascript:alert(1)"),
                       dict(to="phantom"),dict(locator=""),dict(role="unsupported")):
            with self.assertRaises(ValueError):
                ledger.prepare(self.g,[dict(self.notes[0],**change)])
        with self.assertRaises(ValueError):ledger.prepare(self.g,self.notes+self.notes)

    def test_ledger_omits_text_and_escapes(self):
        self.notes[0]["note"]='</script><script>testBad()'
        page=ledger.build(self.g,self.notes)
        self.assertNotIn("</script><script>testBad()",page)
        self.assertNotIn(self.g["edges"][0]["excerpts"][0],page)
        self.assertNotIn("@@DATA@@",page)
