"""Draw every saved report, tab by tab, exactly as the web page does.

Run it with:   python scripts/render_check.py

Why this exists: on 8 December 2026 the deployed app raised an AttributeError while drawing
a report. This script calls the real drawing functions in app.py for all 49 saved reports
and every tab, so a problem with any one protein (no structure, no domains, an unusual
record) is caught here instead of on the website.

It runs Streamlit in "bare mode": the page elements are built for real but nothing is
shown. No internet is used; only the saved reports in library/snapshots/. It prints one
line per protein and exits with code 1 if anything failed, so it can run in tests and in CI.
"""

import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app  # noqa: E402  (importing runs the page once, in bare mode)
from brief import library  # noqa: E402


def tabs_for(sheet):
    """Every tab of a report, named as the reader sees it."""
    return [
        ("Overview", lambda: app.show_overview_tab(sheet)),
        ("Biological function", lambda: app.show_function_tab(sheet)),
        ("Domains", lambda: app.show_domains_tab(sheet)),
        ("Structures", lambda: app.show_sections(sheet, ["structure", "prediction"])),
        ("Functional associations", lambda: app.show_sections(sheet, ["partners"])),
        ("Explore with AI", lambda: app.show_explore_with_ai(sheet)),
        ("Sources", lambda: app.show_sources_tab(sheet)),
    ]


def main() -> int:
    entries = library.all_entries()
    failures = []
    for entry in entries:
        accession = entry["accession"]
        sheet = library.load_snapshot(accession)
        if sheet is None:
            failures.append(f"{accession}: no saved report")
            print(f"MISSING {accession}")
            continue
        broken = []
        for name, draw in tabs_for(sheet):
            try:
                draw()
            except Exception as error:          # noqa: BLE001 - report it, do not stop
                broken.append(f"{name}: {type(error).__name__}: {error}")
                traceback.print_exc()
        status = "OK  " if not broken else "FAIL"
        print(f"{status} {accession:<12} {entry['label']}" + ("" if not broken else f" -> {broken}"))
        failures += [f"{accession} {b}" for b in broken]

    print(f"\n{len(entries)} reports checked, {len(failures)} problem(s).")
    for failure in failures:
        print("  -", failure)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
