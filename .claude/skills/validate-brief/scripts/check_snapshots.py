"""Offline scientific-integrity checks for the saved reports and curator-checked notes.

Read-only: it never contacts a database and never changes a file. It checks that what
the app will show matches the project's rules (correct protein, every fact sourced,
labelled and dated). It does NOT check whether a statement is scientifically true;
that still needs a person comparing it with the linked source.

Run from the repository root:
    python .claude/skills/validate-brief/scripts/check_snapshots.py
Exit code 0 = no errors (warnings may still be listed), 1 = at least one error.
"""

import datetime
import json
import sys
from pathlib import Path

import yaml

ROOT = Path.cwd()
SNAPSHOTS = ROOT / "library" / "snapshots"
FEATURED = ROOT / "library" / "featured.yaml"
BIG_PICTURE = ROOT / "brief" / "big_picture"

TRUST_NAMES = {"EXPERIMENTAL", "EXPERT_REVIEWED", "SOURCE_REVIEWED", "COMPUTATIONAL",
               "AI_PREDICTED", "PENDING_REVIEW", "MIXED", "UNSPECIFIED"}
TODAY = datetime.date.today()

errors: list[str] = []
warnings: list[str] = []


def valid_date(value) -> bool:
    try:
        return datetime.date.fromisoformat(str(value)) <= TODAY
    except ValueError:
        return False


def check_snapshot(path: Path, featured: dict) -> None:
    name = path.stem
    try:
        data = json.loads(path.read_text())
    except ValueError as error:
        errors.append(f"{path.name}: not valid JSON ({error})")
        return

    # 1. Right protein: file name, report accession and UniProt accession must agree.
    accession = data.get("accession")
    info = data.get("extras", {}).get("uniprot", {})
    if accession != name:
        errors.append(f"{path.name}: accession field is {accession!r}, file name says {name!r}")
    if info.get("accession") and info["accession"] != accession:
        errors.append(f"{path.name}: UniProt returned {info['accession']!r} for requested {accession!r} "
                      "(merged or replaced entry? check UniProt before publishing)")
    if not info.get("organism") or not info.get("taxon_id"):
        errors.append(f"{path.name}: missing organism name or NCBI taxon ID")

    # 2. Featured entry agrees with what UniProt says the organism is.
    entry = featured.get(accession)
    if entry and info.get("organism"):
        listed = entry["organism"].lower().split()[:2]
        actual = info["organism"].lower().split()[:2]
        if listed != actual:
            warnings.append(f"{path.name}: featured.yaml says {entry['organism']!r}, "
                            f"UniProt says {info['organism']!r}")

    # 3. Every fact is sourced, labelled, dated and uniquely numbered.
    seen_ids = set()
    for fact in data.get("facts", []):
        fid = fact.get("id") or "?"
        where = f"{path.name} {fid}"
        if fid in seen_ids:
            errors.append(f"{where}: duplicate fact id")
        seen_ids.add(fid)
        if not str(fact.get("text", "")).strip():
            errors.append(f"{where}: empty statement")
        if not str(fact.get("source_name", "")).strip():
            errors.append(f"{where}: no source name")
        if not str(fact.get("source_url", "")).startswith("https://"):
            errors.append(f"{where}: source link missing or not https ({fact.get('source_url')!r})")
        if fact.get("trust") not in TRUST_NAMES:
            errors.append(f"{where}: unknown evidence label {fact.get('trust')!r}")
        if not valid_date(fact.get("retrieved")):
            errors.append(f"{where}: retrieval date missing, malformed or in the future "
                          f"({fact.get('retrieved')!r})")
        # Unreviewed (TrEMBL) UniProt entries must never be shown as expert-reviewed.
        if (info.get("reviewed") is False and fact.get("trust") == "EXPERT_REVIEWED"
                and str(fact.get("source_name", "")).startswith("UniProt")):
            errors.append(f"{where}: unreviewed UniProt entry labelled Expert-reviewed")

    # 4. Gaps are explained, not blank.
    for gap in data.get("gaps", []):
        if not str(gap.get("reason", "")).strip():
            errors.append(f"{path.name}: gap in {gap.get('section')!r} has no reason")

    if not data.get("facts"):
        errors.append(f"{path.name}: no facts at all")


def check_big_picture() -> None:
    for path in sorted(BIG_PICTURE.glob("*.yaml")):
        note = yaml.safe_load(path.read_text()) or {}
        if not note.get("accessions"):
            errors.append(f"big_picture/{path.name}: no accessions listed")
        if not valid_date(note.get("checked_on")):
            errors.append(f"big_picture/{path.name}: checked_on date missing or invalid")
        for section in ("organism", "society", "detect"):
            for number, item in enumerate(note.get(section, []), start=1):
                where = f"big_picture/{path.name} {section}[{number}]"
                if not str(item.get("text", "")).strip():
                    errors.append(f"{where}: empty statement")
                if not str(item.get("source_url", "")).startswith("https://"):
                    errors.append(f"{where}: source link missing or not https")
                if not item.get("source_name"):
                    errors.append(f"{where}: no source name")


def main() -> int:
    catalogue = yaml.safe_load(FEATURED.read_text())
    featured = {p["accession"]: p for c in catalogue["categories"] for p in c["proteins"]}

    snapshot_files = sorted(SNAPSHOTS.glob("*.json"))
    for path in snapshot_files:
        check_snapshot(path, featured)
    saved = {p.stem for p in snapshot_files}
    for accession in sorted(set(featured) - saved):
        warnings.append(f"featured.yaml: {accession} has no saved snapshot (will load live)")
    for accession in sorted(saved - set(featured)):
        warnings.append(f"snapshots/{accession}.json is not in featured.yaml")
    check_big_picture()

    print(f"Checked {len(snapshot_files)} snapshots, {len(featured)} featured entries, "
          f"{len(list(BIG_PICTURE.glob('*.yaml')))} big-picture files.")
    for line in errors:
        print(f"ERROR   {line}")
    for line in warnings:
        print(f"WARNING {line}")
    print(f"{len(errors)} errors, {len(warnings)} warnings.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
