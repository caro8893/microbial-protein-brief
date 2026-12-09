# Microbial Protein Brief: rules for Claude

A free, public, deterministic Streamlit app that builds microbial protein reports only
from public databases. There is no AI in the app path. See README.md for the full picture.

## Commands

```bash
pip install -r requirements.txt
python -m pytest -q                                          # offline tests, must pass
python .claude/skills/validate-brief/scripts/check_snapshots.py  # offline integrity check
python scripts/render_check.py                               # draws all 49 reports, every tab
python scripts/review_sheet.py review_sheet.md               # review sheet of curated summaries
streamlit run app.py
```

Before merging or deploying, use the `validate-brief` skill (`/validate-brief`).

## Scientific integrity (non-negotiable)

- Every statement shown to readers is a `Fact` (`brief/facts.py`) with a source name, a
  direct `https://` link, an evidence label (`Trust`), and a retrieval date. Text that
  can't meet this is not shown.
- Missing or unreachable data becomes a `Gap` with a plain reason. Never fill a gap
  with a guess, a default, or text from memory.
- Identify proteins by UniProt accession plus organism and NCBI taxon ID, never by gene
  name alone (for example, *mecA* names unrelated proteins).
- Never fabricate data, sources, or test results, and never say something was validated
  unless the check was actually run. When a check is skipped, say so.
- Public-health context notes (`brief/big_picture/*.yaml`) are written and reviewed by Caro.
  Claude may draft them, but they need Caro's review and a `checked_on` date before merging.
- Curated plain-language summaries (`brief/curated/*.yaml`: organisms by taxon ID, proteins by
  accession, domains by InterPro ID, concepts by term) are drafted during development, never generated at run
  time. Each one lists its sources and only restates them. They stay `status: draft` and are
  labelled `Pending scientific review` in the app until Caro checks them and sets `status: verified` with a
  `checked_on` date; "verified" without a date still counts as a draft. Where no summary exists,
  show the database's own wording, labelled as such, and never invent one.

## Evidence labels (the agreed vocabulary; change only on purpose, and update tests)

Seven classifications, plus one honest escape hatch. Evidence type (how something was found
out) is separate from database curation (who checked the record) and from this project's own
editorial review; they may coexist, and the label names what can honestly be said.

| Label (`Trust` member) | Shown as | Means |
|---|---|---|
| `EXPERIMENTAL` | Experimental evidence | documented laboratory experiments or measurements, including experimentally determined structures |
| `EXPERT_REVIEWED` | Expert-reviewed | a manually curated database record; not necessarily experimentally confirmed |
| `SOURCE_REVIEWED` | Source-reviewed | project text reviewed against its cited sources |
| `COMPUTATIONAL` | Computational annotation | annotation rules, sequence similarity, signature matching |
| `AI_PREDICTED` | AI-predicted | an AI prediction method, such as AlphaFold |
| `PENDING_REVIEW` | Pending scientific review | project text awaiting that review |
| `MIXED` | Mixed evidence | several kinds of evidence together (never a single kind) |
| `UNSPECIFIED` | Evidence not specified | the source does not give enough detail to classify the evidence |

| Source | Label |
|---|---|
| UniProt reviewed (Swiss-Prot) | `EXPERT_REVIEWED` |
| UniProt unreviewed (TrEMBL), UniProt topology | `COMPUTATIONAL` |
| InterPro family/domain matches | `COMPUTATIONAL` |
| InterPro entry descriptions | `EXPERT_REVIEWED` |
| RCSB PDB structures | `EXPERIMENTAL` |
| AlphaFold DB | `AI_PREDICTED` |
| STRING, experimental channel >= 0.7 | `EXPERIMENTAL` |
| STRING, more than one channel >= 0.3 | `MIXED` |
| STRING, exactly one channel >= 0.3 | that channel's own label (text mining alone: `UNSPECIFIED`) |
| STRING, no channel >= 0.3 | `UNSPECIFIED` |
| CDC/WHO/CARD notes in `big_picture/`, reviewed by Caro | `SOURCE_REVIEWED` |
| Curated summaries in `curated/`, checked by Caro | `SOURCE_REVIEWED` |
| Curated summaries in `curated/`, not yet checked | `PENDING_REVIEW` |

Never label something experimental because its source is an expert-reviewed database or its
score is high. Never use `MIXED` when only one kind of evidence is present. Where the source does not give enough
detail, say so with `UNSPECIFIED` rather than guessing, and still show its source, any
confidence score or evidence channels, and the retrieval date.
Nothing new is marked `SOURCE_REVIEWED` without Caro's approval.

An unreviewed entry is never promoted to expert-reviewed.

## Adding or changing a database source

- One module per database in `brief/sources/`, called from `brief/collect.py`.
- All HTTP goes through `brief/http.py` (timeout, one polite retry, `SourceError`).
  A source failure must become a gap, never crash the report.
- Free, keyless, public APIs only. Record the licence and attribution in
  `brief/education.py`, the Methods page, and the README table.
- Add offline tests with small fixtures shaped like the real response (`tests/`).
  Tests must not call the internet.

## Zero cost and security

- No paid APIs, SDKs, or services, and no AI calls in the app. Ask Caro before adding
  anything that could bill.
- Never commit credentials. `.streamlit/secrets.toml` stays git-ignored.
- Don't change repository visibility, add workflow schedules, or remove `timeout-minutes`
  without approval.
- Keep the request limits and caching in `app.py` and the retry and timeout rules in
  `brief/http.py`.

## Working style

- MVP deadline is Dec 14, 2026: fix and harden. Don't add features or change the
  architecture without approval.
- Keep the plain-language docstring at the top of every file. Caro will maintain this code.
- Make small, meaningful commits. In each PR, report what changed, test results, and open issues.
