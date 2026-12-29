"""Extract short, source-verifiable citation excerpts from JATS full text."""

import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET


def _local(name):
    return name.rsplit("}", 1)[-1]


def _doi(value):
    value = re.sub(r"^doi\s*:\s*", "", value.strip(), flags=re.I)
    if re.match(r"^https?://(?:dx\.)?doi\.org/", value, re.I):
        value = unquote(urlsplit(value).path[1:])
    return value.casefold()


def _matches(ref, doi, pmid):
    for elem in ref.iter():
        kind = (elem.get("pub-id-type") or elem.get("ext-link-type") or
                elem.get("object-id-type") or "").lower()
        if kind in ("doi", "pmid", "pubmed"):
            value = "".join(elem.itertext()).strip()
            if doi and kind == "doi" and _doi(value) == doi:
                return True
            if pmid and kind in ("pmid", "pubmed") and value == pmid:
                return True
        for key, value in elem.attrib.items():
            if _local(key) != "href":
                continue
            if doi and _doi(value) == doi:
                return True
            if pmid and re.fullmatch(
                r"https?://(?:pubmed\.ncbi\.nlm\.nih\.gov/|(?:www\.)?ncbi\.nlm\.nih\.gov/pubmed/)"
                + re.escape(pmid) + r"/?(?:[?#].*)?", value.strip(), re.I
            ):
                return True

    # Some mixed citations only contain a printed identifier. Compare whole
    # tokens so that a short DOI or PMID cannot match the start of another.
    text = "".join(ref.itertext())
    if pmid and pmid in re.findall(r"\bPMID\s*:?\s*(\d+)\b", text, re.I):
        return True
    if doi:
        for token in re.findall(r"""(?<![\w.])10\.\d+/[^\s<>"']+""", text):
            token = token.rstrip(".,;:]")
            if token.endswith(")") and token.count(")") > token.count("("):
                token = token[:-1]
            if _doi(token) == doi:
                return True
    return False


def _container(xref, parents):
    paragraph = caption = None
    node = xref
    while node in parents:
        node = parents[node]
        tag = _local(node.tag)
        if tag == "p" and paragraph is None:
            paragraph = node
        elif tag == "caption":
            caption = node
        elif tag == "fig" and caption is not None:
            return caption  # Figures can also appear in a separate floats-group.
        elif tag == "body":
            return paragraph
        elif tag in ("ref", "front", "back", "sub-article"):
            break
    return None


def _owner(node, parents):
    # An article-set can reuse reference IDs in each individual paper.
    while node in parents and _local(node.tag) not in ("article", "sub-article"):
        node = parents[node]
    return node


def _excerpt(container, xref):
    # A NUL cannot occur in valid XML. Mark the citation in our private tree
    # to keep it in view even when the paragraph is many sentences long.
    original = xref.text
    xref.text = "\0" + (original or "")
    before, _, after = " ".join("".join(container.itertext()).split()).partition("\0")
    xref.text = original
    text = " ".join((before + after).split())
    if len(text) <= 350:
        return text
    start = max(0, min(len(before) - 174, len(text) - 348))
    end = start + 348
    return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")


def extract(xml_bytes, doi="", pmid=""):
    """Return up to five distinct excerpts of at most 350 characters, in order.

    Empty results can mean missing identifiers, unavailable markup, or no
    matching in-text citation. Citation context alone does not establish use.
    """
    doi = _doi(str(doi or ""))
    pmid = str(pmid or "").strip()
    if not (doi or pmid) or not isinstance(xml_bytes, (bytes, str)):
        return []
    # Permit customary JATS DOCTYPE headers. Never expand declared entities,
    # load external DTDs, process XInclude, or follow links.
    raw = xml_bytes if isinstance(xml_bytes, bytes) else xml_bytes.encode("utf-8", "replace")
    if b"<!ENTITY" in raw.replace(b"\0", b""):
        return []
    try:
        root = ET.fromstring(xml_bytes)
    except (ET.ParseError, LookupError, ValueError):
        return []
    refs = [node for node in root.iter()
            if _local(node.tag) == "ref" and node.get("id") and _matches(node, doi, pmid)]
    if not refs:
        return []
    parents = {child: parent for parent in root.iter() for child in parent}
    ids = {(_owner(node, parents), node.get("id")) for node in refs}
    results, seen = [], set()
    for node in root.iter():
        if _local(node.tag) != "xref" or node.get("ref-type", "bibr") != "bibr":
            continue
        owner = _owner(node, parents)
        if not any((owner, rid) in ids for rid in re.split(r"[\s,]+", node.get("rid", ""))):
            continue
        group = _container(node, parents)
        if group is None or group in seen:
            continue
        seen.add(group)
        excerpt = _excerpt(group, node)
        if excerpt and excerpt not in results:
            results.append(excerpt)
            if len(results) == 5:
                break
    return results
