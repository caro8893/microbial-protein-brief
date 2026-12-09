"""Write a review sheet of every curated summary, for Caro to check.

Run it with:   python scripts/review_sheet.py [output.md]

The sheet lists each plain-language summary in brief/curated/ with its sources and its
current review status. Nothing in the app changes until the YAML files are edited: to
accept a set of summaries, set `status: verified` and a `checked_on` date in that file.
No internet is used.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from brief import curated, library  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("review_sheet.md")


def sources_line(sources) -> str:
    return " · ".join(f"[{s['name']}]({s['url']})" for s in sources) or "(no extra source)"


# Words that promise more than a database record usually supports. They are not banned:
# the sheet lists them so a person decides whether the claim is carried by the sources.
STRONG_WORDS = ["always", "never", "every", "proves", "proven", "guarantees", "ensures",
                "eliminates", "cures", "prevents", "the only", "all strains", "all bacteria",
                "is the cause of", "definitely", "certainly", "undoubtedly"]


def flag(text: str) -> list[str]:
    lowered = text.lower()
    return [word for word in STRONG_WORDS if re.search(rf"\b{re.escape(word)}\b", lowered)]


def flagged_section() -> list[str]:
    """Wording and sourcing worth a second look, found by a simple word check."""
    lines = ["## Points to check", "",
             "Found automatically: strong wording that may claim more than the sources do, and",
             "entries whose only source is the protein's own UniProt record. Nothing here is",
             "necessarily wrong; each one needs a person's judgement.", ""]
    found = False
    for entry in curated._load("organisms.yaml") or []:
        words = flag(entry["summary"])
        if words:
            found = True
            lines.append(f"- **{entry['name']}** (organism): strong wording "
                         f"({', '.join(words)}) — check it against {sources_line(entry['sources'])}.")
    proteins = (curated._load("proteins.yaml") or {}).get("proteins") or {}
    for accession, entry in proteins.items():
        for key in ("what_it_does", "how_it_works", "why_it_matters"):
            words = flag(entry.get(key) or "")
            if words:
                found = True
                lines.append(f"- **{accession}** ({key.replace('_', ' ')}): strong wording "
                             f"({', '.join(words)}).")
        if not (entry.get("sources") or []):
            found = True
            lines.append(f"- **{accession}**: the UniProt entry is its only source; a second "
                         "reference would make the claims easier to check.")
    for ipr, entry in sorted(((curated._load("domains.yaml") or {}).get("domains") or {}).items()):
        words = flag(entry["plain"])
        if words:
            found = True
            lines.append(f"- **{ipr}** (domain): strong wording ({', '.join(words)}) for a "
                         "computational annotation.")
    if not found:
        lines.append("- Nothing flagged by the word check.")
    lines += ["", "Known limits of this check: it looks at wording only. It cannot tell whether a",
              "statement is supported by its sources, so the sections above still need reading.", ""]
    return lines


def main() -> None:
    counts = curated.counts()
    lines = [
        "# Review sheet: plain-language summaries",
        "",
        "Everything below was drafted for this project from the sources listed. Nothing here",
        "is shown as checked until you say so. While a file's status is `draft`, the app",
        "labels its text **Pending scientific review**; once a file says `status: verified` with a",
        "`checked_on` date, the same text is labelled **Source-reviewed**.",
        "",
        f"Counts: {counts['organisms']} organisms, {counts['proteins']} proteins, "
        f"{counts['domains']} InterPro domains.",
        "",
        "## Organisms (brief/curated/organisms.yaml)",
        "",
    ]
    for entry in curated._load("organisms.yaml") or []:
        lines += [f"### {entry['name']} (taxon {', '.join(str(t) for t in entry['taxon_ids'])})",
                  "", entry["summary"].strip(), "",
                  f"Sources: {sources_line(entry.get('sources') or [])}", ""]

    lines += ["## Proteins (brief/curated/proteins.yaml)", ""]
    labels = {e["accession"]: e["label"] for e in library.all_entries()}
    data = (curated._load("proteins.yaml") or {}).get("proteins") or {}
    for accession, entry in data.items():
        lines += [f"### {labels.get(accession, accession)} ({accession})", ""]
        for key, heading in [("what_it_does", "What it does (shown on Overview, At a glance)"),
                             ("how_it_works", "How it works (shown on Biological function)"),
                             ("why_it_matters", "Why it matters (shown on Overview)")]:
            if entry.get(key):
                lines += [f"- **{heading}:** {entry[key].strip()}"]
        if entry.get("key_concepts"):
            lines += [f"- **Key concepts shown:** {', '.join(entry['key_concepts'])}"]
        lines += ["", f"Sources (besides UniProt {accession}): "
                      f"{sources_line(entry.get('sources') or [])}", ""]

    lines += ["## Key concepts glossary (brief/curated/concepts.yaml)", "",
              "| Term | Plain explanation | Source |", "|---|---|---|"]
    for term, entry in sorted((curated._load("concepts.yaml") or {}).get("terms", {}).items()):
        source = entry.get("source") or {}
        link = f"[{source.get('name', 'source')}]({source['url']})" if source.get("url") else "—"
        lines.append(f"| {term} | {entry['plain'].strip()} | {link} |")
    lines.append("")

    lines += ["## InterPro domains (brief/curated/domains.yaml)", "",
              "| InterPro | Plain sentence |", "|---|---|"]
    domains = (curated._load("domains.yaml") or {}).get("domains") or {}
    for ipr, entry in sorted(domains.items()):
        url = f"https://www.ebi.ac.uk/interpro/entry/InterPro/{ipr}/"
        lines.append(f"| [{ipr}]({url}) | {entry['plain']} |")
    lines.append("")

    lines += flagged_section()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
