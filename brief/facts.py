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
    """How a fact was produced. Shown to readers so they know how much to rely on it."""

    LAB_MEASURED = "Lab-measured"            # e.g. an X-ray structure in the PDB
    EXPERT_REVIEWED = "Expert-reviewed"      # e.g. a reviewed (Swiss-Prot) UniProt entry
    HAND_CHECKED = "Hand-checked source"     # e.g. CDC / WHO facts we verified ourselves
    COMPUTER_INFERRED = "Computer-inferred"  # e.g. an unreviewed UniProt entry, domain scans
    AI_PREDICTED = "AI-predicted"            # e.g. an AlphaFold structure
    CURATED_DRAFT = "Project draft"          # plain-language text written for this project,
                                             # from the sources shown, not yet curator-checked
    TEXT_MINED = "Mixed evidence"        # e.g. STRING links partly from reading papers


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
    retrieved: str = ""  # the date we fetched it (or hand-checked it), e.g. "2026-12-07"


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
        sheet.facts = [Fact(**{**f, "trust": Trust[f["trust"]]}) for f in data["facts"]]
        sheet.gaps = [Gap(**g) for g in data["gaps"]]
        return sheet

    @property
    def retrieved_on(self) -> str:
        """The date the database facts were fetched (the newest date on any fact)."""
        dates = [f.retrieved for f in self.facts if f.trust != Trust.HAND_CHECKED]
        return max(dates) if dates else today()


def today() -> str:
    return datetime.date.today().isoformat()
