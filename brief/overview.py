"""The "quick answer": a few plain sentences at the top of a report.

Why: a reader who is new to a protein needs the gist before the evidence. This module
assembles that gist with fixed rules (no AI) from two kinds of material only:

  1. facts already collected from the databases (brief/facts.py), and
  2. curated plain-language text stored in this repository (brief/curated/).

Every line it produces carries where it came from, an evidence label and a date, exactly
like any other fact. When neither source has an answer, the line says so instead of
guessing, so a reader can never mistake a missing answer for a found one.
"""

from dataclasses import dataclass, field

from . import curated, library
from .facts import FactSheet, Trust


# Colours for the domain diagram and the table dots, in order. Dark enough for white text.
DOMAIN_COLOURS = ["#2f7f7a", "#4a6fa5", "#7d5ba6", "#9c6b3f", "#3f7d53", "#8a4f6d"]


@dataclass
class Line:
    """One line of the quick answer."""

    question: str                     # e.g. "What does it do?"
    text: str                         # the answer, or the reason there is none
    trust: Trust | None = None        # None means "nothing found" (a gap)
    sources: list[dict] = field(default_factory=list)   # [{name, url}, ...]
    retrieved: str = ""
    fact_ids: list[str] = field(default_factory=list)   # [F3] ids this line rests on
    note: str = ""                    # review status, for curated text

    @property
    def missing(self) -> bool:
        return self.trust is None


def _curated_trust(summary: curated.Summary) -> Trust:
    """Text reviewed against its sources; text still awaiting that review says so."""
    return Trust.SOURCE_REVIEWED if summary.verified else Trust.PENDING_REVIEW


def _from_curated(question: str, summary: curated.Summary, extra_sources=()) -> Line:
    return Line(question, summary.text, _curated_trust(summary),
                list(summary.sources) + list(extra_sources),
                summary.dated, [], summary.status_note)


def _from_facts(question: str, facts: list, limit: int = 2) -> Line | None:
    """Fall back to the database wording when no curated text exists."""
    if not facts:
        return None
    chosen = facts[:limit]
    return Line(question, " ".join(f.text.rstrip(".") + "." for f in chosen), chosen[0].trust,
                [{"name": f.source_name, "url": f.source_url} for f in chosen],
                chosen[0].retrieved, [f.id for f in chosen],
                "Wording from the database record, shortened to the first entries.")


def _missing(question: str, reason: str) -> Line:
    return Line(question, reason)


def identity_line(sheet: FactSheet) -> Line:
    """What this protein is: name, gene, organism and size, from the UniProt entry."""
    info = sheet.extras.get("uniprot", {})
    name = info.get("name") or sheet.accession
    gene = f" (gene {info['gene']})" if info.get("gene") else ""
    organism = info.get("organism") or "an organism UniProt does not name"
    length = f"{info['length']} amino acids long" if info.get("length") else "of unknown length"
    reviewed = ("a reviewed (Swiss-Prot) entry, manually annotated by UniProt curators"
                if info.get("reviewed") else
                "an unreviewed (TrEMBL) entry, annotated automatically")
    identity = sheet.by_section("identity")
    return Line(
        "What is this protein?",
        f"{name}{gene} from {organism}. It is {length}, and UniProt {sheet.accession} is {reviewed}.",
        Trust.EXPERT_REVIEWED if info.get("reviewed") else Trust.COMPUTATIONAL,
        [{"name": f"UniProt {sheet.accession}",
          "url": f"https://www.uniprot.org/uniprotkb/{sheet.accession}/entry"}],
        identity[0].retrieved if identity else sheet.retrieved_on,
        [f.id for f in identity],
    )


def organism_line(sheet: FactSheet) -> Line:
    """What the organism is, in plain words, from a curated note."""
    info = sheet.extras.get("uniprot", {})
    question = "What is this organism?"
    summary = curated.organism_summary(info.get("taxon_id"), info.get("organism", ""))
    if summary:
        taxon = info.get("taxon_id")
        extra = ([{"name": f"NCBI Taxonomy {taxon}",
                   "url": f"https://www.ncbi.nlm.nih.gov/Taxonomy/Browser/wwwtax.cgi?id={taxon}"}]
                 if taxon else [])
        return _from_curated(question, summary, extra)
    hand_checked = [f for f in sheet.by_section("organism") if f.trust == Trust.SOURCE_REVIEWED]
    return _from_facts(question, hand_checked) or _missing(
        question,
        f"No checked plain-language summary of {info.get('organism', 'this organism')} exists yet. "
        "Organism descriptions are only shown once a person has checked them against sources "
        "such as the CDC or WHO, so this is left empty rather than guessed.")


