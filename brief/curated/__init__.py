"""Curated plain-language explanations that live in this repository.

Why this exists: the databases describe proteins in technical language. A beginner needs a
short, plain answer first ("what is this organism, what does this protein do, why does it
matter"), with the database wording still available underneath.

Three files, each a plain list of text written during development and reviewed by a person:

  organisms.yaml  - one summary per organism, found by NCBI taxonomy ID
  proteins.yaml   - one summary per protein, found by UniProt accession
  domains.yaml    - one sentence per InterPro entry, for the domains table
  concepts.yaml   - a small glossary; proteins.yaml says which terms belong to which protein

Rules this module keeps:
  - No AI runs in the app. These are stored sentences, read from files.
  - Every summary carries its sources and a review status: "draft" (written during
    development, not yet checked by Caro) or "verified" (checked, with a date).
    The page always shows which one it is, so a reader is never misled.
  - If no summary exists, the caller gets None and shows the database wording instead.
"""

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

FOLDER = Path(__file__).parent

DRAFT = "draft"
VERIFIED = "verified"

# Shown next to a summary so readers know how much checking it has had.
STATUS_WORDS = {
    VERIFIED: "Checked by this project's curator against the sources listed.",
    DRAFT: "Written for this project from the sources listed, not yet checked by the curator.",
}


@dataclass
class Summary:
    """One piece of curated plain-language text, with its sources and review status."""

    text: str
    sources: list[dict] = field(default_factory=list)
    status: str = DRAFT
    checked_on: str = ""
    drafted_on: str = ""
    subject: str = ""          # organism name, accession or InterPro id this is about

    @property
    def verified(self) -> bool:
        return self.status == VERIFIED

    @property
    def status_note(self) -> str:
        return STATUS_WORDS.get(self.status, STATUS_WORDS[DRAFT])

    @property
    def dated(self) -> str:
        """The date to show: when it was checked, else when it was drafted."""
        return self.checked_on or self.drafted_on


@lru_cache(maxsize=None)
def _load(name: str):
    path = FOLDER / name
    if not path.exists():
        return None
    return yaml.safe_load(path.read_text())


def _status(block: dict) -> tuple[str, str, str]:
    status = str(block.get("status") or DRAFT)
    checked = str(block.get("checked_on") or "")
    drafted = str(block.get("drafted_on") or "")
    if status == VERIFIED and not checked:
        status = DRAFT          # "verified" without a date is not verified
    return status, checked, drafted


def organism_summary(taxon_id=None, organism_name: str = "") -> Summary | None:
    """The plain-language summary for an organism, by taxonomy ID (preferred) or name."""
    entries = _load("organisms.yaml") or []
    name = (organism_name or "").strip().lower()
    for entry in entries:
        ids = [str(t) for t in entry.get("taxon_ids", [])]
        names = [str(n).lower() for n in entry.get("names", [])]
        matched = (taxon_id is not None and str(taxon_id) in ids)
        # Fall back to the name: UniProt writes strain details after the species name.
        matched = matched or any(name.startswith(n) for n in names if n)
        if matched:
            status, checked, drafted = _status(entry)
            return Summary(entry["summary"].strip(), entry.get("sources") or [],
                           status, checked, drafted, entry.get("name", ""))
    return None


def protein_summary(accession: str) -> dict | None:
    """The curated parts for one protein: what_it_does, how_it_works, why_it_matters.

    Each part comes back as a Summary, so the page can show its status and sources.
    """
    data = _load("proteins.yaml") or {}
    entry = (data.get("proteins") or {}).get((accession or "").strip())
    if not entry:
        return None
    status, checked, drafted = _status(data)
    sources = entry.get("sources") or []
    parts = {}
    for key in ("what_it_does", "how_it_works", "why_it_matters"):
        text = (entry.get(key) or "").strip()
        if text:
            parts[key] = Summary(text, sources, status, checked, drafted, accession)
    return parts or None


def key_concepts(accession: str) -> list[dict]:
    """The ideas worth knowing for one protein: [{term, plain, source, status}, ...].

    The terms come from proteins.yaml and their explanations from concepts.yaml, so the
    same explanation is reused everywhere a term appears.
    """
    entry = ((_load("proteins.yaml") or {}).get("proteins") or {}).get((accession or "").strip())
    glossary = _load("concepts.yaml") or {}
    status, checked, drafted = _status(glossary)
    found = []
    for term in (entry or {}).get("key_concepts") or []:
        meaning = (glossary.get("terms") or {}).get(term)
        if meaning:
            found.append({"term": term, "plain": meaning["plain"].strip(),
                          "source": meaning.get("source") or {}, "status": status,
                          "dated": checked or drafted})
    return found


def domain_summary(ipr: str) -> Summary | None:
    """One plain sentence about an InterPro domain, or None if we have not written one."""
    data = _load("domains.yaml") or {}
    entry = (data.get("domains") or {}).get((ipr or "").strip())
    if not entry or not entry.get("plain"):
        return None
    status, checked, drafted = _status(data)
    return Summary(entry["plain"].strip(), [{"name": f"InterPro {ipr}",
                                             "url": f"https://www.ebi.ac.uk/interpro/entry/InterPro/{ipr}/"}],
                   status, checked, drafted, ipr)


def counts() -> dict:
    """How many summaries exist, for the Methods page and the review sheet."""
    proteins = (_load("proteins.yaml") or {}).get("proteins") or {}
    domains = (_load("domains.yaml") or {}).get("domains") or {}
    terms = (_load("concepts.yaml") or {}).get("terms") or {}
    return {"organisms": len(_load("organisms.yaml") or []), "proteins": len(proteins),
            "domains": len(domains), "concepts": len(terms)}
