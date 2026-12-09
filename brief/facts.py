"""What a "fact" is in this tool.

Every piece of information the brief uses is stored as a Fact. A Fact always carries:
  - the statement itself, in plain words
  - the website it came from, with a direct link
  - a trust label: HOW that fact was produced (measured in a lab, checked by an expert,
    filled in by a computer rule, or predicted by AI)

The report shows every Fact with its source, label and date, and nothing else.
The tool adds no claims of its own; how far to trust each one is shown by its label.
"""

import datetime
from dataclasses import asdict, dataclass, field
from enum import Enum


class Trust(str, Enum):
    """How a fact was produced. Shown to readers so they know how much to rely on it.

    Eight labels, agreed for this project. The last one, "Evidence not specified", is not a
    claim about the evidence: it marks a statement whose source does not say enough for its
    supporting evidence to be classified. Such a statement still shows its database source,
    any confidence score or evidence channels it came with, and its retrieval date.

    Evidence type (how something was found out) is separate from database curation (who
    checked the record) and from this project's own editorial review. A fact can be, for
    example, computational in origin and still sit in an expert-reviewed database; the
    label names the strongest thing that can honestly be said about this statement.
    """

    EXPERIMENTAL = "Experimental evidence"       # e.g. a measured structure in the PDB
    EXPERT_REVIEWED = "Expert-reviewed"          # e.g. a reviewed (Swiss-Prot) UniProt entry
    SOURCE_REVIEWED = "Source-reviewed"          # project text reviewed against its sources
    COMPUTATIONAL = "Computational annotation"   # annotation rules, signature matches
    AI_PREDICTED = "AI-predicted"                # e.g. an AlphaFold structure
    PENDING_REVIEW = "Pending scientific review"  # project text awaiting that review
    MIXED = "Mixed evidence"                     # several kinds of evidence together
    UNSPECIFIED = "Evidence not specified"       # the source does not say what supports it


# Labels used by snapshots saved before the vocabulary was agreed, so old files still load.
LEGACY_TRUST_NAMES = {
    "LAB_MEASURED": Trust.EXPERIMENTAL,
    "HAND_CHECKED": Trust.SOURCE_REVIEWED,
    "COMPUTER_INFERRED": Trust.COMPUTATIONAL,
    "CURATED_DRAFT": Trust.PENDING_REVIEW,
    "TEXT_MINED": Trust.MIXED,
}


def read_trust(name: str) -> Trust:
    """The Trust a saved file names, old spellings included."""
    return LEGACY_TRUST_NAMES.get(name) or Trust[name]


@dataclass
class Fact:
    """One statement the brief is allowed to use."""

    section: str       # which part of the brief it belongs to, e.g. "structure"
    text: str          # the statement, in plain words
    source_name: str   # e.g. "UniProt Q93IC2"
    source_url: str    # a direct link a reader can click to check it
    trust: Trust       # how it was produced
    hint: str = ""     # optional "where to look" tip for readers who click the link
    id: str = ""       # filled in later (F1, F2, ...) so a reader can point to it
    retrieved: str = ""  # the date we fetched it (or checked it by hand), e.g. "2026-12-07"


@dataclass
class Gap:
    """Something we looked for but could not find. Reported honestly, never guessed."""

    section: str
    source_name: str
    reason: str


@dataclass
class FactSheet:
    """Everything collected about one protein."""

    accession: str
    facts: list[Fact] = field(default_factory=list)
    gaps: list[Gap] = field(default_factory=list)
    extras: dict = field(default_factory=dict)  # numbers for charts, e.g. AlphaFold scores

    def add(self, fact: Fact) -> None:
        fact.id = f"F{len(self.facts) + 1}"
        fact.retrieved = fact.retrieved or today()
        self.facts.append(fact)

    def add_gap(self, section: str, source_name: str, reason: str) -> None:
        self.gaps.append(Gap(section, source_name, reason))

    def by_section(self, section: str) -> list[Fact]:
        return [f for f in self.facts if f.section == section]

    # Saving and loading, so the Featured Library can keep ready-made reports as files.
    def to_dict(self) -> dict:
        return {
            "accession": self.accession,
            "facts": [{**asdict(f), "trust": f.trust.name} for f in self.facts],
            "gaps": [asdict(g) for g in self.gaps],
            "extras": self.extras,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FactSheet":
        sheet = cls(data["accession"], extras=data.get("extras", {}))
        sheet.facts = [Fact(**{**f, "trust": read_trust(f["trust"])}) for f in data["facts"]]
        sheet.gaps = [Gap(**g) for g in data["gaps"]]
        return sheet

    @property
    def retrieved_on(self) -> str:
        """The date the database facts were fetched (the newest date on any fact)."""
        dates = [f.retrieved for f in self.facts if f.trust != Trust.SOURCE_REVIEWED]
        return max(dates) if dates else today()


def today() -> str:
    return datetime.date.today().isoformat()
