---
name: validate-brief
description: Pre-release scientific and software QA for Microbial Protein Brief. Use before merging a PR, before deploying to Streamlit Community Cloud, after refreshing library snapshots, or after changing brief/sources, brief/collect.py, brief/big_picture, or library/featured.yaml. Checks protein identity, evidence labels, sourcing, retrieval dates, tests, zero-cost and deployment readiness.
---

# Validate a Microbial Protein Brief release

Run every step from the repository root. Do not fix anything while validating. Report
what you found first, then fix only what the person approves (or what the current task
already covers). Never mark a check as passed unless you actually ran it.

## 1. Automated tests (offline)

```bash
pip install -r requirements.txt   # only if imports fail
python -m pytest -q
```

Record the pass/fail count. A failing test blocks release.

## 2. Snapshot and public-health note integrity (offline)

```bash
python .claude/skills/validate-brief/scripts/check_snapshots.py
```

This read-only script checks every file in `library/snapshots/` and `brief/big_picture/`:

- **Right protein:** the file name, the report accession, and the accession UniProt
  returned all match, and the organism name and NCBI taxon ID are present.
- **Featured list agrees with UniProt:** the organism in `library/featured.yaml` matches
  the organism UniProt reports (warning only, since strain wording differs).
- **Every fact** has a statement, a source name, an `https://` link, a known evidence
  label, a valid retrieval date that is not in the future, and a unique ID.
- **No promotion of evidence:** an unreviewed (TrEMBL) UniProt entry is never labelled
  Expert-reviewed.
- **Gaps** always have a reason.
- **Public-health context notes** list accessions, a `checked_on` date, and a source link for every line.

Errors block release. Warnings need a one-line explanation in the report.

The script checks structure, not scientific truth. Go on to step 3.

## 3. Scientific spot check (manual, needs network)

Pick 3 snapshots, always including Q93IC2 (PBP2a/mecA, the demo protein), plus any
protein touched by the current change. For each:

1. Open `https://rest.uniprot.org/uniprotkb/<ACCESSION>.json` and confirm protein name,
   gene, organism and taxon ID match `extras.uniprot` in the snapshot.
2. Open two fact `source_url`s and confirm each statement says what the source says.
3. Confirm each evidence label matches the table in `CLAUDE.md` (for example AlphaFold is AI-predicted,
   PDB is lab-measured, InterPro member-database hits are computer-inferred).
4. Confirm nothing in the rendered report states a clinical or treatment recommendation.

If the network is blocked, say the spot check was not done. Do not mark it as passed.

## 4. Zero-cost and security review (offline)

- Search for credentials outside the saved reports (protein text often says "secreted"):
  `git grep -nIiE "(api[_-]?key|secret[_-]?key|access[_-]?token|password)\s*[=:]|sk-[A-Za-z0-9]{20,}" -- ':!library/snapshots'`
  Review any hits. No credentials in code, notebooks or workflow files, and
  `.streamlit/secrets.toml` stays in `.gitignore`.
- `requirements.txt` adds no paid SDKs or services (no `anthropic`, `openai` or similar).
  No AI calls happen in the app path.
- `.github/workflows/` triggers stay `workflow_dispatch` unless a schedule was approved,
  and jobs keep `timeout-minutes`.
- Request limits, caching and the polite retry logic in `app.py` and `brief/http.py` are
  unchanged, or the change was intended.
- Optionally run the built-in `/security-review` on the branch diff.

## 5. Deployment readiness

- `streamlit run app.py --server.headless true` starts without errors (stop it after it
  reports the URL). If you can, load the Search, Featured library, and Methods pages.
- README run/deploy instructions still match the code. Licences and attribution
  (UniProt, AlphaFold and STRING are CC BY 4.0; InterPro and PDB are CC0) are still shown
  on the Methods page.
- The "for learning and research, not for treatment decisions" notice is still shown.

## Report format

Reply with a short table, one row per step: **Passed**, **Failed**, **Warning**, or
**Not run**, each with the evidence (counts, command output, accessions checked).
List blocking issues first. Do not claim a step passed if it was skipped.
