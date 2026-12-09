"""Regression tests for search: proteins that share a name must stay distinguishable.

Background: a live UniProt search for "mecA" (checked 2026-12-07) returned only
"Adapter protein MecA" entries, not the MRSA resistance protein PBP2a, even when
filtered to Staphylococcus aureus. These tests pin the agreed behaviour:
  - featured library matches come first and are labelled "featured";
  - every UniProt result is kept (except duplicates of a featured one);
  - exact gene / name matches rank above partial ones;
  - the organism filter applies to featured results too;
  - an exact accession shows only that entry.
The UniProt answers below are small copies shaped like the real ones; no internet is used.
"""

import streamlit as st
from streamlit.testing.v1 import AppTest

from brief import library, search
from brief.sources import uniprot

# What UniProt returned for "mecA" (top results, live check 2026-12-07), trimmed.
LIVE_MECA = [
    {"accession": "P37958", "name": "Adapter protein MecA 1", "gene": "mecA", "organism": "Bacillus subtilis (strain 168)", "length": 218, "reviewed": True},
    {"accession": "Q91VC4", "name": "Plasmalemma vesicle-associated protein", "gene": "Plvap", "organism": "Mus musculus", "length": 438, "reviewed": True},
    {"accession": "Q8CPS8", "name": "Adapter protein MecA", "gene": "mecA", "organism": "Staphylococcus epidermidis", "length": 240, "reviewed": True},
]
LIVE_MECA_SAUREUS = [
    {"accession": "P60185", "name": "Adapter protein MecA", "gene": "mecA", "organism": "Staphylococcus aureus (strain MW2)", "length": 239, "reviewed": True},
    {"accession": "Q5HH86", "name": "Adapter protein MecA", "gene": "mecA", "organism": "Staphylococcus aureus (strain COL)", "length": 239, "reviewed": True},
]
P37958_ENTRY = {"primaryAccession": "P37958", "entryType": "UniProtKB reviewed (Swiss-Prot)",
                "proteinDescription": {"recommendedName": {"fullName": {"value": "Adapter protein MecA 1"}}},
                "genes": [{"geneName": {"value": "mecA"}}], "organism": {"scientificName": "Bacillus subtilis (strain 168)"},
                "sequence": {"length": 218}}


def featured(query, organism=""):
    return search.featured_matches(query, organism, library.all_entries(), library.snapshot_summary)


def test_meca_lists_pbp2a_first_as_featured_then_keeps_all_uniprot_results():
    results = search.combine("mecA", "", featured("mecA"), LIVE_MECA)
    accessions = [c["accession"] for c in results]
    assert accessions[:2] == ["Q93IC2", "P07944"]           # exact gene match (Q93IC2) before label match
    assert all(c["origin"] == search.FEATURED for c in results[:2])
    assert set(c["accession"] for c in LIVE_MECA) <= set(accessions)   # nothing from UniProt dropped
    assert all(c["origin"] == search.UNIPROT for c in results[2:])


def test_uniprot_exact_gene_matches_rank_above_other_hits():
    ranked = search.rank_uniprot("mecA", LIVE_MECA)
    assert [c["accession"] for c in ranked] == ["P37958", "Q8CPS8", "Q91VC4"]


def test_organism_filter_applies_to_featured_results():
    assert [c["accession"] for c in featured("mecA", "Staphylococcus aureus")] == ["Q93IC2", "P07944"]
    assert featured("mecA", "Bacillus subtilis") == []
    results = search.combine("mecA", "Staphylococcus aureus", featured("mecA", "Staphylococcus aureus"), LIVE_MECA_SAUREUS)
    assert [c["accession"] for c in results] == ["Q93IC2", "P07944", "P60185", "Q5HH86"]


def test_pbp2a_finds_both_featured_entries_but_not_pbp2x():
    accessions = [c["accession"] for c in featured("PBP2a")]
    assert set(accessions) == {"Q93IC2", "P07944"}


def test_featured_duplicates_are_not_listed_twice():
    live = [{"accession": "Q93IC2", "name": "Penicillin-binding protein 2", "gene": "mecA",
             "organism": "Staphylococcus aureus", "length": 668, "reviewed": False}] + LIVE_MECA
    results = search.combine("mecA", "", featured("mecA"), live)
    assert [c["accession"] for c in results].count("Q93IC2") == 1


def test_tiny_queries_do_not_match_everything():
    assert featured("a") == []


# --- Through the web page ---------------------------------------------------

def run_page(monkeypatch, query, organism=""):
    st.cache_data.clear()
    st.cache_resource.clear()

    def fake_find(q, limit=10, organism=""):
        if uniprot.ACCESSION_PATTERN.match(q.upper()):
            return [uniprot.summarise(P37958_ENTRY)] if q.upper() == "P37958" else []
        return LIVE_MECA_SAUREUS if organism else LIVE_MECA

    monkeypatch.setattr(uniprot, "find_candidates", fake_find)
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.text_input[0].input(query)
    at.text_input[1].input(organism)
    at.button[0].click().run()
    assert not at.exception, at.exception
    return at


def result_cards(at) -> list[str]:
    """The search result cards, in the order the reader sees them."""
    return [h.proto.body for h in at.get("html")
            if "mpb-row-title" in h.proto.body and not h.proto.body.startswith("<style>")]


def page_text(at) -> str:
    return " ".join([m.value for m in at.markdown] + [c.value for c in at.caption]
                    + [h.proto.body for h in at.get("html")])


def test_page_labels_featured_results_and_explains_them(monkeypatch):
    at = run_page(monkeypatch, "mecA")
    cards = result_cards(at)
    assert "Q93IC2" in cards[0] and "Featured in this library" in cards[0]
    assert any("P37958" in c and "Featured in this library" not in c for c in cards)
    assert "not a judgement that they are the right match" in page_text(at)
    assert len([b for b in at.button if b.label == "View report"]) == len(cards)


def test_page_exact_accession_wins_over_featured_ranking(monkeypatch):
    at = run_page(monkeypatch, "P37958")
    cards = result_cards(at)
    assert len(cards) == 1 and "P37958" in cards[0] and "Adapter protein MecA 1" in cards[0]
    assert "Featured in this library" not in cards[0]


def test_page_organism_filter_reaches_both_lists(monkeypatch):
    at = run_page(monkeypatch, "mecA", "Staphylococcus aureus")
    cards = result_cards(at)
    assert [("Featured in this library" in c) for c in cards] == [True, True, False, False]
    assert all("aureus" in c for c in cards)
