"""The look of the web page: colours, spacing, cards and badges.

This file only changes how things LOOK. It never changes what the report says: every
card shows a Fact or a Gap exactly as collected.

Plain-language notes:
  - CSS is the language that styles web pages (colours, fonts, spacing). STYLES below is
    one block of CSS added to the page.
  - The small functions below each return a piece of HTML (the language of web pages)
    for one visual element, such as a summary card or an evidence badge.
  - Accessibility: badges always show their text (not colour alone), colours meet
    contrast guidelines on white, and pictures carry a text description for screen readers.
"""

import html as _html

import streamlit as st

from .education import TRUST_EXPLAINED
from .facts import Fact, FactSheet, Gap, Trust
from .sources.alphafold import BANDS

NAVY = "#1b3a5c"
TEAL = "#2f7f7a"
OFF_WHITE = "#f8f7f3"

TRUST_COLOURS = {  # dark enough for white text (contrast ratio at least 4.5:1)
    Trust.LAB_MEASURED: "#1b6e3a", Trust.EXPERT_REVIEWED: "#1f4f99", Trust.HAND_CHECKED: "#5b3a9e",
    Trust.COMPUTER_INFERRED: "#8a5300", Trust.AI_PREDICTED: "#a83226", Trust.TEXT_MINED: "#5a6670",
    Trust.CURATED_DRAFT: "#6b5330",
}
BAND_COLOURS = {"very high": "#0053d6", "confident": "#65cbf3", "low": "#ffdb13", "very low": "#ff7d45"}