def function_line(sheet: FactSheet) -> Line:
    question = "What does it do?"
    summary = (curated.protein_summary(sheet.accession) or {}).get("what_it_does")
    if summary:
        return _from_curated(question, summary, [
            {"name": f"UniProt {sheet.accession}",
             "url": f"https://www.uniprot.org/uniprotkb/{sheet.accession}/entry"}])
    return _from_facts(question, sheet.by_section("function"), limit=1) or _missing(
        question, "UniProt has no function description for this entry, and no curated summary "
                  "has been written for it yet.")


def mechanism_line(sheet: FactSheet) -> Line:
    question = "How does it work?"
    summary = (curated.protein_summary(sheet.accession) or {}).get("how_it_works")
    if summary:
        return _from_curated(question, summary, [
            {"name": f"UniProt {sheet.accession}",
             "url": f"https://www.uniprot.org/uniprotkb/{sheet.accession}/entry"}])
    return _from_facts(question, sheet.by_section("function"), limit=2) or _missing(
        question, "No curated explanation of the mechanism has been written for this protein, "
                  "and UniProt has no function description to fall back on.")


def importance_line(sheet: FactSheet) -> Line:
    question = "Why does it matter?"
    summary = (curated.protein_summary(sheet.accession) or {}).get("why_it_matters")
    if summary:
        return _from_curated(question, summary)
    society = sheet.by_section("society")
    return _from_facts(question, society) or _missing(
        question, "No checked note on this protein's public-health or scientific importance "
                  "exists yet, so this is left empty rather than guessed.")


_SMALL_WORDS = {"the", "a", "an", "of", "and", "or", "in", "on", "to", "for", "as", "is", "are",
                "it", "its", "this", "that", "with", "by", "from", "which", "also", "them",
                "they", "their", "has", "have", "was", "were", "be", "been", "but", "not"}


def _says_the_same(note: str, already_shown: str) -> bool:
    """True when the selection note would only repeat what Why it matters already says."""
    def words(text: str) -> set:
        return {w.strip(".,;:()\"'").lower() for w in text.split()} - _SMALL_WORDS - {""}

    note_words = words(note)
    if not note_words:
        return True
    return len(note_words & words(already_shown)) / len(note_words) >= 0.6


def relevance_line(sheet: FactSheet) -> Line | None:
    """Why this protein is in the featured library: its educational relevance.

    The wording and the selection criteria come from library/featured.yaml. They are
    written and reviewed by people, so they carry a review status like any other text
    written for this project, and they link the published lists the criteria rest on.
    """
    entry = library.entry_for(sheet.accession)
    if not entry or not entry.get("why"):
        return None
    published = library.selection_sources()
    sources = [{"name": basis, "url": published[basis]}
               for basis in entry.get("basis", []) if basis in published]
    criteria = ", ".join(entry.get("basis", [])) or "educational relevance"
    text = entry["why"]
    if _says_the_same(text, importance_line(sheet).text):
        # Why it matters already says this, so only the selection criteria are added.
        text = f"Selected for the featured library under: {criteria}."
    return Line("Why is it in the featured library?", text, Trust.PENDING_REVIEW,
                sources, library.catalogue_date(), [],
                f"Selection criteria: {criteria}. Awaiting scientific review.")


def location_line(sheet: FactSheet) -> Line:
    question = "Where is it in the cell?"
    places = [f for f in sheet.by_section("location") if "cross the membrane" not in f.text]
    return _from_facts(question, places, limit=2) or _missing(
        question, "UniProt gives no subcellular location for this entry.")


