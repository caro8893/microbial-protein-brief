"""AlphaFold: "What does AI predict this protein's shape to be, and how sure is it?"

AlphaFold (Google DeepMind) predicts 3D shapes from the amino-acid sequence. For every
amino acid it gives a confidence score called pLDDT, from 0 to 100. The coloured picture
on the AlphaFold website is drawn from these numbers, so instead of "looking at colours"
we download the numbers and describe them (Caro's confidence-explainer feature):

    90-100  very high  (dark blue)
    70-90   confident  (light blue)
    50-70   low        (yellow)
     0-50   very low   (orange)

Everything here is a prediction, so it is labelled AI_PREDICTED.
"""

from brief.facts import FactSheet, Fact, Trust
from brief.http import get_json

API = "https://alphafold.ebi.ac.uk/api/prediction"
BANDS = [  # (lowest score in band, name, colour on the AlphaFold site)
    (90, "very high", "dark blue"),
    (70, "confident", "light blue"),
    (50, "low", "yellow"),
    (0, "very low", "orange"),
]
LOW_CUTOFF = 70       # below this we call a stretch "uncertain"
MIN_STRETCH = 5       # ignore uncertain blips shorter than this many amino acids


def entry_page(accession: str) -> str:
    return f"https://alphafold.ebi.ac.uk/entry/{accession}"


def band_of(score: float) -> str:
    for lowest, name, _ in BANDS:
        if score >= lowest:
            return name
    return "very low"


def band_shares(scores: list[float]) -> dict[str, float]:
    """What fraction of the protein falls in each confidence band."""
    total = len(scores) or 1
    return {name: sum(1 for s in scores if band_of(s) == name) / total for _, name, _ in BANDS}


def uncertain_stretches(scores: list[float]) -> list[tuple[int, int]]:
    """Runs of amino acids scoring below LOW_CUTOFF, as (start, end) in 1-based positions."""
    stretches, start = [], None
    for position, score in enumerate(scores, start=1):
        if score < LOW_CUTOFF and start is None:
            start = position
        elif score >= LOW_CUTOFF and start is not None:
            if position - start >= MIN_STRETCH:
                stretches.append((start, position - 1))
            start = None
    if start is not None and len(scores) - start + 1 >= MIN_STRETCH:
        stretches.append((start, len(scores)))
    return stretches


def describe_location(start: int, end: int, domains: list[dict], membrane: list[tuple[int, int]]) -> str:
    """Say where an uncertain stretch sits, using the domains and membrane anchor we know."""
    for m_start, m_end in membrane:
        if start <= m_end and end >= m_start:
            return "overlapping the membrane anchor (AlphaFold models the protein chain on its own, without the surrounding membrane)"
    inside = [d["name"] for d in domains if d["start"] <= start and end <= d["end"]]
    if inside:
        name = inside[0]
        return f"inside the {name}" if name.lower().endswith("domain") else f"inside the {name} domain"
    between = [d for d in domains if d["end"] < start]
    after = [d for d in domains if d["start"] > end]
    if between and after:
        return f"between the {between[-1]['name']} and {after[0]['name']} domains, likely a flexible linker"
    if start == 1 or not between:
        return "at the very start of the protein"
    return "at the end of the protein"


def confidence_url(prediction: dict) -> str | None:
    """Where to download the per-amino-acid scores. Newer API answers give it directly;
    otherwise build it from the entry ID and version."""
    if prediction.get("plddtDocUrl"):
        return prediction["plddtDocUrl"]
    entry_id, version = prediction.get("entryId"), prediction.get("latestVersion")
    if entry_id and version:
        return f"https://alphafold.ebi.ac.uk/files/{entry_id}-confidence_v{version}.json"
    return None


def collect(sheet: FactSheet, accession: str) -> None:
    predictions = get_json(f"{API}/{accession}")
    source = f"AlphaFold DB {accession}"
    url = entry_page(accession)
    if not predictions:
        sheet.add_gap("prediction", source, "AlphaFold has no predicted structure for this protein.")
        return

    prediction = predictions[0]
    scores_url = confidence_url(prediction)
    scores_data = get_json(scores_url) if scores_url else None
    scores = (scores_data or {}).get("confidenceScore") or []
    if not scores:
        sheet.add_gap("prediction", source, "AlphaFold's per-amino-acid confidence scores could not be downloaded.")
        return

    average = sum(scores) / len(scores)
    shares = band_shares(scores)
    sheet.add(Fact("prediction",
                   f"AlphaFold's predicted structure has an average confidence (pLDDT) of {average:.1f} out of 100 "
                   f"({band_of(average)}). {shares['very high']:.0%} of amino acids are very high confidence "
                   f"and {shares['low'] + shares['very low']:.0%} are low or very low.",
                   source, url, Trust.AI_PREDICTED,
                   hint="The model is coloured by confidence: dark blue = very high, orange = very low."))

    domains = sheet.extras.get("domains", [])
    membrane = sheet.extras.get("uniprot", {}).get("membrane", [])
    for start, end in uncertain_stretches(scores):
        sheet.add(Fact("prediction",
                       f"Amino acids {start}-{end} have low prediction confidence (pLDDT below 70), "
                       f"{describe_location(start, end, domains, membrane)}.",
                       source, url, Trust.AI_PREDICTED,
                       hint="Hover over the yellow/orange parts of the model to see their scores."))

    sheet.add(Fact("prediction",
                   "This is an AI prediction, not a lab measurement. pLDDT scores how confident the model is about the local shape around each amino acid; it does not tell you how reliably separate domains are placed relative to each other.",
                   source, url, Trust.AI_PREDICTED))
    sheet.extras["plddt"] = scores

