"""Turn a FactSheet into a report, using fixed templates (no AI).

Why templates instead of AI? Every sentence in the report is a fact we fetched, shown
with its source link, evidence label and retrieval date. The tool adds no claims of its
own, but the databases themselves can contain errors, so evidence labels matter.
If a database has no answer, the report says so (a "gap").

Two outputs:
  - to_markdown(): the whole report as a Markdown text file, for Copy/Download.
  - suggested_prompt(): a ready-made instruction a reader can paste into their own
    AI assistant (Claude, ChatGPT...) together with the report.
"""

from .education import DATABASES, SECTION_INTROS, TRUST_EXPLAINED
from .facts import FactSheet, Trust
from .sections import SECTIONS

DISCLAIMER = "For learning and research, not for treatment decisions."
TOOL_NAME = "Microbial Protein Brief"


def title_of(sheet: FactSheet) -> str:
    info = sheet.extras.get("uniprot", {})
    name = info.get("name") or sheet.accession
    gene = info.get("gene")
    return f"{name} ({gene})" if gene else name


def sections_with_content(sheet: FactSheet):
    """Yield (key, heading, intro, facts, gaps) for every section that has something to show."""
    for key, heading, _question in SECTIONS:
        facts = sheet.by_section(key)
        gaps = [g for g in sheet.gaps if g.section == key]
        if facts or gaps:
            yield key, heading, SECTION_INTROS.get(key, ""), facts, gaps


def to_markdown(sheet: FactSheet) -> str:
    info = sheet.extras.get("uniprot", {})
    lines = [
        f"# {title_of(sheet)}",
        "",
        f"- **UniProt accession:** {sheet.accession}",
        f"- **Organism:** {info.get('organism', 'unknown')}",
        f"- **Length:** {info.get('length', '?')} amino acids",
        f"- **Database facts retrieved:** {sheet.retrieved_on}",
        f"- **Made with:** {TOOL_NAME} (database records laid out with templates; no AI-generated text)",
        "",
        f"> {DISCLAIMER}",
        "",
    ]
    for _key, heading, intro, facts, gaps in sections_with_content(sheet):
        lines += [f"## {heading}", "", f"_{intro}_", ""]
        for f in facts:
            lines.append(f"- **[{f.id}]** {f.text}  ")
            lines.append(f"  _{f.trust.value} · [{f.source_name}]({f.source_url}) · retrieved {f.retrieved}_")
        for g in gaps:
            lines.append(f"- **Gap ({g.source_name}):** {g.reason}")
        lines.append("")

    lines += ["## Evidence labels", ""]
    lines += [f"- **{Trust[name].value}:** {meaning}" for name, meaning in TRUST_EXPLAINED.items()]
    lines += ["", "## Data sources and licences", ""]
    lines += [f"- **{name}** ({d['url']}): {d['license']}" for name, d in DATABASES.items()]
    lines += ["- Public-health context notes cite CDC, WHO and CARD pages directly; follow each link for their terms.", ""]
    return "\n".join(lines)


# The five ways a reader can carry a report into their own AI assistant. Each one is a
# fixed instruction; the report itself is added underneath by prompt_for(). Nothing is sent
# anywhere by this tool: the reader copies the text into their own account.
PROMPT_CHOICES = [
    ("Explain this protein to a beginner",
     "Explain this protein in plain language to someone new to microbiology. Define the terms "
     "you use, and build up from what the organism is to what this protein does for it."),
    ("Understand its documented biological function",
     "Walk me through this protein's documented function and mechanism, step by step. Separate "
     "what the records state from what is inferred, and name the evidence for each step."),
    ("Interpret its structure and domains",
     "Explain this protein's domains and 3D structure: what each domain does, how the parts fit "
     "together, and how much weight an experimentally determined structure deserves next to an AI prediction."),
    ("Evaluate its scientific evidence and limitations",
     "Assess the evidence in this report. Which statements rest on experimental evidence, which "
     "are expert-reviewed, which are computational annotation or AI-predicted, and what is "
     "missing? Tell me where "
     "the report is weakest and what I would need to check it."),
    ("Create a study guide and review questions",
     "Turn this report into a study guide: the key points in order, a short glossary, and eight "
     "review questions with answers, each tied to the fact ids it comes from."),
]

# Where a reader can paste the prompt. These are ordinary sign-in pages, not APIs.
ASSISTANTS = [("Claude", "https://claude.ai/new"),
              ("ChatGPT", "https://chatgpt.com/"),
              ("Gemini", "https://gemini.google.com/app")]


def prompt_for(sheet: FactSheet, choice: str = "") -> str:
    """A ready-to-paste prompt: the chosen task, the shared ground rules, then the report."""
    task = next((text for label, text in PROMPT_CHOICES if label == choice), "")
    info = sheet.extras.get("uniprot", {})
    header = (f"{task}\n\n" if task else "")
    return (
        header
        + f"The protein is {title_of(sheet)} (UniProt {sheet.accession}) from "
        + f"{info.get('organism', 'an organism the record does not name')}"
        + (f", NCBI taxon {info['taxon_id']}" if info.get("taxon_id") else "")
        + ". The fact sheet below was built from public databases on "
        + f"{sheet.retrieved_on}. Each fact has an id like [F3], an evidence label and a "
          "source link.\n\n"
        "Please:\n"
        "1. Use only these facts. If my question is not covered by them, say so clearly "
        "instead of guessing.\n"
        "2. Cite the fact ids you use, and keep each fact's evidence label in mind: "
        "experimental evidence and expert-reviewed carry more weight than computational annotation, "
        "AI-predicted or project-draft text.\n"
        "3. Keep the retrieval dates in view: database records change.\n"
        "4. End with two or three questions I could explore next, and which database I would "
        "check for each.\n\n"
        "---\n\n"
        + to_markdown(sheet)
    )


def suggested_prompt(sheet: FactSheet) -> str:
    """Instructions for the reader's own AI, so it stays as careful as this report."""
    return (
        f"Below is a fact sheet about the protein {title_of(sheet)} (UniProt {sheet.accession}), "
        "built from public databases. Each fact has an id like [F3], an evidence label and a source link.\n\n"
        "Please:\n"
        "1. Explain this protein to me in plain language, citing the fact ids you use.\n"
        "2. Use only these facts. If my question is not covered by them, say so clearly instead of guessing.\n"
        "3. Point out which facts rest on experimental evidence or expert review, and which are "
        "predicted or computational annotation, and what that means for how much to trust them.\n"
        "4. Suggest two or three questions I could explore next, and which database I would check for each.\n\n"
        "---\n\n"
        + to_markdown(sheet)
    )
