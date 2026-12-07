"""UniProt: "What is this protein, and what does it do?"

UniProt is the main catalogue of proteins. We use it twice:
  1. find_candidates(): turn whatever the user typed (a name, gene or accession) into
     a list of possible proteins, so the user can pick the right one. This avoids the
     "mecA" trap from the workbook, where one gene name meant two different proteins.
  2. collect(): read one entry and turn it into Facts, plus the IDs we need to follow
     links to the other databases (PDB IDs, the organism's taxon number, etc.).

Reviewed entries (Swiss-Prot) were checked by a human curator, so their facts get the
EXPERT_REVIEWED label. Unreviewed entries (TrEMBL) were filled in by computer rules, so
their facts get COMPUTER_INFERRED.
"""

import re

from brief.facts import FactSheet, Fact, Trust
from brief.http import get_json

API = "https://rest.uniprot.org/uniprotkb"
ACCESSION_PATTERN = re.compile(r"^[OPQ][0-9][A-Z0-9]{3}[0-9]$|^[A-NR-Z][0-9]([A-Z][A-Z0-9]{2}[0-9]){1,2}$")


def entry_page(accession: str) -> str:
    """The human-friendly web page for an entry (what readers click)."""
    return f"https://www.uniprot.org/uniprotkb/{accession}/entry"


# ---------------------------------------------------------------------------
# Small readers: each one pulls one thing out of UniProt's "boxes inside boxes".
# They work on both reviewed and unreviewed entries, which store names differently.
# ---------------------------------------------------------------------------

def protein_name(entry: dict) -> str:
    description = entry.get("proteinDescription", {})
    if "recommendedName" in description:
        return description["recommendedName"]["fullName"]["value"]
    if description.get("submissionNames"):
        return description["submissionNames"][0]["fullName"]["value"]
    return "Unnamed protein"


def gene_name(entry: dict) -> str | None:
    genes = entry.get("genes") or []
    if genes and "geneName" in genes[0]:
        return genes[0]["geneName"]["value"]
    return None


def is_reviewed(entry: dict) -> bool:
    return "reviewed (Swiss-Prot)" in entry.get("entryType", "") and "unreviewed" not in entry.get("entryType", "")


def comment_texts(entry: dict, comment_type: str) -> list[str]:
    """All written notes of one type, e.g. FUNCTION or MISCELLANEOUS."""
    texts = []
    for comment in entry.get("comments", []):
        if comment.get("commentType") == comment_type:
            texts += [t["value"] for t in comment.get("texts", []) if t.get("value")]
    return texts


def locations(entry: dict) -> list[str]:
    """Where in the cell the protein sits (stored differently from other notes)."""
    places = []
    for comment in entry.get("comments", []):
        if comment.get("commentType") == "SUBCELLULAR LOCATION":
            for loc in comment.get("subcellularLocations", []):
                value = loc.get("location", {}).get("value")
                if value and value not in places:
                    places.append(value)
    return places


def location_sentence(places: list[str]) -> str:
    """Turn UniProt location terms into one readable sentence, without repeats.

    UniProt sometimes combines terms, e.g. "Secreted, cell wall" (sent out of the cell
    and attached to the cell wall). We split those, drop repeats, and treat "Secreted"
    as an action rather than a place, so we never write "found in the secreted".
    """
    secreted = False
    spots: list[str] = []
    for value in places:
        for part in value.split(","):
            part = part.strip().lower()
            if not part:
                continue
            if part == "secreted":
                secreted = True
            elif part not in spots:
                spots.append(part)
    where = " and ".join(f"the {spot}" for spot in spots)
    if secreted and spots:
        return f"It is secreted (sent outside the cell) and found in {where}."
    if secreted:
        return "It is secreted: made inside the cell and sent outside it."
    return f"It is found in {where}."


def transmembrane_regions(entry: dict) -> list[tuple[int, int]]:
    regions = []
    for feature in entry.get("features", []):
        if feature.get("type") == "Transmembrane":
            loc = feature.get("location", {})
            regions.append((loc.get("start", {}).get("value"), loc.get("end", {}).get("value")))
    return regions


def cross_references(entry: dict, database: str) -> list[dict]:
    """Links out to another database, e.g. all the PDB structures."""
    return [x for x in entry.get("uniProtKBCrossReferences", []) if x.get("database") == database]


# ---------------------------------------------------------------------------
# Step 1: find the right protein
# ---------------------------------------------------------------------------