STYLES = f"""
<style>
:root {{ --mpb-navy: {NAVY}; --mpb-teal: {TEAL}; --mpb-off: {OFF_WHITE}; }}
.block-container {{ max-width: 1100px; padding-top: 3.5rem; }}
h1, h2, h3 {{ color: var(--mpb-navy); letter-spacing: -0.01em; }}
h3 {{ font-size: 1.15rem !important; margin-top: 1.2rem !important; }}
p, li {{ line-height: 1.6; }}
a {{ color: var(--mpb-teal); }}

.mpb-hero {{ background: linear-gradient(135deg, {NAVY} 0%, #24506f 100%); color: white;
  border-radius: 14px; padding: 2rem 2rem 1.6rem; margin: .8rem 0 1.2rem; }}
.mpb-hero h1 {{ color: white; font-size: 2rem; margin: 0 0 .4rem; padding: 0; }}
.mpb-hero p {{ color: #dfe8ee; font-size: 1.05rem; margin: 0; max-width: 46rem; }}
.mpb-hero .mpb-tag {{ display: inline-block; background: rgba(255,255,255,.14); border-radius: 999px;
  padding: .15rem .7rem; font-size: .8rem; margin-top: .9rem; margin-right: .4rem; }}

.mpb-card {{ background: white; border: 1px solid #dde3e6; border-radius: 10px; padding: .9rem 1rem;
  margin-bottom: .6rem; }}
.mpb-card h4 {{ margin: 0 0 .25rem; font-size: 1rem; color: var(--mpb-navy); }}
.mpb-card p {{ margin: 0; color: #4a5866; font-size: .9rem; }}

.mpb-grid {{ display: flex; flex-wrap: wrap; gap: .6rem; margin: .4rem 0 1rem; }}
.mpb-stat {{ flex: 1 1 150px; background: white; border: 1px solid #dde3e6; border-top: 3px solid var(--mpb-teal);
  border-radius: 10px; padding: .7rem .9rem; min-width: 0; }}
.mpb-stat .label {{ font-size: .75rem; text-transform: uppercase; letter-spacing: .05em; color: #5a6670; }}
.mpb-stat .value {{ font-size: 1.05rem; font-weight: 600; color: var(--mpb-navy); overflow-wrap: anywhere; }}
.mpb-stat .sub {{ font-size: .8rem; color: #5a6670; }}

.mpb-report-head h2 {{ margin: .2rem 0 0; font-size: 1.6rem; color: var(--mpb-navy); }}
.mpb-report-head p {{ margin: .15rem 0 .3rem; color: #4a5866; }}
.mpb-report-head .mpb-subtitle {{ font-size: 1.05rem; color: #3b4a59; }}

.mpb-fact {{ background: white; border: 1px solid #e2e7ea; border-left: 4px solid var(--mpb-teal);
  border-radius: 8px; padding: .65rem .9rem; margin-bottom: .5rem; }}
.mpb-fact .text {{ margin: 0 0 .35rem; color: #1a2433; line-height: 1.55; }}
.mpb-fact .meta {{ font-size: .8rem; color: #5a6670; display: flex; flex-wrap: wrap; gap: .3rem .6rem;
  align-items: center; }}
.mpb-fact .fid {{ font-weight: 600; color: var(--mpb-navy); }}
.mpb-gap {{ background: #f3f1ea; border: 1px dashed #b9b3a3; border-radius: 8px; padding: .6rem .9rem;
  margin-bottom: .5rem; font-size: .9rem; color: #4a4536; }}
.mpb-note {{ background: #e6f0ef; border-left: 4px solid var(--mpb-teal); border-radius: 8px;
  padding: .6rem .9rem; margin: .4rem 0 .8rem; color: #1a2433; }}

.mpb-qa {{ background: white; border: 1px solid #dde3e6; border-top: 3px solid var(--mpb-teal);
  border-radius: 12px; padding: 1rem 1.1rem .6rem; margin: .4rem 0 1rem; }}
.mpb-qa h3 {{ margin: 0 0 .6rem !important; }}
.mpb-qa-row {{ border-top: 1px solid #eef1f3; padding: .6rem 0; }}
.mpb-qa-row:first-of-type {{ border-top: none; padding-top: 0; }}
.mpb-qa-row h4 {{ margin: 0 0 .2rem; font-size: .92rem; color: var(--mpb-teal);
  text-transform: uppercase; letter-spacing: .04em; }}
.mpb-qa .qa-answer {{ margin: 0 0 .35rem; color: #1a2433; font-size: 1.02rem; line-height: 1.6; }}
.mpb-qa .qa-none {{ color: #5a6670; font-size: .95rem; }}
.mpb-qa .meta {{ font-size: .8rem; color: #5a6670; display: flex; flex-wrap: wrap;
  gap: .3rem .6rem; align-items: center; }}
.mpb-qa .fid {{ font-weight: 600; color: var(--mpb-navy); }}

.mpb-halves {{ display: flex; flex-wrap: wrap; gap: .7rem; margin: .8rem 0 .2rem; }}
.mpb-half {{ flex: 1 1 260px; background: var(--mpb-off); border: 1px solid #e4e8ea; border-radius: 10px;
  padding: .7rem .9rem; }}
.mpb-half h4 {{ margin: 0 0 .3rem; font-size: .95rem; color: var(--mpb-navy); }}
.mpb-half p {{ margin: 0 0 .3rem; font-size: .95rem; color: #1a2433; }}
.mpb-half .qa-none {{ color: #5a6670; }}
.mpb-concepts-head {{ margin: 1rem 0 .4rem; font-size: .95rem; color: var(--mpb-navy); }}
.mpb-chips {{ display: flex; flex-wrap: wrap; gap: .35rem; margin-bottom: .6rem; }}
.mpb-chip {{ background: #e6f0ef; color: #1f5d59; border-radius: 999px; padding: .15rem .7rem;
  font-size: .85rem; cursor: help; }}
.mpb-concept-list {{ margin: .2rem 0 .4rem 1.1rem; font-size: .92rem; color: #1a2433; }}
.mpb-concept-list li {{ margin-bottom: .3rem; }}

.mpb-table {{ width: 100%; border-collapse: collapse; font-size: .92rem; margin: .4rem 0 .6rem; }}
.mpb-table th {{ text-align: left; font-size: .78rem; text-transform: uppercase; letter-spacing: .04em;
  color: #5a6670; border-bottom: 2px solid #dde3e6; padding: .4rem .5rem; }}
.mpb-table td {{ border-bottom: 1px solid #eef1f3; padding: .55rem .5rem; vertical-align: top;
  color: #1a2433; }}
.mpb-table td.num {{ white-space: nowrap; }}
.mpb-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: .4rem; }}

.mpb-badge {{ color: white; border-radius: 4px; padding: .05rem .45rem; font-size: .72rem; font-weight: 600;
  white-space: nowrap; }}
.mpb-legend-row {{ margin: .3rem 0; font-size: .9rem; }}
.mpb-row-title {{ font-weight: 600; color: var(--mpb-navy); }}
.mpb-row-sub {{ font-size: .85rem; color: #4a5866; }}
.mpb-pill {{ display: inline-block; background: #e6f0ef; color: #1f5d59; border-radius: 999px; padding: 0 .5rem;
  font-size: .72rem; margin-right: .25rem; }}

.mpb-steps {{ display: flex; flex-wrap: wrap; gap: .6rem; margin-top: 1rem; }}
.mpb-step {{ flex: 1 1 220px; background: white; border: 1px solid #dde3e6; border-radius: 10px; padding: .8rem 1rem; }}
.mpb-step b {{ color: var(--mpb-navy); }}
.mpb-brand {{ font-weight: 700; color: var(--mpb-navy); font-size: 1.1rem; margin-bottom: .6rem; }}

@media (max-width: 760px) {{
  /* The domains table becomes one card per domain, so nothing is squeezed off a phone. */
  .mpb-table thead {{ display: none; }}
  .mpb-table tr {{ display: block; border: 1px solid #dde3e6; border-radius: 10px;
    padding: .5rem .7rem; margin-bottom: .5rem; background: white; }}
  .mpb-table td {{ display: block; border: none; padding: .15rem 0; }}
  .mpb-table td::before {{ content: attr(data-label); display: block; font-size: .7rem;
    text-transform: uppercase; letter-spacing: .04em; color: #5a6670; }}
  .mpb-table td:first-child::before {{ content: none; }}
}}

@media (max-width: 640px) {{
  .mpb-hero {{ padding: 1.3rem 1.1rem; }}
  .mpb-hero h1 {{ font-size: 1.5rem; }}
  .block-container {{ padding-left: .8rem; padding-right: .8rem; }}
}}
</style>
"""