def structure_line(sheet: FactSheet) -> Line:
    """Whether anyone has seen this protein's shape, measured or predicted."""
    info = sheet.extras.get("uniprot", {})
    pdb_ids = info.get("pdb_ids") or []
    plddt = sheet.extras.get("plddt") or []
    question = "Do we know its 3D shape?"
    sources, parts, trust = [], [], None
    if pdb_ids:
        parts.append(f"{len(pdb_ids)} experimentally determined structure{'s' if len(pdb_ids) != 1 else ''} "
                     f"in the PDB (for example {pdb_ids[0]})")
        sources.append({"name": f"PDB {pdb_ids[0]}", "url": f"https://www.rcsb.org/structure/{pdb_ids[0]}"})
        trust = Trust.EXPERIMENTAL
    if plddt:
        mean = sum(plddt) / len(plddt)
        parts.append(f"an AlphaFold prediction with an average confidence (pLDDT) of {mean:.0f} out of 100")
        sources.append({"name": f"AlphaFold DB {sheet.accession}",
                        "url": f"https://alphafold.ebi.ac.uk/entry/{sheet.accession}"})
        trust = trust or Trust.AI_PREDICTED
    if not parts:
        return _missing(question, "No experimentally determined structure in the PDB and no AlphaFold model "
                                  "were found for this entry.")
    joined = " and ".join(parts)
    return Line(question, f"There {'is' if len(parts) == 1 else 'are'} {joined}.", trust,
                sources, sheet.retrieved_on)


def quick_answer(sheet: FactSheet) -> list[Line]:
    """The Overview box: what this is, the organism, what it does, why it matters, shape."""
    return [identity_line(sheet), organism_line(sheet), function_line(sheet),
            importance_line(sheet), location_line(sheet), structure_line(sheet)]


def at_a_glance(sheet: FactSheet) -> Line:
    """One short paragraph for the top of the Overview: what this protein is and does."""
    line = function_line(sheet)
    if line.missing:
        return line
    info = sheet.extras.get("uniprot", {})
    where = location_line(sheet)
    extra = "" if where.missing else f" {where.text.rstrip('.')}."
    organism = info.get("organism")
    opening = f"From {organism}. " if organism else ""
    return Line(line.question, f"{opening}{line.text.rstrip('.')}.{extra}", line.trust,
                line.sources + ([] if where.missing else where.sources),
                line.retrieved, line.fact_ids + where.fact_ids, line.note)


def overview_panel(sheet: FactSheet) -> dict:
    """Everything the Overview tab shows, in the order Caro asked for.

    glance / organism / importance are Lines; concepts is the small glossary for this
    protein. Nothing here is generated at run time: it is the collected facts plus the
    curated text in brief/curated/.
    """
    return {"glance": at_a_glance(sheet),
            "organism": organism_line(sheet),
            "importance": importance_line(sheet),
            "relevance": relevance_line(sheet),
            "concepts": curated.key_concepts(sheet.accession)}


def function_explainer(sheet: FactSheet) -> list[Line]:
    """The Biological function tab: the mechanism and where it happens.

    "What does it do?" stays on the Overview, so the two tabs do not repeat each other.
    """
    return [mechanism_line(sheet), location_line(sheet)]


def domain_table(sheet: FactSheet) -> list[dict]:
    """One row per InterPro domain: what it does in plain words, plus InterPro's own text.

    Returns rows with: ipr, name, start, end, length, plain (curated sentence or ""),
    plain_status, original (InterPro's description, or ""), url.
    """
    originals = {}
    for fact in sheet.by_section("domains"):
        for row in sheet.extras.get("domains") or []:
            marker = f"({row['ipr']}): "
            if marker in fact.text:
                originals[row["ipr"]] = fact.text.split(marker, 1)[1]
    rows = []
    for number, d in enumerate(sheet.extras.get("domains") or [], start=1):
        summary = curated.domain_summary(d["ipr"])
        status = summary.status if summary else ""
        rows.append({
            "number": number,
            "colour": DOMAIN_COLOURS[(number - 1) % len(DOMAIN_COLOURS)],
            "ipr": d["ipr"],
            "name": d.get("name") or d["ipr"],
            "start": d["start"],
            "end": d["end"],
            "length": d["end"] - d["start"] + 1,
            "plain": summary.text if summary else "",
            "plain_status": status,
            "plain_note": summary.status_note if summary else "",
            # What a reader should make of the row: the match itself is computational.
            "evidence": ("InterPro match (computational annotation) · plain wording source-reviewed"
                         if status == curated.VERIFIED else
                         "InterPro match (computational annotation) · plain wording is pending review"
                         if status else
                         "InterPro match (computer-inferred) · InterPro's own wording"),
            "original": originals.get(d["ipr"], ""),
            "url": f"https://www.ebi.ac.uk/interpro/entry/InterPro/{d['ipr']}/",
        })
    return rows


DOMAIN_CAVEAT = (
    "Domain assignments are computer-inferred matches to InterPro signatures. What a domain "
    "family does in general does not establish what this particular protein does, and a role "
    "described as possible stays possible here."
)
