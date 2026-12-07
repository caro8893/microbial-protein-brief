"""InterPro: "What parts (domains) is this protein built from?"

A domain is a section of a protein that folds on its own and does one job. Different
databases give the same domain different names (the workbook found "MecA_N" in Pfam
called "Penicillin-binding protein 3-like N-terminal" in UniProt). InterPro groups all
those names under ONE stable ID (IPR...), so we always match by that ID, never by name.

Domain matches come from computer scans against expert-built family models, so they are
labelled COMPUTER_INFERRED.
"""

import html
import re

from brief.facts import FactSheet, Fact, Trust
from brief.http import get_json

API = "https://www.ebi.ac.uk/interpro/api"


def protein_page(accession: str) -> str:
    return f"https://www.ebi.ac.uk/interpro/protein/UniProt/{accession}/"


def entry_page(ipr: str) -> str:
    return f"https://www.ebi.ac.uk/interpro/entry/InterPro/{ipr}/"


def parse_domains(data: dict) -> list[dict]:
    """Turn InterPro's answer into a simple list of domains with their positions."""
    domains = []
    for result in (data or {}).get("results", []):
        meta = result.get("metadata", {})
        spans = []
        for protein in result.get("proteins", []):
            for location in protein.get("entry_protein_locations", []) or []:
                for fragment in location.get("fragments", []):
                    spans.append((fragment.get("start"), fragment.get("end")))
        if not spans:
            continue
        domains.append({
            "ipr": meta.get("accession"),
            "name": meta.get("name") if isinstance(meta.get("name"), str) else (meta.get("name") or {}).get("name"),
            "type": meta.get("type"),
            "start": min(s for s, _ in spans),
            "end": max(e for _, e in spans),
        })
    return sorted(domains, key=lambda d: (d["start"], -(d["end"] - d["start"])))


def clean_description(raw: str, max_chars: int = 600) -> str:
    """InterPro descriptions contain HTML and citation tags; strip them to plain text."""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = re.sub(r"\[\[cite:[^\]]+\]\]", "", text)
    text = html.unescape(re.sub(r"\s+", " ", text)).strip()
    return text[:max_chars].rsplit(" ", 1)[0] + "..." if len(text) > max_chars else text


def fetch_description(ipr: str) -> str | None:
    data = get_json(f"{API}/entry/interpro/{ipr}/")
    descriptions = ((data or {}).get("metadata", {}) or {}).get("description") or []
    if descriptions:
        first = descriptions[0]
        return clean_description(first.get("text", "") if isinstance(first, dict) else str(first))
    return None


def collect(sheet: FactSheet, accession: str, with_descriptions: bool = True) -> None:
    data = get_json(f"{API}/entry/interpro/protein/uniprot/{accession}/", params={"page_size": 50})
    domains = [d for d in parse_domains(data) if d["type"] == "domain"]
    source = f"InterPro {accession}"
    url = protein_page(accession)

    if not domains:
        sheet.add_gap("domains", source, "InterPro lists no domains for this protein.")
        return

    sheet.add(Fact("domains",
                   f"InterPro finds {len(domains)} domain(s) in this protein: "
                   + "; ".join(f"{d['name']} (amino acids {d['start']}-{d['end']})" for d in domains) + ".",
                   source, url, Trust.COMPUTER_INFERRED,
                   hint="Open the 'Domains' row under the protein bar to see the coloured blocks."))

    for d in domains:
        description = fetch_description(d["ipr"]) if with_descriptions else None
        if description:
            sheet.add(Fact("domains", f"{d['name']} ({d['ipr']}): {description}",
                           f"InterPro {d['ipr']}", entry_page(d["ipr"]), Trust.EXPERT_REVIEWED,
                           hint="The 'Description' section explains what this domain does."))

    sheet.extras["domains"] = domains