def esc(text) -> str:
    return _html.escape(str(text if text is not None else ""))


def html(snippet: str) -> None:
    st.html(snippet)


def inject_styles() -> None:
    st.html(STYLES)


def sidebar_brand() -> str:
    return '<div class="mpb-brand">🧫 Microbial Protein Brief</div>'


def hero() -> str:
    return (
        '<section class="mpb-hero" aria-label="About this tool">'
        "<h1>Microbial Protein Brief</h1>"
        "<p>Plain-language reports on microbial proteins, assembled from public scientific databases. "
        "Every fact links to its source, shows how it was produced, and when it was retrieved.</p>"
        '<span class="mpb-tag">UniProt</span><span class="mpb-tag">InterPro</span>'
        '<span class="mpb-tag">RCSB PDB</span><span class="mpb-tag">AlphaFold DB</span>'
        '<span class="mpb-tag">STRING</span>'
        "</section>"
    )


def how_it_works() -> str:
    steps = [
        ("1. Identify", "Pick the exact UniProt entry. Gene names are shared, so check the organism."),
        ("2. Collect", "Records are gathered from five public databases, each with a source link and date."),
        ("3. Read and reuse", "Browse the report by topic, download it, or take it to your own AI assistant."),
    ]
    cards = "".join(f'<div class="mpb-step"><b>{esc(t)}</b><br>{esc(d)}</div>' for t, d in steps)
    return f'<h3>How it works</h3><div class="mpb-steps">{cards}</div>'


def library_row(entry: dict, ready: bool) -> str:
    pills = "".join(f'<span class="mpb-pill">{esc(b)}</span>' for b in entry["basis"])
    status = "Saved report" if ready else "Live lookup"
    return (f'<div><span class="mpb-row-title">{esc(entry["label"])}</span> '
            f'<span class="mpb-row-sub">· <i>{esc(entry["organism"])}</i> · {esc(entry["accession"])} · {status}</span>'
            f'<br>{pills}<span class="mpb-row-sub">{esc(entry["why"])}</span></div>')


