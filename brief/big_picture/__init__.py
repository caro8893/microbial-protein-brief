"""Hand-checked "big picture" notes: who the organism is, why society cares, and what
we look for in its genes.

These are NOT written by the AI. Each one is a small file that a person (Caro) checked
against trusted sources like the CDC and WHO, because these claims matter most to
readers and are the easiest for an AI to get subtly wrong.

To add a new protein, copy mecA.yaml, fill it in, and add its accessions at the top.
"""

from pathlib import Path

import yaml

from brief.facts import FactSheet, Fact, Trust

FOLDER = Path(__file__).parent


def load_all() -> list[dict]:
    return [yaml.safe_load(path.read_text()) for path in sorted(FOLDER.glob("*.yaml"))]


def find_for(accession: str, gene: str | None) -> dict | None:
    """Find the big-picture file for this protein, by accession first, then gene name."""
    for note in load_all():
        if accession in note.get("accessions", []):
            return note
    return None


def collect(sheet: FactSheet, accession: str, gene: str | None) -> bool:
    note = find_for(accession, gene)
    if not note:
        sheet.add_gap("big_picture", "Hand-checked notes",
                      "No hand-checked big-picture notes exist for this protein yet.")
        return False
    for section in ("organism", "society", "detect"):
        for item in note.get(section, []):
            sheet.add(Fact(section, item["text"], item["source_name"], item["source_url"], Trust.HAND_CHECKED))
    return True
