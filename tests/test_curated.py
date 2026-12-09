"""Tests for the curated plain-language summaries and the "Quick answer".

What matters scientifically here is not the wording but the labelling: a summary that a
person has not checked yet must never be shown as if it had been, every summary must carry
sources, and a missing summary must become an honest "not available" rather than a guess.
No internet is used: everything comes from the files in brief/curated/ and the saved
library reports.
"""

import pytest

from brief import curated, library, overview
from brief.facts import Fact, FactSheet, Trust


def test_every_summary_file_loads_and_carries_sources():
    counts = curated.counts()
    assert counts["organisms"] and counts["proteins"] and counts["domains"]
    for entry in curated._load("organisms.yaml"):
        assert entry["summary"].strip()
        assert entry["sources"], entry["name"]
        for source in entry["sources"]:
            assert source["url"].startswith("https://"), entry["name"]


def test_drafts_are_labelled_as_pending_not_as_reviewed():
    summary = curated.organism_summary(1280, "Staphylococcus aureus")
    assert summary is not None
    if not summary.verified:
        assert overview._curated_trust(summary) is Trust.PENDING_REVIEW
        assert "awaiting scientific review" in summary.status_note


def test_verified_without_a_date_is_treated_as_a_draft():
    """A status of "verified" only counts with a date, so a stray edit cannot promote text."""
    assert curated._status({"status": "verified"})[0] == curated.DRAFT
    assert curated._status({"status": "verified", "checked_on": "2026-12-09"})[0] == curated.VERIFIED


def test_checked_summaries_count_as_hand_checked():
    checked = curated.Summary("text", [], curated.VERIFIED, "2026-12-09")
    assert overview._curated_trust(checked) is Trust.SOURCE_REVIEWED


@pytest.mark.parametrize("accession", ["P07944", "Q9F663", "P22629"])
def test_quick_answer_is_complete_and_sourced(accession):
    sheet = library.load_snapshot(accession)
    lines = overview.quick_answer(sheet)
    assert [line.question for line in lines][:3] == [
        "What is this protein?", "What is this organism?", "What does it do?"]
    for line in lines:
        assert line.text.strip()
        if line.missing:
            continue                      # a gap explains itself and shows no label
        assert isinstance(line.trust, Trust)
        assert line.sources and all(s["url"].startswith("https://") for s in line.sources)


def test_quick_answer_reports_a_missing_organism_summary_instead_of_guessing():
    sheet = FactSheet("X00000", extras={"uniprot": {"organism": "Imaginary bacterium",
                                                    "taxon_id": 99999999, "name": "Nothing"}})
    line = overview.organism_line(sheet)
    assert line.missing
    assert "checked" in line.text and "guessed" in line.text


def test_quick_answer_falls_back_to_the_database_wording_when_no_summary_exists():
    sheet = FactSheet("X00001", extras={"uniprot": {"organism": "Imaginary bacterium"}})
    sheet.add(Fact("function", "Does a specific thing.", "UniProt X00001",
                   "https://www.uniprot.org/uniprotkb/X00001/entry", Trust.EXPERT_REVIEWED))
    line = overview.function_line(sheet)
    assert not line.missing
    assert line.trust is Trust.EXPERT_REVIEWED and line.fact_ids == ["F1"]


def test_domain_table_has_a_plain_sentence_and_keeps_interpro_text():
    rows = overview.domain_table(library.load_snapshot("P07944"))
    assert rows, "PBP2a has InterPro domains"
    for row in rows:
        assert row["plain"], row["ipr"]                  # every library domain is explained
        assert row["original"], row["ipr"]               # InterPro's own words are kept
        assert row["url"].endswith(f"{row['ipr']}/")
        assert row["start"] < row["end"]