def match_card(candidate: dict, featured: bool) -> str:
    """One search result, written so a beginner can tell the matches apart."""
    tag = ('<span class="mpb-pill">Featured in this library</span>' if featured else "")
    review = ("Reviewed entry (checked by UniProt curators)" if candidate.get("reviewed")
              else "Unreviewed entry (annotated automatically)")
    length = f'{candidate["length"]} amino acids' if candidate.get("length") else "length unknown"
    gene = f'gene <i>{esc(candidate["gene"])}</i>' if candidate.get("gene") else "no gene name"
    return (f'<div><span class="mpb-row-title">{esc(candidate["name"])}</span> {tag}'
            f'<br><span class="mpb-row-sub">From <i>{esc(candidate["organism"])}</i> · {gene} · '
            f'{esc(length)}</span>'
            f'<br><span class="mpb-row-sub">UniProt {esc(candidate["accession"])} · {esc(review)}</span></div>')


def summary_provenance(sheet: FactSheet) -> str:
    """Where this page's plain-language summaries came from, for the Sources tab."""
    from . import overview            # imported here to keep this module import-light

    rows = []
    for line in overview.quick_answer(sheet) + overview.function_explainer(sheet):
        if line.missing or not line.note:
            continue
        links = " · ".join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["name"])}</a>'
                           for s in line.sources if s.get("url"))
        rows.append(f'<div class="mpb-fact"><p class="text"><b>{esc(line.question)}</b> '
                    f"{esc(line.note)}</p>"
                    f'<div class="meta">{trust_badge(line.trust)}{links}'
                    f"<span>{esc(line.retrieved)}</span></div></div>")
    drafted = [r for r in overview.domain_table(sheet) if r["plain"]]
    if drafted:
        verified = sum(1 for r in drafted if r["plain_status"] == "verified")
        rows.append(f'<div class="mpb-fact"><p class="text"><b>Domain explanations</b> '
                    f"{len(drafted)} domain sentence(s) on this page were written for this project "
                    f"from the InterPro entries linked in the Domains tab; {verified} of them have "
                    f"been checked by the curator.</p></div>")
    if not rows:
        return '<div class="mpb-gap">This report uses no plain-language summaries: every line comes ' \
               "straight from a database record.</div>"
    return "".join(rows)


def trust_badge(trust: Trust) -> str:
    meaning = esc(TRUST_EXPLAINED[trust.name])
    return (f'<span class="mpb-badge" title="{meaning}" style="background:{TRUST_COLOURS[trust]}">'
            f"{esc(trust.value)}</span>")


def report_header(title: str, info: dict, accession: str, retrieved: str) -> str:
    """Name, then organism and accession, then one quiet line of provenance."""
    gene = f" · gene <i>{esc(info.get('gene'))}</i>" if info.get("gene") else ""
    taxon = f" · taxon {esc(info['taxon_id'])}" if info.get("taxon_id") else ""
    reviewed = ("reviewed (Swiss-Prot) entry" if info.get("reviewed")
                else "unreviewed (TrEMBL) entry")
    return (f'<div class="mpb-report-head"><h2>{esc(title)}</h2>'
            f'<p class="mpb-subtitle"><i>{esc(info.get("organism", "organism not named"))}</i> · '
            f"UniProt {esc(accession)}{gene}</p>"
            f'<p class="mpb-row-sub">{reviewed}{taxon} · database records retrieved '
            f"{esc(retrieved)}</p></div>")


def summary_cards(sheet: FactSheet) -> str:
    """The three numbers worth seeing before anything else."""
    info = sheet.extras.get("uniprot", {})
    domains = sheet.extras.get("domains") or []
    pdb_count = len(info.get("pdb_ids") or [])
    plddt = sheet.extras.get("plddt") or []
    stats = [
        ("Sequence length", f"{esc(info.get('length', '?'))} aa", "amino acids"),
        ("Domains", str(len(domains)), "InterPro matches"),
        ("Structures", f"{pdb_count} in PDB",
         f"AlphaFold mean pLDDT {sum(plddt) / len(plddt):.0f}" if plddt else "no AlphaFold model"),
    ]
    cards = "".join(f'<div class="mpb-stat"><div class="label">{label}</div><div class="value">{value}</div>'
                    f'<div class="sub">{sub}</div></div>' for label, value, sub in stats)
    return f'<div class="mpb-grid" role="list" aria-label="Protein summary">{cards}</div>'


