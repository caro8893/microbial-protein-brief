"""The Featured Microbial Protein Library.

A curated list (library/featured.yaml) of proteins chosen for teaching, with ready-made
reports saved as files in library/snapshots/. Saved reports load instantly and do not
touch the databases at all. If a protein has no saved report yet, the app simply fetches
it live, like any other search.

The snapshots are made by scripts/build_library.py (run on GitHub, see the README).
Every saved fact keeps its own retrieval date, so readers always see how fresh it is.
"""

import json
from pathlib import Path

import yaml

from .facts import FactSheet

FOLDER = Path(__file__).resolve().parent.parent / "library"
SNAPSHOTS = FOLDER / "snapshots"


def load_catalogue() -> dict:
    return yaml.safe_load((FOLDER / "featured.yaml").read_text())


def catalogue_date() -> str:
    """The date the entries in featured.yaml were last confirmed against UniProt."""
    return str(load_catalogue().get("catalogue_updated", ""))


def selection_sources() -> dict:
    """The published lists the selection criteria point at (WHO, CARD)."""
    return load_catalogue().get("selection_sources", {})


def entry_for(accession: str) -> dict | None:
    """The featured-library entry for one protein, if it is in the library."""
    return next((e for e in all_entries() if e["accession"] == accession), None)


def all_entries() -> list[dict]:
    """Every featured protein, each with its category name added."""
    catalogue = load_catalogue()
    return [{**p, "category": c["name"]} for c in catalogue["categories"] for p in c["proteins"]]


def load_snapshot(accession: str) -> FactSheet | None:
    path = SNAPSHOTS / f"{accession}.json"
    if not path.exists():
        return None
    return FactSheet.from_dict(json.loads(path.read_text()))


def save_snapshot(sheet: FactSheet) -> Path:
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    path = SNAPSHOTS / f"{sheet.accession}.json"
    path.write_text(json.dumps(sheet.to_dict(), indent=1, ensure_ascii=False))
    return path


def snapshot_summary(accession: str) -> dict | None:
    """The saved UniProt summary (name, gene, organism, length...) of a featured protein."""
    sheet = load_snapshot(accession)
    return sheet.extras.get("uniprot") if sheet else None


def themes() -> list[dict]:
    """The beginner entry points shown on the home page (navigation only, see featured.yaml)."""
    return load_catalogue().get("themes", [])


def theme_entries(name: str) -> list[dict]:
    """Featured proteins behind one theme, in library order, without repeats."""
    theme = next((t for t in themes() if t["name"] == name), None)
    if theme is None:
        return []
    wanted_categories = set(theme.get("categories") or [])
    wanted_accessions = set(theme.get("accessions") or [])
    return [e for e in all_entries()
            if e["category"] in wanted_categories or e["accession"] in wanted_accessions]


def species_count() -> int:
    """How many species the featured library covers (strains of one species count once)."""
    return len({" ".join(e["organism"].split()[:2]) for e in all_entries()})
