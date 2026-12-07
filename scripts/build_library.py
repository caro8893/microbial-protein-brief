"""Fetch every Featured Library protein and save its report as a file.

Run it with:   python scripts/build_library.py
(or press "Run workflow" on the "Build featured library" page under GitHub's Actions tab).

It waits a moment between proteins to stay polite to the free public databases.
If one protein fails, it reports the problem and carries on with the rest.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from brief.collect import build_factsheet  # noqa: E402
from brief.library import all_entries, save_snapshot  # noqa: E402

PAUSE_SECONDS = 3


def main() -> int:
    failures = []
    entries = all_entries()
    for number, entry in enumerate(entries, start=1):
        accession = entry["accession"]
        print(f"[{number}/{len(entries)}] {accession} {entry['label']}...", flush=True)
        try:
            sheet = build_factsheet(accession)
            save_snapshot(sheet)
            print(f"    saved: {len(sheet.facts)} facts, {len(sheet.gaps)} gaps")
        except Exception as error:  # keep going; report at the end
            failures.append(accession)
            print(f"    FAILED: {error}")
        time.sleep(PAUSE_SECONDS)
    print(f"\nDone. {len(entries) - len(failures)} saved, {len(failures)} failed: {failures}")
    return 0 if len(failures) < len(entries) else 1


if __name__ == "__main__":
    sys.exit(main())
