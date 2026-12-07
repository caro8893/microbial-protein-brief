# 🧫 Microbial Protein Brief

Type a microbial protein or gene, and get a short, plain-language brief that is
**built only from public science databases and fact-checked sentence by sentence.**

> For learning and research, not for treatment decisions.

## Why this exists

Bioinformatics databases are powerful but hard to read, and each one answers a different
question. A general AI chatbot is easy to read, but it can mix up proteins with the same
name and state guesses as facts. This tool sits in between:

1. **You pick the exact protein.** Gene names are not unique: *mecA* names both the MRSA
   resistance protein (PBP2a) and an unrelated adapter protein. The tool shows every match.
2. **It collects facts from five databases**, each with a link and a trust label:
   | Database | What it tells us | Trust label |
   |---|---|---|
   | UniProt | Name, job, location in the cell | Expert-reviewed or computer-inferred |
   | InterPro | The protein's working parts (domains) | Computer-inferred |
   | RCSB PDB | 3D shapes measured in a lab | Lab-measured |
   | AlphaFold DB | 3D shape predicted by AI, and how confident it is | AI-predicted |
   | STRING | Partner proteins | Lab-measured or text-mined |
   Plus hand-checked big-picture notes (CDC, WHO, CARD): the organism, why society cares,
   and what labs test for.
3. **Claude writes the brief using only those facts**, citing a fact number for every sentence.
4. **A second Claude step checks every sentence** against the facts it cites. Unsupported
   sentences are removed and shown in a fact-check report.
5. **Gaps are reported honestly.** If a database has nothing, the brief says so.

## First example: MRSA and *mecA* (PBP2a)

Methicillin-resistant *Staphylococcus aureus* (MRSA) carries the *mecA* gene, which makes
PBP2a, a cell-wall-building enzyme that most beta-lactam antibiotics cannot block. Try
`Q93IC2` or `mecA`.

## How the code is organised

```
app.py                  the web page (Streamlit)
brief/facts.py          what a "fact", a "gap" and a "trust label" are
brief/sources/          one file per database: uniprot, interpro, pdb, alphafold, string_db
brief/big_picture/      hand-checked notes about each organism (mecA.yaml)
brief/collect.py        runs every database and gathers the facts
brief/writer.py         Claude writes a draft from the facts only
brief/checker.py        code + Claude check every sentence
tests/                  automatic checks that run without internet
```

Every file starts with a plain-language explanation, so you can learn from it.

## Run it on your own computer

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=your-key-here     # from console.anthropic.com
streamlit run app.py
```

Run the automatic checks with `python -m pytest`.

## Put it online (Streamlit Community Cloud, free)

1. Go to share.streamlit.io and sign in with GitHub.
2. Create an app from this repository, branch `main`, file `app.py`.
3. In **Advanced settings → Secrets**, paste: `ANTHROPIC_API_KEY = "your-key-here"`
4. Deploy. New briefs are capped at 40 per day to protect the bill; repeats are free.

## About

Built by Caro, a microbiologist and teacher moving into biotech, with Claude writing the code.
