# 🧫 Microbial Protein Brief

**A free, open-access educational tool that turns public protein databases into short,
plain-language reports about microbial proteins, with a source link, an evidence label and a
retrieval date on every statement.**

**Status:** public beta, in active development. Independently developed by Caro.

**Live site:** _link to be added when the public beta is deployed on Streamlit Community Cloud._

No account, no payment, no API key. No AI runs inside the app.

> **Educational and research-use disclaimer.** Microbial Protein Brief is provided for learning
> and research only. It is **not** a medical device and must not be used for diagnosis, treatment,
> infection-control or other clinical decisions. Reports repeat what public databases say at the
> time they were retrieved; those records can be incomplete, out of date or wrong, and errors in
> them will appear here too. The platform has **not** undergone comprehensive scientific
> validation or peer review. Plain-language summaries labelled "Pending scientific review" have
> not yet been checked by a scientist. Always confirm important information against the linked
> primary sources.

---

## Contents

1. [Overview](#overview)
2. [Scientific motivation](#scientific-motivation)
3. [Educational and research objectives](#educational-and-research-objectives)
4. [Current features](#current-features)
5. [Scientific evidence classification](#scientific-evidence-classification)
6. [Biological databases and data sources](#biological-databases-and-data-sources)
7. [Technical architecture](#technical-architecture)
8. [Installation and development](#installation-and-development)
9. [Deployment (free)](#deployment-free)
10. [Current limitations](#current-limitations)
11. [Roadmap](#roadmap)
12. [Attribution, licences and citation](#attribution-licences-and-citation)
13. [About](#about)

---

## Overview

Type a microbial protein name, gene name or UniProt accession. The app lists every matching
protein so you can pick the exact one, then builds a report from five public databases:
UniProt, InterPro, RCSB PDB, AlphaFold DB and STRING. Each report opens with a short
"Quick answer" and is organised into tabs (Overview, Biological function, Domains, Structures,
Functional associations, Explore with AI, Sources). When a database has no data, or cannot be
reached, the report says so instead of filling the gap.

A **Featured Microbial Protein Library** of 49 proteins from 18 organisms loads instantly from
saved reports. It focuses on antimicrobial resistance, plus foundational microbiology and
biotechnology proteins.

## Scientific motivation

Bioinformatics databases are authoritative but hard for beginners to read, and each answers a
different question (identity, domains, structure, interactions). General-purpose AI chatbots
are easy to read but can confuse proteins that share a name and can state guesses as facts.

Microbial Protein Brief sits between the two:

- **Exact identity first.** Gene names are not unique. *mecA* names both the MRSA resistance
  protein PBP2a and an unrelated adapter protein in other bacteria. Every report is tied to
  a UniProt accession, organism name and NCBI taxonomy ID, not to a gene name alone.
- **Evidence is visible.** An experimentally determined structure, a curator-reviewed annotation,
  a signature match and an AI-predicted model are different kinds of knowledge. The report labels
  each statement so readers can weigh it.
- **Honest gaps.** Missing data is shown as missing, with a reason.

## Educational and research objectives

- Help students and early-career scientists read protein database records with confidence.
- Teach the difference between experimental evidence, curated annotation, computational
  inference and AI prediction.
- Give a fast, cited starting point for antimicrobial-resistance proteins named on the WHO
  priority pathogen lists and in CARD.
- Model responsible scientific software: traceable sources, retrieval dates, clear limitations,
  and no hidden AI.
- Serve as a learning project in Python, scientific APIs and bioinformatics for its author.

## Current features

- **Search** by gene, protein name or UniProt accession, with an optional organism filter.
  Featured-library matches are listed first and labelled; all UniProt matches follow. If UniProt
  is unreachable, featured matches are still shown with a notice.
- **Report tabs**
  - *Overview*: identity, organism, why it matters, and what labs look for (public-health notes
    only where they have been reviewed), plus a glossary of key concepts.
  - *Biological function*: UniProt function and subcellular location.
  - *Domains*: InterPro families and domains, drawn along the sequence, with plain-language
    descriptions and the original InterPro text.
  - *Structures*: experimentally determined structures from RCSB PDB and the AlphaFold DB
    prediction, with a per-residue confidence (pLDDT) strip.
  - *Functional associations*: STRING partners, with their evidence channels and scores.
  - *Explore with AI*: five ready-made prompts built from the report for readers to paste into
    their **own** AI assistant. The site calls no AI service and sends nothing anywhere.
  - *Sources*: every fact with its evidence label, source link and retrieval date; data
    licences; the evidence-label legend.
- **Download** any report as Markdown.
- **Featured library** browsable by beginner topic (Antibiotics & Resistance, Cellular Machinery,
  Protein Structure, Biotechnology & Discovery) or by technical category, with a stated selection
  reason for every protein (WHO BPPL 2024, WHO FPPL 2022, CARD, or foundational).
- **Methods & data sources** page explaining how reports are made, the evidence labels, the
  databases and their licences, and the limitations.
- **Fair-use limits and caching** so the free host and the free databases are not overloaded.
- Responsive layout that works on phones and desktops.

## Scientific evidence classification

Every statement in a report carries exactly one evidence label. Evidence type (how something
was found out) is kept separate from database curation (who checked the record) and from this
project's own editorial review. The label names what can honestly be said about that statement.

| Label shown | What it means | Typical source in this app |
|---|---|---|
| **Experimental evidence** | Documented laboratory experiments or measurements, including experimentally determined structures | RCSB PDB structures; STRING associations whose experimental channel scores ≥ 0.7 |
| **Expert-reviewed** | A manually curated database record. Not necessarily confirmed experimentally | UniProt reviewed (Swiss-Prot) entries; InterPro entry descriptions |
| **Computational annotation** | Annotation rules, sequence similarity, signature matching | UniProt unreviewed (TrEMBL) entries and topology; InterPro family/domain matches |
| **AI-predicted** | Produced by an AI prediction method | AlphaFold DB structure models and pLDDT confidence |
| **Mixed evidence** | Several kinds of evidence together (never a single kind) | STRING associations with more than one channel ≥ 0.3 |
| **Evidence not specified** | The source does not give enough detail to classify the evidence | e.g. STRING associations supported only by text mining |
| **Source-reviewed** | Project text checked by the project author against its cited sources | Reviewed public-health notes (CDC, WHO, CARD) in `brief/big_picture/` |
| **Pending scientific review** | Project text awaiting that check | Plain-language summaries in `brief/curated/` |

Rules built into the code (covered by the offline tests and the snapshot check):

- A high score or an expert-reviewed database never makes a statement "Experimental evidence".
- An unreviewed UniProt entry is never promoted to "Expert-reviewed".
- "Mixed evidence" is never used for a single kind of evidence.
- "Evidence not specified" still shows the source, any score or channels, and the date.

### What is and isn't AI in this project

| Content | How it is produced | Label |
|---|---|---|
| Database facts (UniProt, InterPro, PDB, STRING) | Retrieved from the database and laid out with fixed templates. No AI. | As in the table above |
| AlphaFold structures and pLDDT | Predicted by DeepMind/EMBL-EBI's AlphaFold AI system, retrieved from AlphaFold DB | AI-predicted |
| Plain-language summaries (`brief/curated/`: 18 organisms, 49 proteins, 83 domains, 43 glossary terms) | **Drafted during development with the help of an AI assistant (Claude)** from the sources cited beside each one, then stored as fixed text. Nothing is generated when you use the site. | Pending scientific review, until the author checks each against its sources |
| Public-health notes (`brief/big_picture/mecA.yaml`) | Each line taken from a cited CDC, WHO or CARD page and checked by the author | Source-reviewed |
| "Explore with AI" | The site only builds a prompt for you to copy. Anything your own assistant writes is outside this tool's checks. | Not part of the report |
| Source code | Written with substantial help from Claude (Anthropic), reviewed and directed by the author | n/a |

## Biological databases and data sources

All data comes from free, keyless, public APIs. Each fact links back to its record.

| Resource | Used for | Licence / terms |
|---|---|---|
| [UniProt](https://www.uniprot.org) (UniProt Consortium) | Identity, organism and taxon ID, function, location, sequence length | [CC BY 4.0](https://www.uniprot.org/help/license) |
| [InterPro](https://www.ebi.ac.uk/interpro/) (EMBL-EBI) | Families, domains and their positions | [CC0](https://interpro-documentation.readthedocs.io/en/latest/license.html) |
| [RCSB PDB](https://www.rcsb.org) / [wwPDB](https://www.wwpdb.org) | Experimentally determined 3D structures and ligands | [CC0](https://www.wwpdb.org/about/usage-policies) |
| [AlphaFold DB](https://alphafold.ebi.ac.uk) (Google DeepMind and EMBL-EBI) | Predicted 3D structure and pLDDT confidence | [CC BY 4.0](https://alphafold.ebi.ac.uk/download) |
| [STRING](https://string-db.org) | Functional association partners and evidence channels | [CC BY 4.0](https://string-db.org/cgi/download) |
| [CDC](https://www.cdc.gov), [WHO](https://www.who.int) | Short, cited public-health statements in reviewed notes; WHO priority pathogen lists as selection criteria | Linked and briefly restated with attribution, not copied |
| [CARD](https://card.mcmaster.ca) (McMaster University) | Selection criteria for resistance proteins; cited in reviewed notes | Linked, not copied. CARD has its own [terms](https://card.mcmaster.ca/about) |

## Technical architecture

**Technologies:** Python 3.12+, [Streamlit](https://streamlit.io) (web interface),
[requests](https://requests.readthedocs.io) (HTTP), [PyYAML](https://pyyaml.org) (curated
text), [pytest](https://pytest.org) (tests), GitHub Actions (manual library refresh and live
check). Hosting target: Streamlit Community Cloud (free tier).

```
app.py                     the web page: Home/search, Featured library, Methods & data sources
brief/facts.py             Fact, Gap and the evidence labels (Trust)
brief/http.py              every HTTP call: timeout, one polite retry, SourceError
brief/sources/             one module per database: uniprot, interpro, pdb, alphafold, string_db
brief/collect.py           runs every source; a failing source becomes a Gap, not a crash
brief/big_picture/         reviewed public-health notes (CDC, WHO, CARD)
brief/curated/             stored plain-language summaries (organisms, proteins, domains, concepts)
brief/overview.py          builds the Quick answer and domain table from facts + summaries
brief/report.py            Markdown export and the "Explore with AI" prompt text (no AI is called)
brief/search.py            ranking of featured and UniProt matches
brief/education.py         teaching text, database descriptions and licences
brief/library.py, library/ the featured list (featured.yaml) and saved reports (snapshots/)
brief/ui.py                styling and HTML building blocks
scripts/                   library builder, live check, render check, review sheet
tests/                     offline tests (no internet needed)
```

Design principles:

- **Deterministic.** The same database records always produce the same report.
- **Every statement is a `Fact`** with source name, `https://` link, evidence label and
  retrieval date. Anything that can't meet this is not shown.
- **Graceful failure.** A database outage becomes a labelled gap; the rest of the report still works.
- **Data engine separate from the UI**, so it can later be offered as an MCP connector for
  readers' own AI assistants.
- **Polite and free.** Per-visit and daily request limits, 24-hour caching, and saved featured reports.

## Installation and development

Requirements: Python 3.12 or newer and `pip`.

```bash
git clone https://github.com/caro8893/microbial-protein-brief.git
cd microbial-protein-brief
pip install -r requirements.txt
streamlit run app.py          # opens http://localhost:8501
```

Checks (all run offline):

```bash
python -m pytest -q                                              # automated tests
python .claude/skills/validate-brief/scripts/check_snapshots.py  # saved-report integrity
python scripts/render_check.py                                   # draws every featured report and tab
python scripts/review_sheet.py review_sheet.md                   # sheet for reviewing curated summaries
```

`scripts/live_check.py` (or the **Live database check** workflow on GitHub) tests one protein
end to end against the real databases. It needs internet access.

To refresh the featured library, run the **Build featured library** workflow from the
repository's Actions tab, or `python scripts/build_library.py` locally.

Contributor rules (scientific integrity, evidence labels, adding a database) are in
[`CLAUDE.md`](CLAUDE.md).

## Deployment (free)

Streamlit Community Cloud is free and does not ask for a credit card.

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Create an app from this repository, branch `main`, file `app.py`, and deploy.
   **No secrets are needed.**

Free apps sleep after a period without visitors; the next visitor clicks "wake up".
GitHub Actions workflows here run only when started by hand and have time limits.

## Current limitations

- **Reports are only as accurate as the source databases** and only as current as their
  retrieval date. Saved featured reports can become out of date.
- **Not scientifically validated or peer reviewed.** Automated tests check structure, labelling
  and sourcing rules, not scientific truth.
- **All plain-language summaries are currently "Pending scientific review".** They were drafted
  with AI assistance and have not yet been checked against their sources by the author.
- **Public-health notes exist only for PBP2a/*mecA* (*S. aureus*)** so far. Other proteins show
  a gap for those sections.
- **Coverage varies.** Many microbial proteins have no reviewed UniProt entry, no experimental
  structure or no STRING data. STRING uses one reference genome per species, so genes absent
  from that strain (such as *mecA* in MRSA) have no partners.
- **AlphaFold models and computational annotations can be wrong**, and pLDDT measures local
  confidence only, not domain placement.
- **STRING associations are not necessarily physical interactions.**
- **Fair-use limits:** 15 new live reports and 40 searches per visit, 300 new live reports per
  day site-wide. Featured reports are unlimited.
- **Free hosting:** the app may need a moment to wake up, and may show an "over resource limits"
  message under heavy load.
- **English only**; accessibility has not been formally audited.

## Roadmap

Near term (beta):

- Scientific review of all curated summaries, then mark each "Source-reviewed" with a date.
- Reviewed public-health notes for more featured organisms.
- Scheduled refresh of featured-library snapshots, once approved.
- Accessibility review (colour contrast, keyboard and screen-reader use).

Later:

- Offer the data engine as an MCP connector so readers can use their **own** AI accounts with
  sourced, labelled facts, at no cost to the project.
- More databases where free, keyless public APIs exist (for example antibiotic-resistance
  gene catalogues), each with licence review.
- Learning materials built around the featured library.

## Attribution, licences and citation

**Data.** This project uses data from UniProt (UniProt Consortium, CC BY 4.0), InterPro
(EMBL-EBI, CC0), RCSB PDB / wwPDB (CC0), AlphaFold DB (Google DeepMind and EMBL-EBI;
Fleming et al., 2025, *J Mol Biol*; CC BY 4.0) and STRING (CC BY 4.0).
Selection criteria reference the WHO Bacterial Priority Pathogens List 2024, the WHO Fungal
Priority Pathogens List 2022, and CARD (McMaster University). CARD content is linked, not copied.
Public-health statements are short attributed restatements of CDC and WHO pages. Every report
repeats the source and licence of each fact. This project is independent and is not affiliated
with or endorsed by any of these organisations.

If you reuse data shown here, follow each database's licence and cite the original database.

**Software dependencies.** Streamlit (Apache 2.0), requests (Apache 2.0), PyYAML (MIT),
pytest (MIT).

**This project's code.** No licence has been chosen yet. Until a `LICENSE` file is added,
default copyright applies: you may view the code on GitHub, but reuse, modification or
redistribution needs the author's permission.

## About

Built by Caro, a microbiologist and science educator moving into biotech, with Claude
(Anthropic) as a coding assistant. Feedback and bug reports are welcome through the GitHub repository.
