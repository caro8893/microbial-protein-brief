"""STRING: "Which other proteins does this one work with?"

STRING predicts partners from several kinds of evidence: lab experiments, genes that sit
next to each other on the chromosome, genes that appear together across species, and
text mining (software that reads abstracts). Because it mixes these, links are labelled
TEXT_MINED unless experiments back them strongly.

Important lesson from the workbook: STRING keeps ONE reference genome per species. For
Staphylococcus aureus that genome is a non-resistant strain without mecA, so STRING has
nothing for PBP2a. When that happens we report the gap and explain why, never guess.
"""

from brief.facts import FactSheet, Fact, Trust
from brief.http import get_json

API = "https://string-db.org/api/json"
CALLER = "microbial-protein-brief"
MIN_SCORE = 400        # STRING's "medium confidence" cut-off (scores go 0-1000)
MAX_PARTNERS = 5


def network_page(string_id: str) -> str:
    return f"https://string-db.org/network/{string_id}"


def evidence_words(link: dict) -> str:
    """Name the strongest kinds of evidence behind one partner link."""
    kinds = {"escore": "experiments", "dscore": "curated databases", "nscore": "gene neighbourhood",
             "fscore": "gene fusion", "pscore": "co-occurrence across species",
             "ascore": "co-expression", "tscore": "text mining"}
    strong = [word for key, word in kinds.items() if (link.get(key) or 0) >= 0.3]
    return ", ".join(strong) or "weak combined evidence"


def collect(sheet: FactSheet, accession: str, taxon_id: int | None, string_ids: list[str]) -> None:
    source = "STRING"
    # Best case: UniProt already tells us the STRING ID.
    string_id = string_ids[0] if string_ids else None
    species = string_id.split(".")[0] if string_id else taxon_id

    if not string_id and taxon_id:
        found = get_json(f"{API}/get_string_ids",
                         params={"identifiers": accession, "species": taxon_id, "limit": 1, "caller_identity": CALLER},
                         not_found=(400, 404))  # STRING answers 400 for species it doesn't cover
        if found:
            string_id = found[0].get("stringId")

    if not string_id:
        sheet.add_gap("partners", source,
                      "STRING has no entry for this protein. STRING keeps one reference genome per species; "
                      "if that strain lacks the gene (for example, mecA is missing from non-resistant S. aureus strains), "
                      "there is no partner data.")
        return

    partners = get_json(f"{API}/interaction_partners",
                        params={"identifiers": string_id, "species": species, "limit": MAX_PARTNERS,
                                "required_score": MIN_SCORE, "caller_identity": CALLER}) or []
    if not partners:
        sheet.add_gap("partners", f"STRING {string_id}", "STRING lists no partners above medium confidence.")
        return

    for link in partners:
        trust = Trust.LAB_MEASURED if (link.get("escore") or 0) >= 0.7 else Trust.TEXT_MINED
        sheet.add(Fact("partners",
                       f"STRING reports a functional association with {link.get('preferredName_B')} (combined score "
                       f"{link.get('score', 0):.2f} on a 0-1 scale), based mainly on {evidence_words(link)}. "
                       "A functional association means the proteins likely contribute to a shared function; "
                       "it does not necessarily mean they physically bind.",
                       f"STRING {string_id}", network_page(string_id), trust,
                       hint="Line colours show the evidence type; the legend is below the network."))