def quick_answer(lines, title: str = "Quick answer") -> str:
    """The plain-language box at the top of a report: one question and answer per row.

    Each row shows its evidence label and source links, and a row with nothing found says
    so plainly, so the box can never look more certain than the material behind it.
    """
    rows = []
    for line in lines:
        if line.missing:
            body = (f'<p class="qa-answer qa-none">{esc(line.text)}</p>'
                    '<div class="meta"><span class="mpb-badge" style="background:#5a6670">'
                    "Not available</span></div>")
        else:
            links = " · ".join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">'
                               f'{esc(s["name"])}</a>' for s in _unique(line.sources))
            ids = f'<span class="fid">{esc(" ".join(line.fact_ids))}</span>' if line.fact_ids else ""
            date = f"<span>retrieved {esc(line.retrieved)}</span>" if line.retrieved else ""
            note = f'<span title="{esc(line.note)}">ⓘ</span>' if line.note else ""
            body = (f'<p class="qa-answer">{esc(line.text)}</p>'
                    f'<div class="meta">{trust_badge(line.trust)}{ids}{links}{date}{note}</div>')
        rows.append(f'<div class="mpb-qa-row"><h4>{esc(line.question)}</h4>{body}</div>')
    return (f'<section class="mpb-qa" aria-label="{esc(title)}"><h3>{esc(title)}</h3>'
            + "".join(rows) + "</section>")


def _unique(sources):
    """Each source once, in the order it was added (a protein's own entry can repeat)."""
    seen, kept = set(), []
    for source in sources:
        url = source.get("url")
        if url and url not in seen:
            seen.add(url)
            kept.append(source)
    return kept


def _citation(line) -> str:
    """The small line of sources and labels under a plain-language paragraph."""
    links = " · ".join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["name"])}</a>'
                       for s in _unique(line.sources))
    ids = f'<span class="fid">{esc(" ".join(line.fact_ids))}</span>' if line.fact_ids else ""
    date = f"<span>{esc(line.retrieved)}</span>" if line.retrieved else ""
    return f'<div class="meta">{trust_badge(line.trust)}{ids}{links}{date}</div>'


def glance_panel(panel: dict) -> str:
    """The top of the Overview: one summary, then the organism and why it matters."""
    glance, organism, importance = panel["glance"], panel["organism"], panel["importance"]
    if glance.missing:
        body = f'<p class="qa-answer qa-none">{esc(glance.text)}</p>'
    else:
        body = f'<p class="qa-answer">{esc(glance.text)}</p>{_citation(glance)}'
    cards = []
    for title, line in [("The organism", organism), ("Why it matters", importance)]:
        inner = (f'<p class="qa-none">{esc(line.text)}</p>' if line.missing
                 else f"<p>{esc(line.text)}</p>{_citation(line)}")
        cards.append(f'<div class="mpb-half"><h4>{esc(title)}</h4>{inner}</div>')
    concepts = ""
    if panel["concepts"]:
        chips = "".join(f'<span class="mpb-chip" title="{esc(c["plain"])}">{esc(c["term"])}</span>'
                        for c in panel["concepts"])
        concepts = f'<h4 class="mpb-concepts-head">Key concepts</h4><div class="mpb-chips">{chips}</div>'
    return ('<section class="mpb-qa" aria-label="At a glance"><h3>At a glance</h3>'
            f'{body}<div class="mpb-halves">{"".join(cards)}</div>{concepts}</section>')


def concept_list(concepts: list[dict]) -> str:
    """The key concepts written out, for readers who cannot hover (phones, screen readers)."""
    items = "".join(f'<li><b>{esc(c["term"])}</b> — {esc(c["plain"])} '
                    + (f'<a href="{esc(c["source"]["url"])}" target="_blank" rel="noopener">'
                       f'{esc(c["source"].get("name", "source"))}</a>' if c.get("source", {}).get("url") else "")
                    + "</li>" for c in concepts)
    return f'<ul class="mpb-concept-list">{items}</ul>'