def build_query(query: str, organism: str = "") -> str:
    """The UniProt search text. An optional organism narrows the matches, e.g. "Staphylococcus aureus"."""
    organism = organism.strip().replace('"', "")
    return f'({query}) AND (organism_name:"{organism}")' if organism else query


def find_candidates(query: str, limit: int = 10, organism: str = "") -> list[dict]:
    """Return possible matches for what the user typed, best first.

    Each candidate is a short summary: accession, name, gene, organism, length, reviewed.
    If the user typed an exact accession we just return that one entry (the organism
    filter is not needed then, because an accession is already unique).
    """
    query = query.strip()
    if ACCESSION_PATTERN.match(query.upper()):
        entry = get_json(f"{API}/{query.upper()}.json")
        return [summarise(entry)] if entry else []

    data = get_json(
        f"{API}/search",
        params={
            "query": build_query(query, organism),
            "fields": "accession,protein_name,gene_names,organism_name,organism_id,length,reviewed",
            "format": "json",
            "size": limit,
        },
    )
    return [summarise(entry) for entry in (data or {}).get("results", [])]


def summarise(entry: dict) -> dict:
    return {
        "accession": entry["primaryAccession"],
        "name": protein_name(entry),
        "gene": gene_name(entry),
        "organism": entry.get("organism", {}).get("scientificName", "?"),
        "length": entry.get("sequence", {}).get("length"),
        "reviewed": is_reviewed(entry),
    }


# ---------------------------------------------------------------------------
# Step 2: turn one entry into Facts
# ---------------------------------------------------------------------------

def fetch_entry(accession: str) -> dict | None:
    return get_json(f"{API}/{accession}.json")


def collect(sheet: FactSheet, entry: dict) -> None:
    """Add UniProt facts to the fact sheet, and remember IDs for the other sources."""
    accession = entry["primaryAccession"]
    url = entry_page(accession)
    source = f"UniProt {accession}"
    trust = Trust.EXPERT_REVIEWED if is_reviewed(entry) else Trust.COMPUTER_INFERRED
    review_word = ("reviewed (Swiss-Prot): it has been manually annotated by UniProt curators" if is_reviewed(entry)
                   else "unreviewed (TrEMBL): it was annotated automatically and has not been manually reviewed")

    name = protein_name(entry)
    organism = entry.get("organism", {}).get("scientificName", "an unknown organism")
    length = entry.get("sequence", {}).get("length")
    gene = gene_name(entry)

    sheet.add(Fact("identity",
                   f"{name} is a protein from {organism}, {length} amino acids long"
                   + (f", made by the {gene} gene" if gene else "") + ".",
                   source, url, trust, hint="The name, gene and organism are at the top of the page."))
    sheet.add(Fact("identity",
                   f"The UniProt entry {accession} is {review_word}.",
                   source, url, trust, hint="A gold star next to the title means 'reviewed'."))

    for text in comment_texts(entry, "FUNCTION"):
        sheet.add(Fact("function", text, source, url, trust, hint="See the 'Function' section."))
    for text in comment_texts(entry, "MISCELLANEOUS") + comment_texts(entry, "INDUCTION"):
        sheet.add(Fact("function", text, source, url, trust))
    if not comment_texts(entry, "FUNCTION"):
        sheet.add_gap("function", source, "This entry has no written FUNCTION note.")

    places = locations(entry)
    if places:
        sheet.add(Fact("location", location_sentence(places), source, url, trust,
                       hint="See 'Subcellular location'."))
    for start, end in transmembrane_regions(entry):
        sheet.add(Fact("location",
                       f"A short stretch from amino acid {start} to {end} is predicted to cross the membrane, anchoring the protein.",
                       source, url, Trust.COMPUTER_INFERRED, hint="See 'Topology' under Subcellular location."))

    # Remember what the other sources need. These are IDs, not facts for the reader.
    sheet.extras["uniprot"] = {
        "accession": accession,
        "name": name,
        "gene": gene,
        "organism": organism,
        "taxon_id": entry.get("organism", {}).get("taxonId"),
        "length": length,
        "reviewed": is_reviewed(entry),
        "sequence": entry.get("sequence", {}).get("value", ""),
        "membrane": transmembrane_regions(entry),
        "pdb_ids": [x["id"] for x in cross_references(entry, "PDB")],
        "string_ids": [x["id"] for x in cross_references(entry, "STRING")],
    }
