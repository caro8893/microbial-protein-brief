"""Search: turn what a reader typed into a clear list of candidate proteins.

Why this file exists: gene names are shared. Typing "mecA" into UniProt returns many
"Adapter protein MecA" entries and, in our tests, not the MRSA resistance protein PBP2a
at all. So the search combines two lists and labels them honestly:

  1. Featured library matches: proteins from this site's curated library whose label,
     gene, name or accession matches. Listed first for convenience and clearly marked
     as "featured", because being in our library does not make them the right match.
  2. UniProt matches: everything UniProt returned, with exact gene or protein-name
     matches moved to the top, and featured duplicates removed.

Rules (agreed with Caro):
  - An exact UniProt accession (e.g. P37958) always wins: we show just that entry.
  - The organism filter applies to both lists.
  - Nothing UniProt returned is dropped, except exact duplicates of a featured entry.
  - Partial matches need at least 3 letters, so "a" does not match every protein.
"""

import re

FEATURED = "featured"
UNIPROT = "uniprot"


def words(text: str | None) -> set[str]:
    """Split a label like "PBP2a (mecA), reviewed entry" into lower-case words."""
    return set(re.findall(r"[a-z0-9][a-z0-9\-]*", (text or "").lower()))


def organism_matches(organism_filter: str, *organisms: str | None) -> bool:
    wanted = organism_filter.strip().lower()
    return not wanted or any(wanted in (o or "").lower() for o in organisms)


def match_strength(query: str, accession: str, gene: str | None, name: str | None, label: str = "") -> int:
    """How well a protein matches the query: 3 exact, 2 whole word, 1 partial, 0 none."""
    q = query.strip().lower()
    if not q:
        return 0
    exact = {accession.lower(), (gene or "").lower(), (name or "").lower(), label.lower()}
    if q in exact:
        return 3
    if len(q) < 2:  # a single letter only counts as an exact match
        return 0
    if q in words(label) | words(name) | words(gene):
        return 2
    if len(q) >= 3 and q in f"{label} {name or ''} {gene or ''}".lower():  # partial, not for tiny queries
        return 1
    return 0


def featured_matches(query: str, organism: str, entries: list[dict], snapshot_info) -> list[dict]:
    """Featured library proteins matching the query (and organism filter), best first.

    `snapshot_info(accession)` returns the saved UniProt summary for an entry (or None),
    so we can match on its real gene and protein name, not only on our label.
    """
    found = []
    for e in entries:
        info = snapshot_info(e["accession"]) or {}
        strength = match_strength(query, e["accession"], info.get("gene"), info.get("name"), e["label"])
        if strength and organism_matches(organism, e.get("organism"), info.get("organism")):
            found.append({
                "accession": e["accession"],
                "name": info.get("name") or e["label"],
                "gene": info.get("gene"),
                "organism": info.get("organism") or e.get("organism"),
                "length": info.get("length"),
                "reviewed": bool(info.get("reviewed")),
                "label": e["label"],
                "origin": FEATURED,
                "strength": strength,
            })
    return sorted(found, key=lambda c: -c["strength"])  # stable: keeps library order within a strength


def rank_uniprot(query: str, live: list[dict]) -> list[dict]:
    """Keep every UniProt result; move exact gene / protein-name matches to the top."""
    ranked = []
    for position, c in enumerate(live):
        strength = match_strength(query, c["accession"], c.get("gene"), c.get("name"))
        ranked.append({**c, "origin": UNIPROT, "strength": strength, "position": position})
    return sorted(ranked, key=lambda c: (-(c["strength"] == 3), c["position"]))


def combine(query: str, organism: str, featured: list[dict], live: list[dict]) -> list[dict]:
    """Featured matches first (labelled), then UniProt matches without duplicates."""
    featured_ids = {c["accession"] for c in featured}
    # UniProt already applied the organism filter on its side, so nothing else is removed here.
    return featured + [c for c in rank_uniprot(query, live) if c["accession"] not in featured_ids]


def filter_entries(entries: list[dict], text: str) -> list[dict]:
    """Narrow a list of featured proteins by a word the reader typed.

    This only filters what is already on the page (label, gene, organism, accession and the
    curator's note). It never calls a database, so it cannot invent a match.
    """
    needle = text.strip().lower()
    if not needle:
        return entries
    def haystack(entry: dict) -> str:
        parts = [entry.get(k, "") for k in ("label", "gene", "organism", "accession", "why", "category")]
        return " ".join(str(p) for p in parts).lower()
    return [e for e in entries if needle in haystack(e)]
