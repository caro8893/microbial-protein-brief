"""PDB: "Has anyone measured this protein's real 3D shape?"

The Protein Data Bank stores shapes measured in a lab (X-ray crystallography, cryo-EM,
NMR). These are measurements, so they get the EXPERIMENTAL label. We take the list of
PDB IDs from the UniProt entry, then ask the RCSB PDB for details about each one.
"""

from brief.facts import FactSheet, Fact, Trust
from brief.http import get_json

API = "https://data.rcsb.org/rest/v1/core/entry"
MAX_STRUCTURES = 5  # keep the brief short; the rest are linked from UniProt

# Small molecules that are usually leftovers from the crystal recipe, not biology.
COMMON_ADDITIVES = {"HOH", "CL", "NA", "K", "SO4", "GOL", "EDO", "PEG", "CD", "MG", "ZN", "CA", "ACT", "PO4", "DMS"}


def entry_page(pdb_id: str) -> str:
    return f"https://www.rcsb.org/structure/{pdb_id}"


def parse_entry(pdb_id: str, data: dict) -> dict:
    info = data.get("rcsb_entry_info", {}) or {}
    resolution = (info.get("resolution_combined") or [None])[0]
    ligands = info.get("nonpolymer_bound_components") or []
    return {
        "id": pdb_id,
        "title": (data.get("struct") or {}).get("title", ""),
        "method": ((data.get("exptl") or [{}])[0]).get("method", "unknown method"),
        "resolution": resolution,
        "year": ((data.get("rcsb_accession_info") or {}).get("initial_release_date") or "")[:4],
        "ligands": [l for l in ligands if l not in COMMON_ADDITIVES],
    }


def collect(sheet: FactSheet, pdb_ids: list[str]) -> None:
    if not pdb_ids:
        sheet.add_gap("structure", "PDB", "No experimentally determined 3D structure is linked to this UniProt entry.")
        return

    structures = []
    for pdb_id in pdb_ids[:MAX_STRUCTURES]:
        data = get_json(f"{API}/{pdb_id}")
        if not data:
            continue
        s = parse_entry(pdb_id, data)
        structures.append(s)
        resolution = f" at {s['resolution']:.2f} Å resolution" if s["resolution"] else ""
        bound = (f" Bound small molecules: {', '.join(s['ligands'])}." if s["ligands"] else "")
        sheet.add(Fact("structure",
                       f"PDB {pdb_id} ({s['year']}) is an experimentally determined structure by {s['method'].lower()}{resolution}: \"{s['title']}\".{bound}",
                       f"PDB {pdb_id}", entry_page(pdb_id), Trust.EXPERIMENTAL,
                       hint="Title, method and resolution are at the top; ligands are under 'Small Molecules'."))

    if len(pdb_ids) > MAX_STRUCTURES:
        sheet.add(Fact("structure", f"{len(pdb_ids)} structures are linked in total; the first {MAX_STRUCTURES} are summarised here.",
                       "UniProt", f"https://www.uniprot.org/uniprotkb/{sheet.accession}/entry#structure", Trust.EXPERIMENTAL))
    sheet.extras["structures"] = structures
