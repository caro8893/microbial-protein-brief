"""Tests that run without the internet, using small made-up samples shaped like the
real database answers. Run them with:  python -m pytest
"""

from brief.facts import FactSheet, Trust
from brief.sources import alphafold, interpro, pdb, string_db, uniprot
from brief import big_picture

UNREVIEWED_ENTRY = {
    "entryType": "UniProtKB unreviewed (TrEMBL)",
    "primaryAccession": "Q93IC2",
    "organism": {"scientificName": "Staphylococcus aureus", "taxonId": 1280},
    "proteinDescription": {"submissionNames": [{"fullName": {"value": "Penicillin-binding protein 2"}}]},
    "genes": [{"geneName": {"value": "mecA"}}],
    "comments": [
        {"commentType": "SUBCELLULAR LOCATION", "subcellularLocations": [{"location": {"value": "Membrane"}}]},
        {"commentType": "SIMILARITY", "texts": [{"value": "Belongs to the transpeptidase family."}]},
    ],
    "features": [{"type": "Transmembrane", "location": {"start": {"value": 7}, "end": {"value": 24}}}],
    "uniProtKBCrossReferences": [
        {"database": "PDB", "id": "1MWT", "properties": [{"key": "Method", "value": "X-ray"}]},
        {"database": "PDB", "id": "1VQQ", "properties": []},
        {"database": "Pfam", "id": "PF05223"},
    ],
    "sequence": {"length": 668, "value": "MKKIKIVPLIL"},
}

REVIEWED_ENTRY = {
    "entryType": "UniProtKB reviewed (Swiss-Prot)",
    "primaryAccession": "P07944",
    "organism": {"scientificName": "Staphylococcus aureus", "taxonId": 1280},
    "proteinDescription": {"recommendedName": {"fullName": {"value": "Beta-lactam-inducible penicillin-binding protein"}}},
    "genes": [{"geneName": {"value": "pbp"}}],
    "comments": [{"commentType": "MISCELLANEOUS",
                  "texts": [{"value": "PBP has extremely low affinity to penicillin and most other beta-lactam antibiotics"}]}],
    "sequence": {"length": 670},
}


def test_names_work_for_both_entry_kinds():
    assert uniprot.protein_name(UNREVIEWED_ENTRY) == "Penicillin-binding protein 2"
    assert uniprot.protein_name(REVIEWED_ENTRY) == "Beta-lactam-inducible penicillin-binding protein"
    assert not uniprot.is_reviewed(UNREVIEWED_ENTRY)
    assert uniprot.is_reviewed(REVIEWED_ENTRY)


def test_accession_pattern():
    for good in ["Q93IC2", "P07944", "A0A0H2WXF8", "P60185"]:
        assert uniprot.ACCESSION_PATTERN.match(good), good
    for bad in ["mecA", "PBP2a", "MRSA"]:
        assert not uniprot.ACCESSION_PATTERN.match(bad.upper()), bad


def test_uniprot_collect_labels_trust_and_reports_missing_function():
    sheet = FactSheet("Q93IC2")
    uniprot.collect(sheet, UNREVIEWED_ENTRY)
    assert all(f.trust == Trust.COMPUTATIONAL for f in sheet.facts)
    assert any("668 amino acids" in f.text for f in sheet.facts)
    assert any(g.section == "function" for g in sheet.gaps)
    assert sheet.extras["uniprot"]["pdb_ids"] == ["1MWT", "1VQQ"]
    assert sheet.extras["uniprot"]["membrane"] == [(7, 24)]
    assert [f.id for f in sheet.facts][:2] == ["F1", "F2"]


def test_reviewed_entry_is_expert_reviewed():
    sheet = FactSheet("P07944")
    uniprot.collect(sheet, REVIEWED_ENTRY)
    assert sheet.facts[0].trust == Trust.EXPERT_REVIEWED
    assert any("low affinity" in f.text for f in sheet.by_section("function"))


def test_interpro_domains_sorted_with_positions():
    data = {"results": [
        {"metadata": {"accession": "IPR001460", "name": "Penicillin-binding protein, transpeptidase", "type": "domain"},
         "proteins": [{"entry_protein_locations": [{"fragments": [{"start": 346, "end": 656}]}]}]},
        {"metadata": {"accession": "IPR007887", "name": "MecA_N", "type": "domain"},
         "proteins": [{"entry_protein_locations": [{"fragments": [{"start": 34, "end": 140}]}]}]},
    ]}
    domains = interpro.parse_domains(data)
    assert [d["start"] for d in domains] == [34, 346]
    assert interpro.clean_description("<p>Binds <b>penicillin</b> [[cite:PUB1]].</p>") == "Binds penicillin ."


def test_alphafold_bands_and_stretches():
    scores = [40.0] * 25 + [95.0] * 100 + [60.0] * 8 + [92.0] * 50
    assert alphafold.band_of(95) == "very high" and alphafold.band_of(60) == "low"
    assert alphafold.uncertain_stretches(scores) == [(1, 25), (126, 133)]
    domains = [{"name": "A", "start": 30, "end": 125}, {"name": "B", "start": 134, "end": 183}]
    assert "membrane anchor" in alphafold.describe_location(1, 25, domains, [(7, 24)])
    assert "between the A and B" in alphafold.describe_location(126, 133, domains, [])


