"""Convert explicit superscript citation labels to REF fields in a draft DOCX."""

import argparse
from copy import deepcopy
from pathlib import Path
import re
from zipfile import ZipFile

from lxml import etree as ET

from citation_layout import DEFAULT_BIBLIOGRAPHY_HEADING, heading_key


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
SPACE = "{http://www.w3.org/XML/1998/namespace}space"
DOCUMENT = "word/document.xml"
PREFIX = "_RefBib_"
CITATION = re.compile(r"\[(\d+(?:\s*[,，]\s*\d+)*)\]")


def tag(name):
    return f"{{{W}}}{name}"


def add(parent, name, **attributes):
    return ET.SubElement(parent, tag(name), {tag(key): value for key, value in attributes.items()})


def text(element):
    return "".join(element.xpath(".//w:t/text()", namespaces=NS))


def numbered_entries(root, numbering, heading):
    headings = [
        p for p in root.xpath("w:body//w:p", namespaces=NS)
        if heading_key(text(p)) == heading_key(heading)
    ]
    if len(headings) != 1:
        raise ValueError(f"Expected one {heading!r} heading in the DOCX")
    entries = []
    list_id = None
    for p in headings[0].itersiblings(tag=tag("p")):
        num = p.find("w:pPr/w:numPr/w:numId", NS)
        if num is None and not text(p).strip():
            continue
        if num is None or (list_id is not None and num.get(tag("val")) != list_id):
            break
        list_id = num.get(tag("val"))
        level = p.find("w:pPr/w:numPr/w:ilvl", NS)
        if level is not None and level.get(tag("val")) != "0":
            raise ValueError("The bibliography must be a single-level numbered list")
        if not text(p).strip() or p.find("w:bookmarkStart", NS) is not None:
            raise ValueError("Bibliography entries must be nonempty and not already bookmarked")
        entries.append(p)
    if not entries:
        raise ValueError(f"No automatically numbered entries following {heading!r} in the same container")

    definition = numbering.xpath("w:num[@w:numId=$id]", namespaces=NS, id=list_id)
    if len(definition) != 1 or definition[0].find(tag("lvlOverride")) is not None:
        raise ValueError("Use one bibliography list without numbering overrides")
    abstract_id = definition[0].find(tag("abstractNumId")).get(tag("val"))
    level = numbering.xpath("w:abstractNum[@w:abstractNumId=$id]/w:lvl[@w:ilvl='0']",
                            namespaces=NS, id=abstract_id)
    if len(level) != 1 or any(
        level[0].find(tag(name)) is None or level[0].find(tag(name)).get(tag("val")) != value
        for name, value in (("start", "1"), ("numFmt", "decimal"), ("lvlText", "[%1]"))
    ):
        raise ValueError("The bibliography must use automatic numbering [1], [2], ...")
    return entries


def ref_runs(style, name, number):
    box = ET.Element("runs")
    add(add(box, "r"), "fldChar", fldCharType="begin")
    instruction = add(box, "r")
    instruction.append(deepcopy(style))
    code = add(instruction, "instrText")
    code.set(SPACE, "preserve")
    code.text = f" REF {name} \\n \\h \\* CHARFORMAT "
    add(add(box, "r"), "fldChar", fldCharType="separate")
    result = add(box, "r")
    result.append(deepcopy(style))
    add(result, "t").text = f"[{number}]"
    add(add(box, "r"), "fldChar", fldCharType="end")
    return list(box)


def convert(root, numbering, heading):
    entries = numbered_entries(root, numbering, heading)
    if root.xpath(".//w:instrText[contains(., '_RefBib_')]", namespaces=NS):
        raise ValueError("This DOCX already has workflow citation fields; use the PDF verifier")

    pending = []
    for run in root.xpath("w:body//w:p/w:r[w:rPr/w:vertAlign[@w:val='superscript']]", namespaces=NS):
        value = text(run)
        if not value.startswith("["):
            continue
        if not CITATION.fullmatch(value) or len(run) != 2 or run[1].tag != tag("t"):
            raise ValueError(f"Unsupported superscript syntax or split run: {value!r}")
        pending.append((run, [int(value) for value in re.findall(r"\d+", value)]))
    if {number for _, numbers in pending for number in numbers} != set(range(1, len(entries) + 1)):
        raise ValueError("Superscript labels and bibliography entries do not match one-to-one")

    marks = set(root.xpath(".//w:bookmarkStart/@w:name", namespaces=NS))
    ids = root.xpath(".//w:bookmarkStart/@w:id|.//w:bookmarkEnd/@w:id", namespaces=NS)
    start_id = max((int(value) for value in ids), default=-1) + 1
    names = {}
    for number, entry in enumerate(entries, 1):
        name = f"{PREFIX}{number:04d}"
        if name in marks:
            raise ValueError(f"Bookmark already exists: {name}")
        names[number] = name
        mark_id = str(start_id + number - 1)
        start = ET.Element(tag("bookmarkStart"), {tag("id"): mark_id, tag("name"): name})
        entry.insert(1, start)
        add(entry, "bookmarkEnd", id=mark_id)

    for run, numbers in pending:
        parent = run.getparent()
        index = parent.index(run)
        parent.remove(run)
        for number in numbers:
            for child in ref_runs(run[0], names[number], number):
                parent.insert(index, child)
                index += 1
    return sum(len(numbers) for _, numbers in pending), len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path, help="DOCX with literal superscripts and an automatic bibliography")
    parser.add_argument("--out", type=Path, required=True, help="New DOCX with REF fields")
    parser.add_argument("--bibliography-heading", default=DEFAULT_BIBLIOGRAPHY_HEADING)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Refusing to overwrite an existing DOCX")
    if not heading_key(args.bibliography_heading):
        parser.error("The bibliography heading cannot be empty")
    with ZipFile(args.draft) as original:
        root = ET.fromstring(original.read(DOCUMENT))
        numbering = ET.fromstring(original.read("word/numbering.xml"))
        fields, entries = convert(root, numbering, args.bibliography_heading)
        changed = ET.tostring(root, encoding="UTF-8", xml_declaration=True, standalone=True)
        with ZipFile(args.out, "x") as result:
            for part in original.infolist():
                result.writestr(part, changed if part.filename == DOCUMENT else original.read(part))
    print(f"Created {fields} REF cross-references for {entries} numbered entries.")


if __name__ == "__main__":
    main()
