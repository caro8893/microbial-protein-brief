"""One-off: move the saved reports to the agreed evidence vocabulary.

Run once, on 2026-12-09, when the seven evidence classifications were settled. It only
rewrites the label on each saved fact. Statements, source names, links, retrieval dates
and gaps are left exactly as they were, so nothing is re-fetched and no date moves.

Two things happen here:
  1. The old label names are renamed (LAB_MEASURED -> EXPERIMENTAL, and so on).
  2. STRING associations are re-labelled from the evidence channels already written into
     each statement ("based mainly on experiments, co-expression"), under the new rule:
     mixed evidence only when more than one channel carries the link, a single channel
     earns that channel's own label, and a link carried only by text mining, or by nothing
     strong enough to name, is left as "evidence type unspecified".

Safe to run again: a file already using the new names is left alone.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from brief.facts import LEGACY_TRUST_NAMES, Trust                       # noqa: E402
from brief.sources.string_db import CHANNEL_TRUST                       # noqa: E402


def string_trust(text: str, old: str) -> str:
    """The label a saved STRING association earns, read from the evidence it names."""
    match = re.search(r"based mainly on ([^.]+)\.", text)
    channels = [word.strip() for word in match.group(1).split(",")] if match else []
    if "weak combined evidence" in channels:
        channels = []
    if old in ("LAB_MEASURED", "EXPERIMENTAL"):        # experiments carried it (escore >= 0.7)
        return Trust.EXPERIMENTAL.name
    if len(channels) > 1:
        return Trust.MIXED.name
    if len(channels) == 1:
        return CHANNEL_TRUST.get(channels[0], Trust.UNSPECIFIED).name
    return Trust.UNSPECIFIED.name


def main() -> int:
    changed = 0
    counts: dict[str, int] = {}
    for path in sorted((ROOT / "library" / "snapshots").glob("*.json")):
        data = json.loads(path.read_text())
        before = json.dumps(data["facts"])
        for fact in data["facts"]:
            old = fact["trust"]
            if fact["section"] == "partners" and fact["source_name"].startswith("STRING"):
                fact["trust"] = string_trust(fact["text"], old)
            elif old in LEGACY_TRUST_NAMES:
                fact["trust"] = LEGACY_TRUST_NAMES[old].name
            counts[f'{old} -> {fact["trust"]}'] = counts.get(f'{old} -> {fact["trust"]}', 0) + 1
        if json.dumps(data["facts"]) != before:
            path.write_text(json.dumps(data, indent=1, ensure_ascii=False))
            changed += 1
    for move, n in sorted(counts.items()):
        print(f"{n:5d}  {move}")
    print(f"{changed} snapshot file(s) rewritten.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
