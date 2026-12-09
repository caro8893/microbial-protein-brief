"""Checks for the template report, saving/loading, and the featured library list."""

import re

import yaml

from brief import big_picture, library
from brief.facts import FactSheet, Trust
from brief.report import suggested_prompt, to_markdown
from brief.sources import uniprot
from tests.test_sources import UNREVIEWED_ENTRY

ACCESSION = re.compile(uniprot.ACCESSION_PATTERN) if isinstance(uniprot.ACCESSION_PATTERN, str) else uniprot.ACCESSION_PATTERN


def example_sheet() -> FactSheet:
    sheet = FactSheet("Q93IC2")
    uniprot.collect(sheet, UNREVIEWED_ENTRY)
    big_picture.collect(sheet, "Q93IC2", "mecA")
    sheet.add_gap("partners", "STRING", "No STRING data for this gene.")
    return sheet


def test_every_fact_has_a_retrieval_date_and_hand_checked_keep_their_check_date():
    sheet = example_sheet()
    assert all(f.retrieved for f in sheet.facts)
    checked = [f for f in sheet.facts if f.trust == Trust.SOURCE_REVIEWED]
    assert checked and all(f.retrieved == "2026-12-06" for f in checked)


def test_markdown_report_shows_sources_labels_dates_and_gaps():
    md = to_markdown(example_sheet())
    assert "# " in md and "Q93IC2" in md
    assert "Source-reviewed" in md and "retrieved" in md
    assert "**Gap (STRING):**" in md
    assert "Data sources and licences" in md
    assert "For learning and research, not for treatment decisions." in md


def test_suggested_prompt_tells_ai_to_stay_within_facts():
    prompt = suggested_prompt(example_sheet())
    assert "Use only these facts" in prompt and "[F" in prompt


def test_save_and_load_round_trip():
    sheet = example_sheet()
    again = FactSheet.from_dict(sheet.to_dict())
    assert [f.text for f in again.facts] == [f.text for f in sheet.facts]
    assert again.facts[0].trust == sheet.facts[0].trust
    assert again.gaps[0].reason == sheet.gaps[0].reason


def test_missing_big_picture_is_an_honest_gap_in_the_organism_section():
    sheet = FactSheet("P00722")
    big_picture.collect(sheet, "P00722", "lacZ")
    assert sheet.gaps and sheet.gaps[0].section == "organism"


def test_featured_library_is_well_formed():
    catalogue = library.load_catalogue()
    entries = library.all_entries()
    allowed = set(catalogue["selection_sources"]) | {"Foundational"}
    accessions = [e["accession"] for e in entries]
    assert 40 <= len(entries) <= 60
    assert len(accessions) == len(set(accessions)), "duplicate accession"
    for e in entries:
        assert ACCESSION.fullmatch(e["accession"]), e["accession"]
        assert e["why"] and e["label"] and e["organism"]
        assert set(e["basis"]) <= allowed, e


def test_outages_and_surprises_become_gaps_not_crashes(monkeypatch):
    import brief.collect as collect
    from brief.http import SourceError

    monkeypatch.setattr(collect.uniprot, "fetch_entry", lambda acc: UNREVIEWED_ENTRY)

    def down(*a, **k):
        raise SourceError("the website did not answer in time")

    def broken(*a, **k):
        raise KeyError("unexpected field")

    monkeypatch.setattr(collect.interpro, "collect", down)
    monkeypatch.setattr(collect.pdb, "collect", broken)
    monkeypatch.setattr(collect.alphafold, "collect", lambda *a, **k: None)
    monkeypatch.setattr(collect.string_db, "collect", lambda *a, **k: None)

    sheet = collect.build_factsheet("Q93IC2")
    reasons = {g.source_name: g.reason for g in sheet.gaps}
    assert "could not be reached" in reasons["InterPro"]
    assert "does not understand" in reasons["RCSB PDB"]
    assert sheet.by_section("identity"), "UniProt facts still present"


def test_every_evidence_label_is_explained_and_legible():
    """A label a reader cannot look up, or cannot read, is not worth showing."""
    from brief.education import TRUST_EXPLAINED
    from brief.facts import Trust
    from brief.ui import TRUST_COLOURS

    def contrast_with_white(hex_colour: str) -> float:
        channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        channels = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        luminance = 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]
        return 1.05 / (luminance + 0.05)

    for trust in Trust:
        assert trust.name in TRUST_EXPLAINED, f"{trust.name} has no explanation"
        assert trust in TRUST_COLOURS, f"{trust.name} has no colour"
        assert contrast_with_white(TRUST_COLOURS[trust]) >= 4.5, \
            f"white text on {trust.value} is below the accessible contrast ratio"
    assert len({TRUST_COLOURS[t] for t in Trust}) == len(Trust), "two labels share a colour"
