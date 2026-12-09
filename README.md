# 🧫 Microbial Protein Brief

A free, independent educational tool. Type a microbial protein or gene and get a short,
plain-language report **built only from public science databases**. Every line shows its
source link, an evidence label (experimental evidence, expert-reviewed, AI-predicted...) and the
date it was retrieved. The text comes from the database records, not from AI. Databases can
contain errors, so the labels show how each fact was produced. When data is missing, the
report says so.

> For learning and research, not for treatment decisions.

No account, no payment, no API key.

## Why this exists

Bioinformatics databases are powerful but hard to read, and each one answers a different
question. AI chatbots are easy to read but can mix up proteins that share a name and state
guesses as facts. This tool sits in between:

1. **You pick the exact protein.** Gene names are not unique: *mecA* names both the MRSA
   resistance protein (PBP2a) and an unrelated adapter protein. The tool shows every match.
2. **It collects facts from five databases**, each with a link, an evidence label and a date:

   | Database | What it tells us | Licence |
   |---|---|---|
   | UniProt | Name, job, location in the cell | CC BY 4.0 |
   | InterPro | The protein's working parts (domains) | CC0 |
   | RCSB PDB | 3D shapes measured in a lab | CC0 |
   | AlphaFold DB | 3D shape predicted by AI, and how confident it is | CC BY 4.0 |
   | STRING | Partner proteins | CC BY 4.0 |

   Plus **reviewed public-health notes** (CDC, WHO, CARD): the organism, why society
   cares, and what labs test for. These exist only where a person has checked them.
3. **It lays the facts out with fixed templates**, with short teaching notes for each section.
   Each report opens with a **Quick answer**: what the protein is, what organism it comes
   from, what it does, why it matters, where it sits and whether its 3D shape is known. Those
   plain sentences come from the facts above plus short explanations written for this project
   and stored in [`brief/curated/`](brief/curated/) (organisms, proteins and InterPro domains).
   They cite their sources and show whether they have been reviewed yet
   ("Source-reviewed") or not ("Pending scientific review"). No AI runs when you use the site.
4. **You can take it further with your own AI.** Download the report, or open the
   "Explore with AI" tab and pick one of five prompts (explain it to a beginner, its
   function, its structure and domains, its evidence and limits, a study guide). The prompt
   is built from the report and asks your assistant to use only these facts and to say when
   something isn't covered. You paste it into your own account: this site calls no AI
   service and sends your report nowhere.

## Featured Microbial Protein Library

About 50 curated proteins with ready-made reports that load instantly. The emphasis is on
antimicrobial resistance, plus foundational microbiology proteins. Selection reasons are
stated for each one: the WHO Bacterial Priority Pathogens List 2024, the WHO Fungal
Priority Pathogens List 2022, CARD, or "foundational" (educational relevance). It is **not** a
list of the most searched proteins. See [`library/featured.yaml`](library/featured.yaml).

The home page shows counts taken from the data (databases, featured proteins, featured
organisms), a short "About the project" note, and groups the same proteins into four beginner topics (Antibiotics & Resistance,
Cellular Machinery, Protein Structure, Biotechnology & Discovery). Topics are navigation
only, defined under `themes:` in the same file: they point at proteins that are already in
the categories, and the full technical category list stays on the Featured library page.

## How the code is organised

```
app.py                     the web page: Search, Featured library, Methods & data sources
brief/facts.py             what a "fact", a "gap" and an "evidence label" are
brief/sources/             one file per database: uniprot, interpro, pdb, alphafold, string_db
brief/big_picture/         reviewed public-health notes about each organism (mecA.yaml)
brief/curated/             plain-language summaries: organisms, proteins, domains, concepts
brief/overview.py          builds the Quick answer and the domains table from facts + summaries
brief/collect.py           runs every database and gathers the facts
brief/report.py            lays out the report and the suggested AI prompt (no AI used)
brief/education.py         plain-language teaching text
brief/library.py           the featured library and its saved reports
library/featured.yaml      the curated protein list, with reasons
library/snapshots/         saved reports (made by scripts/build_library.py)
scripts/build_library.py   fetches and saves the featured reports
tests/                     automatic checks that run without internet
```

Every file starts with a plain-language explanation. The data engine (`brief/sources/`
and `brief/collect.py`) is separate from the web page, so it can later become an MCP
connector that people use with their own AI assistant.

## Run it on your own computer

```bash
pip install -r requirements.txt
streamlit run app.py
python -m pytest        # the automatic checks
```

## Put it online for free (Streamlit Community Cloud)

Streamlit Community Cloud is free and never asks for a credit card, so it cannot bill you.
If the app uses too much memory, it shows an "over resource limits" message and needs a
reboot. It doesn't charge.

1. Go to share.streamlit.io and sign in with GitHub.
2. If the repository is private, first allow private-repo access: profile picture →
   **Settings → Linked accounts → GitHub**.
3. Create an app from this repository, branch `main`, file `app.py`, and click **Deploy**.
   No secrets are needed.

Free apps sleep after a while without visitors; the next visitor clicks "wake up" and waits a moment.

## Build or refresh the featured library

Open the repository's **Actions** tab → **Build featured library** → **Run workflow**.
GitHub fetches every featured protein (a few minutes, politely paced) and saves the reports
in `library/snapshots/`. Proteins without a saved report still work; they are fetched live.
GitHub Actions is free for public repositories. On a private repository it uses the free
monthly minutes, and with no payment method on file it stops rather than charging.

## Limits and fair use

Each visitor can request 15 new live reports and 40 searches per visit, and the site
allows 300 new live reports per day. Reports are remembered for 24 hours, so repeat views
are instant and don't contact the databases again. Featured reports are always available.
If a database is down, that section shows a gap and the rest of the report still works.

## Credits

Data: UniProt, InterPro, RCSB PDB / wwPDB, AlphaFold DB (Fleming et al., 2025, *J Mol Biol*)
and STRING. Selection criteria reference the WHO priority pathogen lists and CARD (McMaster
University); CARD content is linked, not copied. This project is independent and not
endorsed by any of them.

Built by Caro, a microbiologist and teacher moving into biotech, with Claude writing the code.
