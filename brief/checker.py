"""Step 2 of the AI part: the CHECKER tests every sentence the writer produced.

Why a second step? AI writers sometimes "fill in" things that sound right but
are not in the sources. So we check each sentence in two ways:

  1. A simple code check (no AI): does the sentence cite at least one fact, and do
     those fact ids really exist? If not, it is removed.
  2. An AI check: a separate request reads each sentence next to ONLY the facts it
     cites and decides: supported, partly supported, or not supported.

Sentences that are "not supported" are removed and listed so the reader can see
what was taken out. "Partly supported" ones are kept but flagged.
"""

from dataclasses import dataclass, field

from .ai import ask_for_json
from .facts import FactSheet

SYSTEM = """You are a strict fact checker. For each numbered sentence you get the facts it cites. \
Decide whether the cited facts support the sentence.
- "supported": everything the sentence claims is stated in, or a faithful plain-language paraphrase of, the cited facts.
- "partly": the main point is supported, but some detail goes beyond the cited facts.
- "unsupported": the main claim is not in the cited facts, or contradicts them.
Judge only against the cited facts, not your own knowledge. Give a one-sentence reason."""

SCHEMA = {
    "type": "object",
    "properties": {
        "verdicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "number": {"type": "integer"},
                    "verdict": {"type": "string", "enum": ["supported", "partly", "unsupported"]},
                    "reason": {"type": "string"},
                },
                "required": ["number", "verdict", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["verdicts"],
    "additionalProperties": False,
}


@dataclass
class CheckedSentence:
    section: str
    text: str
    fact_ids: list[str]
    verdict: str          # "supported", "partly" or "unsupported"
    reason: str = ""


@dataclass
class CheckedBrief:
    kept: list[CheckedSentence] = field(default_factory=list)
    removed: list[CheckedSentence] = field(default_factory=list)

    def section(self, key: str) -> list[CheckedSentence]:
        return [s for s in self.kept if s.section == key]


def flatten(draft: list[dict]) -> list[CheckedSentence]:
    """Turn the writer's nested answer into one flat list of sentences."""
    return [
        CheckedSentence(part["section"], s["text"].strip(), list(s["fact_ids"]), verdict="")
        for part in draft
        for s in part["sentences"]
        if s["text"].strip()
    ]


def code_check(sentences: list[CheckedSentence], sheet: FactSheet) -> tuple[list, list]:
    """Check 1, no AI needed: every sentence must cite real fact ids."""
    known = {f.id for f in sheet.facts}
    ok, removed = [], []
    for s in sentences:
        s.fact_ids = [i for i in s.fact_ids if i in known]
        if s.fact_ids:
            ok.append(s)
        else:
            s.verdict, s.reason = "unsupported", "Cited no fact from the databases."
            removed.append(s)
    return ok, removed


def ai_check(sentences: list[CheckedSentence], sheet: FactSheet, client=None) -> None:
    """Check 2: ask Claude to judge each sentence against only the facts it cites."""
    if not sentences:
        return
    by_id = {f.id: f for f in sheet.facts}
    blocks = []
    for n, s in enumerate(sentences, start=1):
        cited = "\n".join(f"   [{i}] {by_id[i].text}" for i in s.fact_ids)
        blocks.append(f"Sentence {n}: {s.text}\n Cited facts:\n{cited}")
    answer = ask_for_json(SYSTEM, "\n\n".join(blocks), SCHEMA, effort="high", client=client)
    verdicts = {v["number"]: v for v in answer["verdicts"]}
    for n, s in enumerate(sentences, start=1):
        v = verdicts.get(n)
        # If the checker skipped a sentence, we treat it as not checked = not trusted.
        s.verdict = v["verdict"] if v else "unsupported"
        s.reason = v["reason"] if v else "The checker gave no verdict for this sentence."


def check_draft(draft: list[dict], sheet: FactSheet, client=None) -> CheckedBrief:
    sentences, removed = code_check(flatten(draft), sheet)
    ai_check(sentences, sheet, client=client)
    brief = CheckedBrief(removed=removed)
    for s in sentences:
        (brief.removed if s.verdict == "unsupported" else brief.kept).append(s)
    return brief
