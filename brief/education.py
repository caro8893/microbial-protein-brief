"""Plain-language teaching text, written once by people (not generated).

Used in two places:
  - at the top of each report section ("what this section tells you"), and
  - on the Methods & Data Sources page ("what each database is").

Keep it short, correct and checkable. If you change a fact here, check it against
the database's own help pages first.
"""

# What each database is, why it matters, and how its data may be reused.
DATABASES = {
    "UniProt": {
        "url": "https://www.uniprot.org",
        "what": "The main catalogue of proteins. Each protein has an entry (an 'accession' like P07944) "
                "with its name, gene, organism, job, and links to other databases.",
        "how_made": "Reviewed entries (Swiss-Prot, gold star) are checked by expert curators who read the "
                    "research papers. Unreviewed entries (TrEMBL) are filled in automatically by computer rules.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://www.uniprot.org/help/license",
    },
    "InterPro": {
        "url": "https://www.ebi.ac.uk/interpro/",
        "what": "Finds a protein's working parts, called domains: stretches that fold into a unit and do "
                "one job, like binding an antibiotic.",
        "how_made": "Computer models trained on known protein families scan the sequence; curators write "
                    "the descriptions of each domain family.",
        "license": "CC0 (public domain)",
        "license_url": "https://interpro-documentation.readthedocs.io/en/latest/license.html",
    },
    "RCSB PDB": {
        "url": "https://www.rcsb.org",
        "what": "The Protein Data Bank: 3D shapes of proteins solved in a lab, mostly by X-ray "
                "crystallography or cryo-electron microscopy.",
        "how_made": "Scientists measure the structure and deposit it; the PDB checks and publishes it.",
        "license": "CC0 (public domain)",
        "license_url": "https://www.wwpdb.org/about/usage-policies",
    },
    "AlphaFold DB": {
        "url": "https://alphafold.ebi.ac.uk",
        "what": "3D shapes predicted by the AlphaFold AI from the protein's sequence, with a confidence "
                "score (pLDDT, 0-100) for every amino acid.",
        "how_made": "Predicted by AI, not measured. High-confidence regions are often close to lab "
                    "structures; low-confidence regions are often flexible or disordered. Not validated "
                    "for clinical use.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://alphafold.ebi.ac.uk/download",
    },
    "STRING": {
        "url": "https://string-db.org",
        "what": "A map of proteins that work together: physical contact, the same pathway, or genes "
                "that travel together across genomes.",
        "how_made": "Combines lab experiments, curated pathways, genome comparisons and software that "
                    "reads research papers (text mining). Each link has a score from 0 to 1.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://string-db.org/cgi/download",
    },
}

# One or two sentences at the top of each report section: what it tells you and how to read it.
SECTION_INTROS = {
    "organism": "Who the microbe is, where it lives and what illness it can cause. These notes are "
                "hand-checked against public-health sources.",
    "society": "Why this matters beyond the lab: who is affected and how public-health agencies rank the threat.",
    "detect": "What a lab test looks for, and why that gene or protein is the target.",
    "identity": "Which exact protein this report is about. Gene names are not unique, so always check "
                "the accession, organism and length.",
    "function": "The protein's job in the cell, from UniProt.",
    "location": "Where the protein sits: in the membrane, inside the cell, or outside it. Location "
                "often hints at the job.",
    "domains": "The protein's working parts (domains) from InterPro, with their positions along the "
               "chain of amino acids.",
    "structure": "3D shapes measured in a lab (PDB). A ligand is a small molecule bound in the structure, "
                 "such as an antibiotic; it shows where and how drugs attach.",
    "prediction": "The AI-predicted shape from AlphaFold. The score shows where the prediction is "
                  "reliable. Low-confidence stretches are often flexible parts, not mistakes.",
    "partners": "Proteins that may work with this one, from STRING. Experimental links are stronger "
                "evidence than text-mined ones.",
}

TRUST_EXPLAINED = {
    "LAB_MEASURED": "Measured directly in a lab experiment (e.g. an X-ray structure).",
    "EXPERT_REVIEWED": "Checked by an expert curator who read the research (e.g. reviewed UniProt).",
    "HAND_CHECKED": "From a public-health or reference source (CDC, WHO, CARD), checked by hand by this project.",
    "COMPUTER_INFERRED": "Filled in by a computer rule or model and not yet checked by an expert.",
    "AI_PREDICTED": "Predicted by AI (AlphaFold), not measured.",
    "TEXT_MINED": "Found partly by software reading research papers; treat as a lead to check.",
}
