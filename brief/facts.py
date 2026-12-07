"""What a "fact" is in this tool.

Every piece of information the brief uses is stored as a Fact. A Fact always carries:
  - the statement itself, in plain words
  - the website it came from, with a direct link
  - a trust label: HOW that fact was produced (measured in a lab, checked by an expert,
    filled in by a computer rule, or predicted by AI)

The AI writer is only allowed to use these Facts, and the checker compares every
sentence it writes back against them. That is the core idea of the whole project.
"""

from dataclasses import dataclass, field
from enum import Enum


class Trust(str, Enum):
    """How a fact was produced. Shown to readers so they know how much to rely on it."""

    LAB_MEASURED = "Lab-measured"            # e.g. an X-ray structure in the PDB
    EXPERT_REVIEWED = "Expert-reviewed"      # e.g. a reviewed (Swiss-Prot) UniProt entry
    HAND_CHECKED = "Hand-checked source"     # e.g. CDC / WHO facts we verified ourselves
    COMPUTER_INFERRED = "Computer-inferred"  # e.g. an unreviewed UniProt entry, domain scans
    AI_PREDICTED = "AI-predicted"            # e.g. an AlphaFold structure
    TEXT_MINED = "Text-mined / mixed"        # e.g. STRING links partly from reading papers


@dataclass
class Fact:
    """One statement the brief is allowed to use."""

    section: str       # which part of the brief it belongs to, e.g. "structure"
    text: str          # the statement, in plain words
    source_name: str   # e.g. "UniProt Q93IC2"
    source_url: str    # a direct link a reader can click to check it
    trust: Trust       # how it was produced
    hint: str = ""     # optional "where to look" tip for readers who click the link
    id: str = ""       # filled in later (F1, F2, ...) so sentences can cite it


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
        self.facts.append(fact)

    def add_gap(self, section: str, source_name: str, reason: str) -> None:
        self.gaps.append(Gap(section, source_name, reason))

    def by_section(self, section: str) -> list[Fact]:
        return [f for f in self.facts if f.section == section]