def domain_diagram(rows: list[dict], length: int) -> str:
    """A bar the width of the protein, with each InterPro domain drawn where it sits."""
    if not length:
        length = max((r["end"] for r in rows), default=1)
    width, bar_y, bar_h = 800, 34, 46
    x = lambda pos: (pos - 1) / length * width
    parts = [f'<rect x="0" y="{bar_y + bar_h / 2 - 7:.0f}" width="{width}" height="14" rx="7" fill="#dfe5e8"/>']
    for row in rows:
        left, right = x(row["start"]), x(row["end"] + 1)
        box = max(right - left, 6)
        parts.append(
            f'<rect x="{left:.1f}" y="{bar_y}" width="{box:.1f}" height="{bar_h}" rx="8" '
            f'fill="{row["colour"]}"><title>{esc(row["name"])} ({row["start"]}-{row["end"]})</title></rect>'
            f'<text x="{left + box / 2:.1f}" y="{bar_y + bar_h / 2 + 6:.0f}" text-anchor="middle" '
            f'font-size="17" font-weight="700" fill="white">{row["number"]}</text>'
            f'<text x="{left + box / 2:.1f}" y="{bar_y - 10:.0f}" text-anchor="middle" font-size="13" '
            f'fill="#1a2433">{row["start"]}–{row["end"]}</text>')
    ticks = [1] + [round(length * f / 5) for f in range(1, 5)] + [length]
    axis_y = bar_y + bar_h + 16
    for tick in ticks:
        pos = min(max(x(tick), 2), width - 2)
        anchor = "start" if pos < 20 else "end" if pos > width - 20 else "middle"
        parts.append(f'<line x1="{pos:.1f}" y1="{axis_y}" x2="{pos:.1f}" y2="{axis_y + 7}" '
                     f'stroke="#7d8a93" stroke-width="2"/>'
                     f'<text x="{pos:.1f}" y="{axis_y + 24}" text-anchor="{anchor}" font-size="13" '
                     f'fill="#4a5866">{tick}</text>')
    parts.append(f'<text x="{width / 2:.0f}" y="{axis_y + 46}" text-anchor="middle" font-size="13" '
                 f'fill="#5a6670">Amino acid position</text>')
    described = "; ".join(f'{r["number"]}. {r["name"]} at {r["start"]} to {r["end"]}' for r in rows)
    return (f'<svg role="img" aria-label="Domain positions along {length} amino acids: {esc(described)}" '
            f'viewBox="0 0 {width} {axis_y + 60}" width="100%" xmlns="http://www.w3.org/2000/svg">'
            + "".join(parts) + "</svg>")


def domain_table(rows: list[dict]) -> str:
    """One table: what each domain is, what it does, where it sits and how sure we are."""
    body = []
    for row in rows:
        plain = (esc(row["plain"]) if row["plain"]
                 else "<i>No plain-language summary yet. InterPro's own description is below.</i>")
        body.append(
            f'<tr><td data-label="Domain"><span class="mpb-dot" style="background:{row["colour"]}">'
            f'</span><b>{row["number"]}. {esc(row["name"])}</b></td>'
            f'<td data-label="InterPro"><a href="{esc(row["url"])}" target="_blank" rel="noopener">'
            f'{esc(row["ipr"])}</a></td>'
            f'<td data-label="Biological role">{plain}</td>'
            f'<td class="num" data-label="Position">{row["start"]}–{row["end"]}</td>'
            f'<td class="num" data-label="Length">{row["length"]} aa</td>'
            f'<td class="mpb-row-sub" data-label="Evidence">{esc(row["evidence"])}</td></tr>')
    return ('<table class="mpb-table"><thead><tr><th>Domain</th><th>InterPro</th>'
            "<th>Biological role</th><th>Position</th><th>Length</th><th>Evidence</th></tr></thead>"
            f'<tbody>{"".join(body)}</tbody></table>')


def domain_summary_row(row: dict) -> str:
    """One row of the domains table: position, plain-language role and the InterPro link."""
    if row["plain"]:
        plain = esc(row["plain"])
        tag = ("" if row["plain_status"] == "verified"
               else '<span class="mpb-pill" title="Written for this project, not yet checked '
                    'by the curator">project draft</span>')
    else:
        plain = ("<i>No plain-language summary written yet. InterPro's own description is below.</i>")
        tag = ""
    return (f'<div class="mpb-fact"><p class="text"><b>{esc(row["name"])}</b> '
            f'<span class="mpb-row-sub">· amino acids {row["start"]}–{row["end"]} '
            f'({row["length"]} aa)</span></p>'
            f'<p class="text">{plain} {tag}</p>'
            f'<div class="meta"><a href="{esc(row["url"])}" target="_blank" rel="noopener">'
            f'{esc(row["ipr"])} on InterPro</a></div></div>')


