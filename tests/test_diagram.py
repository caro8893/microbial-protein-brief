"""Checks the domain picture can be read: nothing hidden, no labels printed on top of each other.

The diagram is drawn as SVG (a drawing made of shapes described in text). These tests read
the shapes back out of the drawing for every saved report, so a protein whose domains sit
inside one another, like Cas9, cannot quietly produce an unreadable picture.
"""

import re

import pytest

from brief import library, overview, ui

SNAPSHOTS = [e["accession"] for e in library.all_entries()
             if library.load_snapshot(e["accession"]) is not None]


def shapes(svg: str):
    rects = [{k: float(v) for k, v in re.findall(r'\s(x|y|width|height)="([-\d.]+)"', tag)}
             for tag in re.findall(r"<rect [^>]*>", svg)]
    labels = []
    for tag, text in re.findall(r"<text ([^>]*)>([^<]*)</text>", svg):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
        labels.append({"x": float(attrs["x"]), "y": float(attrs["y"]),
                       "anchor": attrs.get("text-anchor", "start"), "text": text})
    lanes = len({r["y"] for r in rects if r["height"] == 14})
    return rects[lanes:], labels      # the first rects are the grey backbones, one per line


def ranges(labels):
    """Only the position labels, such as 62–94, with the space each one takes up."""
    out = []
    for label in labels:
        if not re.fullmatch(r"\d+–\d+", label["text"]):
            continue
        half = (len(label["text"]) * 6.6 + 8) / 2
        out.append((label["y"], label["x"] - half, label["x"] + half))
    return out


def test_nested_domains_are_drawn_on_separate_lines():
    rows = [{"number": i + 1, "colour": "#123456", "name": f"d{i}", "start": a, "end": b}
            for i, (a, b) in enumerate([(770, 921), (820, 871)])]
    rects, _ = shapes(ui.domain_diagram(rows, 1368))
    assert len({r["y"] for r in rects}) == 2, "a domain inside another must get its own line"


@pytest.mark.parametrize("accession", SNAPSHOTS)
def test_saved_report_diagrams_are_readable(accession):
    sheet = library.load_snapshot(accession)
    rows = overview.domain_table(sheet)
    if not rows:
        return
    length = sheet.extras.get("uniprot", {}).get("length") or 0
    rects, labels = shapes(ui.domain_diagram(rows, length))
    assert len(rects) == len(rows), f"{accession}: every domain needs its own block"

    for a in rects:                                   # nothing hidden behind another block
        for b in rects:
            if a is b or a["y"] != b["y"]:
                continue
            assert a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"], \
                f"{accession}: two domain blocks overlap on the same line"

    for i, (y1, left1, right1) in enumerate(ranges(labels)):
        for y2, left2, right2 in list(ranges(labels))[i + 1:]:
            if y1 != y2:
                continue
            assert right1 <= left2 or right2 <= left1, f"{accession}: two position labels collide"

    for label in labels:                              # nothing runs off either edge
        if label["anchor"] == "middle":
            half = (len(label["text"]) * 6.6 + 8) / 2
            assert label["x"] - half >= -10 and label["x"] + half <= 810, \
                f"{accession}: the label {label['text']} is cut off at the edge"
