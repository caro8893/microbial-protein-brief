"""Live end-to-end check against the real databases (needs internet).

Run it with:   python scripts/live_check.py
(or press "Run workflow" on "Live database check" under GitHub's Actions tab).

It searches for mecA, builds the full report for Q93IC2 from all five databases, then
opens the web page and builds the same report through it. It prints what it found
so a person can read the results, and fails loudly if something important breaks.
The automatic tests in tests/ never touch the internet; this script is the live check.
"""

import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brief.collect import build_factsheet  # noqa: E402
from brief.sources import uniprot  # noqa: E402

problems = []


def check(ok: bool, message: str) -> None:
    print(("  OK   " if ok else "  FAIL ") + message)
    if not ok:
        problems.append(message)


print("1. UniProt search for 'mecA'")
hits = uniprot.find_candidates("mecA")
for h in hits[:6]:
    print(f"     {h['accession']} | {h['name']} | {h['organism']} | {h['length']} aa | reviewed={h['reviewed']}")
check(bool(hits), f"search returned {len(hits)} matches")
check(len({h["name"] for h in hits}) > 1, "several different proteins share the name (name trap is visible)")

if "organism" in inspect.signature(uniprot.find_candidates).parameters:
    print("2. Same search filtered to Staphylococcus aureus")
    filtered = uniprot.find_candidates("mecA", organism="Staphylococcus aureus")
    check(bool(filtered) and all("Staphylococcus aureus" in h["organism"] for h in filtered),
          f"{len(filtered)} matches, all S. aureus")
else:
    print("2. Organism filter: not on this branch (skipped)")

print("3. Full report for Q93IC2 from all five databases")
sheet = build_factsheet("Q93IC2")
sections = {}
for f in sheet.facts:
    sections[f.section] = sections.get(f.section, 0) + 1
print("     facts per section:", sections)
for g in sheet.gaps:
    print(f"     gap: [{g.section}] {g.source_name}: {g.reason[:110]}")
info = sheet.extras.get("uniprot", {})
check(info.get("gene") == "mecA" and "Staphylococcus aureus" in info.get("organism", ""), "UniProt identity: mecA, S. aureus")
check(info.get("length") == 668, f"length is 668 aa (got {info.get('length')})")
check(sections.get("domains", 0) >= 1 and len(sheet.extras.get("domains", [])) == 3, "InterPro: 3 domains")
check(sections.get("structure", 0) >= 1, "PDB: lab structures found")
check(bool(sheet.extras.get("plddt")) and len(sheet.extras["plddt"]) == 668, "AlphaFold: 668 confidence scores")
check(any(g.section == "partners" for g in sheet.gaps) or sections.get("partners"), "STRING: answered (data or honest gap)")
check(not any("could not be reached" in g.reason or "does not understand" in g.reason for g in sheet.gaps),
      "no outage or parsing gaps")
check(all(f.source_url.startswith("https://") and f.retrieved for f in sheet.facts), "every fact has an https link and a date")

print("4. Web page: search and build the report through the app")
from streamlit.testing.v1 import AppTest  # noqa: E402

at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=120).run()
home = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption]
                + [h.proto.body for h in at.get("html")])
check("Discover the proteins behind microbial life" in home
      and "featured organisms" in home, "the home page shows the hero and the live counts")
check(all(n in home for n in ("Cellular Machinery", "Protein Structure")),
      "the home page offers the topic entry points")
at.text_input[0].input("Q93IC2")
submit = [b for b in at.button if b.label in ("Search",)]
(submit[0].click() if submit else at).run()
open_buttons = [b for b in at.button if b.label == "View report"]
check(bool(open_buttons), "the search results offered a View report button for Q93IC2")
if open_buttons:
    open_buttons[0].click().run()
check(not at.exception, f"page ran without errors {at.exception or ''}")
text = " ".join([m.value for m in at.markdown] + [c.value for c in at.caption]
                + [h.proto.body for h in at.get("html")])
check("Q93IC2" in text and "PDB" in text, "report shown with PDB facts")
check("At a glance" in text and "The organism" in text and "Key concepts" in text,
      "the plain-language overview is shown on the report")
check("Explore with AI" in text, "the Explore with AI tab is offered")
check(any(b.label.startswith("\u2190 Back") for b in at.button), "the open report offers a way back")
check(not any(b.label == "View report" for b in at.button),
      "the result list is replaced by the report")
if at.tabs:
    print("     tabs:", [t.label for t in at.tabs])

try:
    from brief import library, search as search_rules
except ImportError:
    search_rules = None
if search_rules:
    print("5. Proteins that share a name: mecA, PBP2a, Q93IC2, P37958")

    def matches(query, organism=""):
        if uniprot.ACCESSION_PATTERN.match(query.upper()):
            return [{**c, "origin": "uniprot"} for c in uniprot.find_candidates(query)]
        feat = search_rules.featured_matches(query, organism, library.all_entries(), library.snapshot_summary)
        return search_rules.combine(query, organism, feat, uniprot.find_candidates(query, organism=organism))

    for query, organism in [("mecA", ""), ("mecA", "Staphylococcus aureus"), ("PBP2a", ""), ("Q93IC2", ""), ("P37958", "")]:
        found = matches(query, organism)
        print(f"   '{query}'" + (f" + organism '{organism}'" if organism else "") + f": {len(found)} results")
        for c in found[:5]:
            print(f"     {c['origin']:8} {c['accession']} | {c['name']} | {c['gene']} | {c['organism']} | {c['length']} aa")
        tops = [c["accession"] for c in found]
        if query == "mecA":
            check(tops[:2] == ["Q93IC2", "P07944"] and all(c["origin"] == "featured" for c in found[:2]),
                  f"mecA{' (S. aureus)' if organism else ''}: PBP2a entries first, labelled featured")
            check(any(c["origin"] == "uniprot" and "Adapter" in (c["name"] or "") for c in found),
                  "the adapter MecA proteins are still listed")
        if query == "PBP2a":
            check(set(tops[:2]) == {"Q93IC2", "P07944"}, "PBP2a: both PBP2a entries first")
        if query == "Q93IC2":
            check(tops == ["Q93IC2"], "Q93IC2: exactly that entry")
        if query == "P37958":
            check(tops == ["P37958"] and "Adapter" in found[0]["name"] and "subtilis" in found[0]["organism"],
                  "P37958: exactly the B. subtilis adapter MecA, not PBP2a")

print("\nRESULT:", "all checks passed" if not problems else f"{len(problems)} problem(s): {problems}")
sys.exit(1 if problems else 0)
