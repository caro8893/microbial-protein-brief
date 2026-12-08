"""Write a review sheet of every curated summary, for Caro to check.

Run it with:   python scripts/review_sheet.py [output.md]

The sheet lists each plain-language summary in brief/curated/ with its sources and its
current review status. Nothing in the app changes until the YAML files are edited: to
accept a set of summaries, set `status: verified` and a `checked_on` date in that file.
No internet is used.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from brief import curated, library  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("review_sheet.md")


def sources_line(sources) -> str:
    return " · ".join(f"[{s['name']}]({s['url']})" for s in sources) or "(no extra source)"


def main() -> None:
    counts = curated.counts()
    lines = [
        "# Review sheet: plain-language summaries",
        "",
        "Everything below was drafted for this project from the sources listed. Nothing here",
        "is shown as checked until you say so. While a file's status is `draft`, the app",
        "labels its text **Project draft**; once a file says `status: verified` with a",
        "`checked_on` date, the same text is labelled **Hand-checked source**.",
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
        for key, heading in [("what_it_does", "What it does"),
                             ("how_it_works", "How it works"),
                             ("why_it_matters", "Why it matters")]:
            if entry.get(key):
                lines += [f"- **{heading}:** {entry[key].strip()}"]
        lines += ["", f"Sources (besides UniProt {accession}): "
                      f"{sources_line(entry.get('sources') or [])}", ""]

    lines += ["## InterPro domains (brief/curated/domains.yaml)", "",
              "| InterPro | Plain sentence |", "|---|---|"]
    domains = (curated._load("domains.yaml") or {}).get("domains") or {}
    for ipr, entry in sorted(domains.items()):
        url = f"https://www.ebi.ac.uk/interpro/entry/InterPro/{ipr}/"
        lines.append(f"| [{ipr}]({url}) | {entry['plain']} |")
    lines.append("")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(f"Wrote {OUT} ({len(lines)} lines)")


if __name__ == "__main__":
    main()