def test_alphafold_confidence_url_fallback():
    assert alphafold.confidence_url({"entryId": "AF-Q93IC2-F1", "latestVersion": 4}) == \
        "https://alphafold.ebi.ac.uk/files/AF-Q93IC2-F1-confidence_v4.json"
    assert alphafold.confidence_url({"plddtDocUrl": "https://x/y.json"}) == "https://x/y.json"


def test_pdb_parse_hides_crystal_additives():
    data = {"struct": {"title": "PBP2a with penicillin"}, "exptl": [{"method": "X-RAY DIFFRACTION"}],
            "rcsb_entry_info": {"resolution_combined": [2.45], "nonpolymer_bound_components": ["PNM", "CD", "CL"]},
            "rcsb_accession_info": {"initial_release_date": "2002-11-06T00:00:00+0000"}}
    parsed = pdb.parse_entry("1MWT", data)
    assert parsed["ligands"] == ["PNM"] and parsed["year"] == "2002" and parsed["resolution"] == 2.45


def test_string_reports_gap_instead_of_guessing(monkeypatch):
    monkeypatch.setattr(string_db, "get_json", lambda url, params=None, **kwargs: [])
    sheet = FactSheet("Q93IC2")
    string_db.collect(sheet, "Q93IC2", 1280, [])
    assert not sheet.facts
    assert sheet.gaps and "reference genome" in sheet.gaps[0].reason


def test_big_picture_for_meca_is_hand_checked_and_sourced():
    sheet = FactSheet("Q93IC2")
    assert big_picture.collect(sheet, "Q93IC2", "mecA")
    assert {f.section for f in sheet.facts} == {"organism", "society", "detect"}
    assert all(f.trust == Trust.SOURCE_REVIEWED and f.source_url.startswith("https://") for f in sheet.facts)


def test_interpro_uses_family_when_no_domains(monkeypatch):
    family_only = {"results": [{"metadata": {"accession": "IPR004764", "name": "Multidrug efflux transporter AcrB", "type": "family"},
                                "proteins": [{"entry_protein_locations": [{"fragments": [{"start": 1, "end": 1049}]}]}]}]}
    monkeypatch.setattr(interpro, "get_json", lambda url, params=None, **kwargs: family_only)
    sheet = FactSheet("P31224")
    interpro.collect(sheet, "P31224", with_descriptions=False)
    assert "family" in sheet.by_section("domains")[0].text
    assert "classifies it by family" in sheet.gaps[0].reason


def test_alphafold_does_not_say_domain_twice():
    where = alphafold.describe_location(10, 20, [{"name": "Dimerisation domain", "start": 1, "end": 50}], [])
    assert "domain domain" not in where


def test_location_sentence_is_tidy_and_never_repeats():
    assert uniprot.location_sentence(["Secreted", "Secreted, cell wall", "Secreted"]) == \
        "It is secreted (sent outside the cell) and found in the cell wall."
    assert uniprot.location_sentence(["Secreted"]) == "It is secreted: made inside the cell and sent outside it."
    assert uniprot.location_sentence(["Cytoplasm", "Cell inner membrane", "Cytoplasm"]) == \
        "It is found in the cytoplasm and the cell inner membrane."


def test_organism_filter_narrows_the_uniprot_query():
    assert uniprot.build_query("mecA", "Staphylococcus aureus") == '(mecA) AND (organism_name:"Staphylococcus aureus")'
    assert uniprot.build_query("mecA", "") == "mecA"


def test_string_links_are_labelled_by_their_evidence_not_their_score():
    """Mixed evidence means several kinds of evidence, never a single channel or a score."""
    from brief.facts import Trust
    from brief.sources.string_db import link_trust

    assert link_trust({"escore": 0.8, "score": 0.99}) == Trust.EXPERIMENTAL
    assert link_trust({"escore": 0.4, "tscore": 0.9}) == Trust.MIXED
    assert link_trust({"ascore": 0.6}) == Trust.COMPUTATIONAL
    assert link_trust({"dscore": 0.6}) == Trust.EXPERT_REVIEWED
    # Text mining alone, or a high combined score with no strong channel, states nothing.
    assert link_trust({"tscore": 0.95}) == Trust.UNSPECIFIED
    assert link_trust({"score": 0.95, "escore": 0.1, "tscore": 0.2}) == Trust.UNSPECIFIED


def test_saved_reports_use_the_agreed_vocabulary():
    """No saved fact may carry a label from before the vocabulary was agreed."""
    import json
    from pathlib import Path

    from brief.facts import LEGACY_TRUST_NAMES, Trust

    names = {t.name for t in Trust}
    for path in (Path(__file__).resolve().parent.parent / "library" / "snapshots").glob("*.json"):
        for fact in json.loads(path.read_text())["facts"]:
            assert fact["trust"] in names, f"{path.name} still uses {fact['trust']}"
            assert fact["trust"] not in LEGACY_TRUST_NAMES
