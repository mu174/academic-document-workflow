"""Link and verify WPS PDF citations against the source DOCX REF fields."""

import argparse
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import pymupdf as pdf

from citation_layout import DEFAULT_BIBLIOGRAPHY_HEADING, heading_key


W = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
PREFIX = "_RefBib_"
LABEL = re.compile(r"\[\s*(\d+)\s*\]")
TOLERANCE = 0.05


def normalized(text):
    return re.sub(r"\s+", "", text)


def docx_citations(path):
    with ZipFile(path) as doc:
        root = ET.fromstring(doc.read("word/document.xml"))
    numbers, entries = {}, []
    for paragraph in root.iterfind(".//w:p", W):
        for mark in paragraph.findall("w:bookmarkStart", W):
            name = mark.get(f"{{{W['w']}}}name", "")
            if not name.startswith(PREFIX):
                continue
            if name in numbers or paragraph.find("w:pPr/w:numPr", W) is None:
                raise ValueError(f"Duplicate or unnumbered bookmark: {name}")
            numbers[name] = len(entries) + 1
            entries.append("".join(t.text or "" for t in paragraph.iterfind(".//w:t", W)))

    sequence = []
    for paragraph in root.iterfind(".//w:p", W):
        runs = paragraph.findall("w:r", W)
        for i, run in enumerate(runs):
            code = run.findtext("w:instrText", default="", namespaces=W).split()
            if len(code) < 2 or code[0] != "REF" or not code[1].startswith(PREFIX):
                continue
            number = numbers[code[1]]
            cached = runs[i + 2].findtext("w:t", namespaces=W)
            style = runs[i + 2].find("w:rPr/w:vertAlign", W)
            if (cached != f"[{number}]" or style is None
                    or style.get(f"{{{W['w']}}}val") != "superscript" or r"\n" not in code):
                raise ValueError(f"Stale or malformed DOCX citation for {code[1]}")
            sequence.append(number)
    if not entries or set(sequence) != set(numbers.values()):
        raise ValueError("The DOCX citations and bibliography do not cover the same entries")
    return sequence, entries


def label_box(chars):
    box = pdf.Rect(chars[0]["bbox"])
    for char in chars[1:]:
        box |= pdf.Rect(char["bbox"])
    return box


def separate_adjacent_labels(sources):
    for (left, next_label) in zip(sources, sources[1:]):
        _, page, left_box = left
        _, next_page, right_box = next_label
        if page == next_page and left_box.x0 < right_box.x0 and left_box.intersects(right_box):
            split = (left_box.x1 + right_box.x0) / 2
            left_box.x1 = split - 0.02
            right_box.x0 = split + 0.02


def pdf_citations(document, sequence, entries, heading):
    sources, targets = [], []
    in_bibliography = False
    key = heading_key(heading)
    flags = pdf.TEXTFLAGS_RAWDICT & ~pdf.TEXT_PRESERVE_IMAGES
    for page in document:
        for block in page.get_text("rawdict", flags=flags)["blocks"]:
            for line in block.get("lines", []):
                chars, is_superscript = [], []
                for span in line["spans"]:
                    chars.extend(span["chars"])
                    is_superscript.extend(
                        [bool(span["flags"] & pdf.TEXT_FONT_SUPERSCRIPT)] * len(span["chars"])
                    )
                text = "".join(char["c"] for char in chars)
                if heading_key(text) == key:
                    in_bibliography = True
                for match in LABEL.finditer(text):
                    start, end = match.span()
                    number = int(match[1])
                    box = label_box(chars[start:end])
                    if all(is_superscript[start:end]):
                        sources.append((number, page.number, box))
                    elif in_bibliography and not text[:start].strip():
                        targets.append((number, page.number, box))

    if [number for number, _, _ in sources] != sequence:
        raise ValueError("PDF superscripts differ from the DOCX citation sequence")
    if [number for number, _, _ in targets] != list(range(1, len(entries) + 1)):
        raise ValueError("PDF bibliography labels are missing, duplicated or out of order")

    text = "\n".join(page.get_text(sort=True) for page in document)
    lines = text.splitlines()
    headings = [i for i, line in enumerate(lines) if heading_key(line) == key]
    if len(headings) != 1:
        raise ValueError(f"Expected one standalone {heading!r} heading in the PDF")
    bibliography = "\n".join(lines[headings[0] + 1:])
    parts = re.split(r"(?m)^\s*\[(\d+)\]\s*", bibliography)
    for (number, actual), expected in zip(zip(parts[1::2], parts[2::2]), entries, strict=True):
        if not normalized(actual).startswith(normalized(expected)):
            raise ValueError(f"PDF entry [{number}] differs from the DOCX bibliography")
    separate_adjacent_labels(sources)
    return sources, {number: (page, pdf.Point(0, max(0, box.y0 - 8))) for number, page, box in targets}


def same_box(first, second):
    return all(abs(a - b) <= TOLERANCE for a, b in zip(first, second, strict=True))


def matches(link, page, point):
    return (link["kind"] == pdf.LINK_GOTO and link.get("page") == page
            and abs(link["to"].x - point.x) <= TOLERANCE
            and abs(link["to"].y - point.y) <= TOLERANCE)


def check_or_add(document, sources, targets, *, add=False):
    # Capture link objects before adding any, since new links need a page reload.
    original = {page: document[page].get_links() for page in {page for _, page, _ in sources}}
    for number, page, box in sources:
        target_page, point = targets[number]
        overlapping = [link for link in original[page] if link["from"].intersects(box)
                       and (link["from"] & box).get_area() > 0.5]
        if (len(overlapping) == 1 and matches(overlapping[0], target_page, point)
                and same_box(overlapping[0]["from"], box)):
            continue
        if not add or overlapping:
            raise ValueError(f"Missing or incorrect PDF link for [{number}] on page {page + 1}")
        document[page].insert_link({"kind": pdf.LINK_GOTO, "from": box, "page": target_page, "to": point})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("docx", type=Path, help="Word source with numbered REF fields")
    parser.add_argument("pdf", type=Path, help="WPS export, or PDF to verify")
    parser.add_argument("--out", type=Path, help="Add missing links and write a new PDF; otherwise verify only")
    parser.add_argument("--bibliography-heading", default=DEFAULT_BIBLIOGRAPHY_HEADING)
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("Refusing to overwrite an existing PDF")
    if not heading_key(args.bibliography_heading):
        parser.error("The bibliography heading cannot be empty")

    sequence, entries = docx_citations(args.docx)
    with pdf.open(args.pdf) as document:
        sources, targets = pdf_citations(document, sequence, entries, args.bibliography_heading)
        check_or_add(document, sources, targets, add=bool(args.out))
        if args.out:
            linked = document.tobytes()
            with pdf.open(stream=linked) as final, pdf.open(args.pdf) as original:
                sources, targets = pdf_citations(final, sequence, entries, args.bibliography_heading)
                check_or_add(final, sources, targets)
                if len(original) != len(final) or any(
                    before.get_pixmap().digest != after.get_pixmap().digest
                    for before, after in zip(original, final, strict=True)
                ):
                    raise ValueError("Adding citation links changed the rendered PDF pages")
            with args.out.open("xb") as output:
                output.write(linked)
    print(f"Verified {len(sequence)} clickable citations to {len(entries)} numbered entries.")


if __name__ == "__main__":
    main()
