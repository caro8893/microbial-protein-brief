"""STRING: "Which other proteins does this one work with?"

STRING predicts partners from several kinds of evidence: lab experiments, genes that sit
next to each other on the chromosome, genes that appear together across species, and
text mining (software that reads abstracts). Each link is labelled by the evidence that
actually supports it: experimental when experiments carry it, mixed evidence when several
channels do, computational when only a computed channel does, and "evidence type
unspecified" when no single channel is strong enough to name.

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


CHANNELS = {"escore": "experiments", "dscore": "curated databases", "nscore": "gene neighbourhood",
            "fscore": "gene fusion", "pscore": "co-occurrence across species",
            "ascore": "co-expression", "tscore": "text mining"}
CHANNEL_MIN = 0.3          # below this a channel is too weak to name as evidence

# Which label one channel on its own earns. Text mining is deliberately absent: a link
# carried only by software reading abstracts has no evidence type we can state.
CHANNEL_TRUST = {
    "experiments": Trust.EXPERIMENTAL,
    "curated databases": Trust.EXPERT_REVIEWED,
    "gene neighbourhood": Trust.COMPUTATIONAL,
    "gene fusion": Trust.COMPUTATIONAL,
    "co-occurrence across species": Trust.COMPUTATIONAL,
    "co-expression": Trust.COMPUTATIONAL,
}


def strong_channels(link: dict) -> list[str]:
    """The kinds of evidence that actually carry one partner link."""
    return [word for key, word in CHANNELS.items() if (link.get(key) or 0) >= CHANNEL_MIN]


def evidence_words(link: dict) -> str:
    """Name the strongest kinds of evidence behind one partner link."""
    return ", ".join(strong_channels(link)) or "weak combined evidence"


def link_trust(link: dict) -> Trust:
    """Label one STRING link by the evidence behind it, never by its score alone.

    Mixed evidence is only used when more than one kind of evidence is present. A single
    channel earns that channel's own label, and a link nothing supports strongly enough
    is left unspecified rather than filed under a label it has not earned.
    """
    if (link.get("escore") or 0) >= 0.7:
        return Trust.EXPERIMENTAL
    channels = strong_channels(link)
    if len(channels) > 1:
        return Trust.MIXED
    if len(channels) == 1:
        return CHANNEL_TRUST.get(channels[0], Trust.UNSPECIFIED)
    return Trust.UNSPECIFIED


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
        trust = link_trust(link)
        sheet.add(Fact("partners",
                       f"STRING reports a functional association with {link.get('preferredName_B')} (combined score "
                       f"{link.get('score', 0):.2f} on a 0-1 scale), based mainly on {evidence_words(link)}. "
                       "A functional association means the proteins likely contribute to a shared function; "
                       "it does not necessarily mean they physically bind.",
                       f"STRING {string_id}", network_page(string_id), trust,
                       hint="Line colours show the evidence type; the legend is below the network."))
