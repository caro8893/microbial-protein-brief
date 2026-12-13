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
        "how_made": "Reviewed entries (Swiss-Prot, gold star) are manually annotated by curators. Individual "
                    "statements can rest on experiments, similarity to other proteins or prediction, and UniProt "
                    "marks the evidence for each. Unreviewed entries (TrEMBL) are annotated automatically.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://www.uniprot.org/help/license",
    },
    "InterPro": {
        "url": "https://www.ebi.ac.uk/interpro/",
        "what": "Finds a protein's working parts, called domains: stretches that fold into a unit and do "
                "one job, like binding an antibiotic.",
        "how_made": "Signatures (statistical models of protein families and domains) are matched to the sequence "
                    "automatically. The descriptions of each InterPro entry are written by curators.",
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
        "how_made": "Predicted by AI, not measured. pLDDT is a per-amino-acid estimate of local confidence. "
                    "Low scores can mean a flexible or disordered region, or simply a region the model could "
                    "not predict well. pLDDT does not measure how domains are placed relative to each other. "
                    "Not validated for clinical use.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://alphafold.ebi.ac.uk/download",
    },
    "STRING": {
        "url": "https://string-db.org",
        "what": "Functional associations between proteins: proteins that likely contribute to a shared "
                "function. An association is not necessarily a physical interaction.",
        "how_made": "Combines several evidence channels: experiments (including some transferred from other "
                    "organisms), curated databases, co-expression, genomic context and text mining. Each "
                    "association has a combined confidence score from 0 to 1.",
        "license": "CC BY 4.0 (free to reuse with credit)",
        "license_url": "https://string-db.org/cgi/download",
    },
}

# One or two sentences at the top of each report section: what it tells you and how to read it.
SECTION_INTROS = {
    "organism": "Who the microbe is, where it lives and what illness it can cause. These notes are "
                "reviewed against public-health sources such as the CDC and WHO.",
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
    "prediction": "The AI-predicted shape from AlphaFold. The pLDDT score shows how confident the model is "
                  "about the local shape at each position. Low scores may mark flexible regions or regions "
                  "the model could not predict well.",
    "partners": "Functional associations from STRING: proteins that likely contribute to a shared function. "
                "This does not necessarily mean they physically bind.",
}

TRUST_EXPLAINED = {
    "EXPERIMENTAL": "Information supported by documented laboratory experiments or experimental "
                    "measurements, including experimentally determined protein structures.",
    "EXPERT_REVIEWED": "Information from a manually curated scientific database record, such as a "
                       "UniProt Swiss-Prot entry or a curated InterPro description. Expert review does "
                       "not necessarily mean the statement was confirmed experimentally.",
    "SOURCE_REVIEWED": "An educational explanation reviewed against the scientific literature, "
                       "databases or authoritative reference sources cited beside it.",
    "COMPUTATIONAL": "Information assigned by computational analysis: sequence similarity, annotation "
                     "rules or protein signature matching, without individual curator review.",
    "AI_PREDICTED": "Information produced by an AI prediction method, such as an AlphaFold structure, "
                    "rather than by experimental measurement.",
    "PENDING_REVIEW": "An educational explanation drafted for this project with the help of an AI "
                      "assistant during development, stored as fixed text, and awaiting review against "
                      "its supporting scientific sources. Read the sources before relying on it.",
    "MIXED": "Information supported by several kinds of evidence together, which may include experiments, "
             "computational analysis, curated databases, co-expression, genomic context or literature "
             "mining. For STRING, a functional association does not necessarily mean the two proteins "
             "physically bind.",
    "UNSPECIFIED": "The source reports this information but does not provide sufficient detail "
                   "to classify its supporting evidence.",
}
