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

from . import curated
from .facts import FactSheet, Trust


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
    """Checked text counts as hand-checked; an unchecked draft gets its own label."""
    return Trust.HAND_CHECKED if summary.verified else Trust.CURATED_DRAFT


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
        Trust.EXPERT_REVIEWED if info.get("reviewed") else Trust.COMPUTER_INFERRED,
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
    hand_checked = [f for f in sheet.by_section("organism") if f.trust == Trust.HAND_CHECKED]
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
        parts.append(f"{len(pdb_ids)} lab-measured structure{'s' if len(pdb_ids) != 1 else ''} "
                     f"in the PDB (for example {pdb_ids[0]})")
        sources.append({"name": f"PDB {pdb_ids[0]}", "url": f"https://www.rcsb.org/structure/{pdb_ids[0]}"})
        trust = Trust.LAB_MEASURED
    if plddt:
        mean = sum(plddt) / len(plddt)
        parts.append(f"an AlphaFold prediction with an average confidence (pLDDT) of {mean:.0f} out of 100")
        sources.append({"name": f"AlphaFold DB {sheet.accession}",
                        "url": f"https://alphafold.ebi.ac.uk/entry/{sheet.accession}"})
        trust = trust or Trust.AI_PREDICTED
    if not parts:
        return _missing(question, "No lab-measured structure in the PDB and no AlphaFold model "
                                  "were found for this entry.")
    joined = " and ".join(parts)
    return Line(question, f"There {'is' if len(parts) == 1 else 'are'} {joined}.", trust,
                sources, sheet.retrieved_on)


def quick_answer(sheet: FactSheet) -> list[Line]:
    """The Overview box: what this is, the organism, what it does, why it matters, shape."""
    return [identity_line(sheet), organism_line(sheet), function_line(sheet),
            importance_line(sheet), location_line(sheet), structure_line(sheet)]


def function_explainer(sheet: FactSheet) -> list[Line]:
    """The top of the Biological function tab: the job, the mechanism, the location."""
    return [function_line(sheet), mechanism_line(sheet), location_line(sheet)]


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
    for d in sheet.extras.get("domains") or []:
        summary = curated.domain_summary(d["ipr"])
        rows.append({
            "ipr": d["ipr"],
            "name": d.get("name") or d["ipr"],
            "start": d["start"],
            "end": d["end"],
            "length": d["end"] - d["start"] + 1,
            "plain": summary.text if summary else "",
            "plain_status": summary.status if summary else "",
            "plain_note": summary.status_note if summary else "",
            "original": originals.get(d["ipr"], ""),
            "url": f"https://www.ebi.ac.uk/interpro/entry/InterPro/{d['ipr']}/",
        })
    return rows
