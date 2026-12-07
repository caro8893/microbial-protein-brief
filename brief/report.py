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
    lines += ["- Hand-checked notes cite CDC, WHO and CARD pages directly; follow each link for their terms.", ""]
    return "\n".join(lines)


def suggested_prompt(sheet: FactSheet) -> str:
    """Instructions for the reader's own AI, so it stays as careful as this report."""
    return (
        f"Below is a fact sheet about the protein {title_of(sheet)} (UniProt {sheet.accession}), "
        "built from public databases. Each fact has an id like [F3], an evidence label and a source link.\n\n"
        "Please:\n"
        "1. Explain this protein to me in plain language, citing the fact ids you use.\n"
        "2. Use only these facts. If my question is not covered by them, say so clearly instead of guessing.\n"
        "3. Point out which facts are lab-measured or expert-reviewed, and which are predicted or "
        "computer-inferred, and what that means for how much to trust them.\n"
        "4. Suggest two or three questions I could explore next, and which database I would check for each.\n\n"
        "---\n\n"
        + to_markdown(sheet)
    )
