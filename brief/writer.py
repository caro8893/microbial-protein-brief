"""Step 1 of the AI part: the WRITER turns the fact sheet into readable sentences.

The rule that makes this tool different from asking a chatbot:
  the writer may ONLY use the numbered facts we collected (F1, F2, ...),
  and every sentence must say which facts it used.

That way every sentence can be traced back to a database link, and the checker
(checker.py) can test it.
"""

from .ai import ask_for_json
from .facts import FactSheet
from .sections import SECTIONS

SYSTEM = """You write short, plain-language protein briefs for learners: students, teachers, \
and people moving into biotech. You are given a numbered list of facts collected from \
scientific databases. Rules:
1. Use ONLY the given facts. Do not add anything from your own knowledge, even if you are sure it is true.
2. Every sentence must cite the fact ids it relies on, and must say nothing the cited facts do not support.
3. Write for a reader with high-school biology. Explain a technical word briefly the first time it appears, \
using only wording the facts support or a plain everyday paraphrase.
4. Keep each section to 1-4 sentences. Skip a section if there are no facts for it.
5. Keep the trust level honest: say "predicted" for AI-predicted or computer-inferred facts, \
and never present them as lab measurements."""

SCHEMA = {
    "type": "object",
    "properties": {
        "sections": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "section": {"type": "string", "enum": [key for key, _, _ in SECTIONS]},
                    "sentences": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "text": {"type": "string"},
                                "fact_ids": {"type": "array", "items": {"type": "string"}},
                            },
                            "required": ["text", "fact_ids"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["section", "sentences"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["sections"],
    "additionalProperties": False,
}


def facts_as_text(sheet: FactSheet) -> str:
    """Lay the facts out as a numbered list the AI can read, grouped by section."""
    lines = []
    for key, heading, question in SECTIONS:
        facts = sheet.by_section(key)
        if not facts:
            continue
        lines.append(f"\n## {key}: {heading} ({question})")
        for f in facts:
            lines.append(f"[{f.id}] ({f.trust.value}) {f.text}")
    return "\n".join(lines)


def write_draft(sheet: FactSheet, client=None) -> list[dict]:
    """Ask Claude for a draft. Returns a list of {section, sentences:[{text, fact_ids}]}."""
    prompt = (
        f"Protein accession: {sheet.accession}\n"
        f"Facts:\n{facts_as_text(sheet)}\n\n"
        "Write the brief section by section, in the order given."
    )
    answer = ask_for_json(SYSTEM, prompt, SCHEMA, effort="medium", client=client)
    return answer["sections"]
