"""Synthetic, offline JATS cases for citation excerpt extraction."""

import unittest

if __package__:
    from .context import extract
else:
    from context import extract


def article(body, reference, floats=""):
    return f"""<?xml version="1.0"?>
    <!DOCTYPE article SYSTEM "JATS.dtd">
    <article xmlns="urn:example:jats" xmlns:xlink="http://www.w3.org/1999/xlink">
      <front><abstract><p>Skip <xref rid="r2">2</xref>.</p></abstract></front>
      <body>{body}</body>
      <back><ref-list>
        <ref id="r2"><mixed-citation>{reference}</mixed-citation></ref>
        <ref id="r20"><mixed-citation>Other reference.</mixed-citation></ref>
      </ref-list></back>
      {floats}
    </article>""".encode()


PARAGRAPH = '<p>See <xref ref-type="bibr" rid="r2">[2]</xref>.</p>'
DOI = '<pub-id pub-id-type="doi">10.1234/Test.9</pub-id>'


class ContextTests(unittest.TestCase):
    def test_namespaces_multi_rid_and_clean_text(self):
        body = """<sec><p>Results   <italic>varied</italic>
            across groups <xref ref-type="bibr" rid="r1 r2 r3">[1–3]</xref>.
            See <xref rid="r2">[2]</xref>.</p></sec>"""
        self.assertEqual(extract(article(body, DOI), "https://doi.org/10.1234/test.9"),
                         ["Results varied across groups [1–3]. See [2]."])

    def test_pubmed_links_and_ids(self):
        for ref in ['<pub-id pub-id-type="pmid">546</pub-id>',
                    '<ext-link xlink:href="https://pubmed.ncbi.nlm.nih.gov/546/">link</ext-link>',
                    '<ext-link href="http://www.ncbi.nlm.nih.gov/pubmed/546">PubMed</ext-link>',
                    "Smith and Doe. PMID: 546."]:
            with self.subTest(ref=ref):
                self.assertEqual(extract(article(PARAGRAPH, ref), pmid=546), ["See [2]."])

    def test_doi_url_and_unstructured_reference(self):
        for ref in ['<ext-link xlink:href="http://dx.doi.org/10.1234%2FTest.9?src=abc">link</ext-link>',
                    'Smith. DOI: 10.1234/Test.9.', 'https://doi.org/10.1234/Test.9']:
            with self.subTest(ref=ref):
                self.assertEqual(extract(article(PARAGRAPH, ref), "doi:10.1234/test.9"), ["See [2]."])

    def test_no_substring_matches_or_non_bibliographic_references(self):
        body = '<p><xref rid="r20">20</xref><xref ref-type="fig" rid="r2">2</xref></p>'
        self.assertEqual(extract(article(body, DOI), "10.1234/test.9"), [])
        self.assertEqual(extract(article(PARAGRAPH, DOI), "10.1234/test"), [])
        self.assertEqual(extract(article(PARAGRAPH, "PMID: 5460"), pmid="546"), [])
        self.assertEqual(extract(article(PARAGRAPH, "2025 pp. 546"), pmid=546), [])
        self.assertEqual(extract(article(PARAGRAPH, DOI)), [])

    def test_caption_and_floating_figure(self):
        xml = article('<fig><caption>Copied from <xref rid="r2">2</xref>.</caption></fig>',
                      DOI, '<floats-group><fig><caption>' + PARAGRAPH +
                      '</caption></fig></floats-group>')
        self.assertEqual(extract(xml, "10.1234/test.9"), ["Copied from 2.", "See [2]."])

    def test_ids_are_local_to_each_article(self):
        first = article(PARAGRAPH, DOI).split(b"<article ", 1)[1]
        second = first.replace(b"See", b"Ignore").replace(b"Test.9", b"Test.99")
        xml = b"<article-set><article " + first + b"<article " + second + b"</article-set>"
        self.assertEqual(extract(xml, "10.1234/test.9"), ["See [2]."])

    def test_duplicate_and_length_limits(self):
        body = PARAGRAPH * 2 + "".join(
            f'<p>{"a" * 480} <xref rid="r2">[source {i}]</xref> {"b" * 480}</p>'
            for i in range(10)
        )
        items = extract(article(body, DOI), "10.1234/test.9")
        self.assertEqual(len(items), 5)
        self.assertEqual(items[0], "See [2].")
        for i, value in enumerate(items[1:]):
            self.assertLessEqual(len(value), 350)
            self.assertIn(f"[source {i}]", value)

    def test_invalid_xml_and_entities(self):
        for xml in [b"<article>", b'<?xml version="1.0" encoding="bogus"?><article/>',
                    article(PARAGRAPH, DOI).replace(
                        b'SYSTEM "JATS.dtd"', b'[<!ENTITY unsafe SYSTEM "file:///missing">]'),
                    article(PARAGRAPH, DOI).replace(
                        b'SYSTEM "JATS.dtd"', b'[<!ENTITY sample "text">]')]:
            with self.subTest(xml=xml[:50]):
                self.assertEqual(extract(xml, "10.1234/test.9"), [])


if __name__ == "__main__":
    unittest.main()