def test_every_featured_protein_has_summaries_for_its_organism_domains_and_itself():
    """Coverage check: the library must not show the fallback wording anywhere yet."""
    for entry in library.all_entries():
        sheet = library.load_snapshot(entry["accession"])
        if sheet is None:
            continue
        info = sheet.extras.get("uniprot", {})
        assert curated.protein_summary(entry["accession"]), entry["accession"]
        assert curated.organism_summary(info.get("taxon_id"), info.get("organism", "")), info.get("organism")
        for domain in sheet.extras.get("domains") or []:
            assert curated.domain_summary(domain["ipr"]), domain["ipr"]


def test_every_key_concept_has_an_explanation_and_a_source():
    """Chips on the Overview must always be explainable; no bare jargon."""
    for entry in library.all_entries():
        concepts = curated.key_concepts(entry["accession"])
        assert concepts, entry["accession"]
        for concept in concepts:
            assert concept["plain"].strip()
            assert concept["source"].get("url", "").startswith("https://"), concept["term"]


def test_review_sheet_covers_what_the_app_shows():
    """The sheet Caro reviews must contain the same text the page displays."""
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent
    out = root / "build" / "review_sheet_test.md"
    result = subprocess.run([sys.executable, str(root / "scripts" / "review_sheet.py"), str(out)],
                            capture_output=True, text=True, cwd=root, timeout=300)
    assert result.returncode == 0, result.stderr
    sheet = out.read_text()
    out.unlink()
    panel = overview.overview_panel(library.load_snapshot("P07944"))
    assert panel["glance"].text.split(". ")[1][:60] in sheet          # the summary itself
    assert panel["organism"].text[:60] in sheet
    for concept in panel["concepts"]:
        assert concept["term"] in sheet
    for row in overview.domain_table(library.load_snapshot("P07944")):
        assert row["plain"][:50] in sheet
    assert "Points to check" in sheet


def test_the_selection_note_is_shown_as_educational_relevance_not_a_banner():
    """The library's "why" line belongs inside Why it matters, with its criteria and sources."""
    from brief import library

    sheet = library.load_snapshot("Q9F663")
    line = overview.relevance_line(sheet)
    assert line is not None
    assert line.trust is Trust.PENDING_REVIEW          # nothing is promoted without a review
    assert line.retrieved == library.catalogue_date()
    assert all(s["url"].startswith("https://") for s in line.sources)
    assert "Selection criteria:" in line.note
    assert overview.overview_panel(sheet)["relevance"] == line      # the Overview shows it


def test_the_selection_note_does_not_repeat_why_it_matters():
    """Where the note would only say again what the reader just read, only criteria are added."""
    from brief import library

    sheet = library.load_snapshot("Q9F663")          # KPC-2: both say carbapenems, WHO critical
    line = overview.relevance_line(sheet)
    assert line.text.startswith("Selected for the featured library under:")
    assert "WHO-BPPL-2024" in line.text              # the criteria are kept, the prose is not
    assert overview.relevance_line(library.load_snapshot("P19821")).text.startswith("The heat-stable")


def test_a_protein_outside_the_library_simply_has_no_relevance_line():
    sheet = library.load_snapshot("Q9F663")
    sheet.accession = "P00000"                         # not in the featured library
    assert overview.relevance_line(sheet) is None


def test_no_reader_facing_text_calls_it_a_curator_note():
    """The site reads as a scientific resource, not as one person's project."""
    import pathlib

    banned = ["curator note", "curator choice", "our first worked example",
              "hand-checked", "awaiting the curator"]
    root = pathlib.Path(__file__).resolve().parent.parent
    for path in [root / "app.py", root / "brief", root / "library" / "featured.yaml",
                 root / "library" / "snapshots"]:
        files = sorted(path.rglob("*")) if path.is_dir() else [path]
        for file in files:
            if file.suffix not in {".py", ".yaml", ".json"} or not file.is_file():
                continue
            text = file.read_text().lower()
            for phrase in banned:
                assert phrase not in text, f"{file.name} still says {phrase!r}"