def note_box(text: str) -> str:
    return f'<div class="mpb-note">{esc(text)}</div>'


def fact_card(fact: Fact) -> str:
    hint = f'<span title="Where to look on the source page">🔎 {esc(fact.hint)}</span>' if fact.hint else ""
    return (f'<div class="mpb-fact"><p class="text"><span class="fid">[{esc(fact.id)}]</span> {esc(fact.text)}</p>'
            f'<div class="meta">{trust_badge(fact.trust)}'
            f'<a href="{esc(fact.source_url)}" target="_blank" rel="noopener">{esc(fact.source_name)}</a>'
            f"<span>retrieved {esc(fact.retrieved)}</span>{hint}</div></div>")


def gap_card(gap: Gap, show_section: str = "") -> str:
    where = esc(show_section) if show_section else esc(gap.source_name)
    return f'<div class="mpb-gap"><b>Not available</b> ({where}): {esc(gap.reason)}</div>'


def confidence_picture(scores: list[float], domains: list[dict]) -> str:
    """AlphaFold explainer: one coloured stripe per amino acid, InterPro domains underneath."""
    n = len(scores)
    width, bar_h = 800, 28
    x = lambda pos: (pos - 1) / n * width  # amino acid number -> position on the picture
    low = sum(1 for s in scores if s < 70)
    description = (f"Confidence along {n} amino acids: {n - low} at or above 70, {low} below 70. "
                   + "; ".join(f"{d.get('name') or d.get('ipr')} at {d['start']}-{d['end']}" for d in domains))
    parts = []
    for i, score in enumerate(scores, start=1):
        colour = next(BAND_COLOURS[name] for lowest, name, _ in BANDS if score >= lowest)
        parts.append(f'<rect x="{x(i):.2f}" y="0" width="{width / n + 0.5:.2f}" height="{bar_h}" fill="{colour}">'
                     f"<title>Amino acid {i}: pLDDT {score:.0f}</title></rect>")
    y = bar_h + 10
    for row, d in enumerate(domains):
        top = y + (row % 2) * 26  # alternate rows so neighbouring labels do not overlap
        w = x(d["end"] + 1) - x(d["start"])
        label = esc(d.get("name") or d.get("ipr") or "domain")
        parts.append(f'<rect x="{x(d["start"]):.1f}" y="{top}" width="{w:.1f}" height="20" rx="4" fill="#dfe5e8" stroke="#7d8a93">'
                     f'<title>{label} ({d["start"]}-{d["end"]})</title></rect>'
                     f'<text x="{x(d["start"]) + 4:.1f}" y="{top + 14}" font-size="11" fill="#1a2433">'
                     f"{label[: max(3, int(w / 6.5))]}</text>")
    total_h = y + 56
    parts.append(f'<text x="0" y="{total_h - 2}" font-size="11" fill="#4a5866">1</text>'
                 f'<text x="{width - 30}" y="{total_h - 2}" font-size="11" fill="#4a5866">{n}</text>')
    return (f'<svg role="img" aria-label="{esc(description)}" viewBox="0 0 {width} {total_h}" width="100%" '
            f'xmlns="http://www.w3.org/2000/svg">' + "".join(parts) + "</svg>")


def confidence_legend() -> str:
    ranges = {"very high": "90-100", "confident": "70-90", "low": "50-70", "very low": "below 50"}
    items = [f'<span style="display:inline-block;width:14px;height:14px;background:{c};border:1px solid #999;'
             f'vertical-align:middle;margin-right:4px;"></span>{name} ({ranges[name]})'
             for name, c in BAND_COLOURS.items()]
    return '<div style="font-size:0.85em;display:flex;flex-wrap:wrap;gap:.3rem 1rem;">' + "".join(
        f"<span>{i}</span>" for i in items) + "</div>"
