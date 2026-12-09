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

TRUST_COLOURS = {  # a restrained scientific palette; each is dark enough for white text
    Trust.EXPERIMENTAL: "#1b6e3a",      # forest green
    Trust.EXPERT_REVIEWED: "#1f4f99",   # navy blue
    Trust.SOURCE_REVIEWED: "#1f5d59",   # teal
    Trust.COMPUTATIONAL: "#8a5300",     # muted amber
    Trust.AI_PREDICTED: "#5f4494",      # muted purple
    Trust.PENDING_REVIEW: "#5a6670",    # neutral grey
    Trust.MIXED: "#4a5a6b",             # slate blue-grey
    Trust.UNSPECIFIED: "#4f5a63",       # neutral grey: no classification is being claimed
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

/* Home page: the welcome band holds the hero text and the search box together. */
.st-key-mpb_hero {{ background: linear-gradient(135deg, #1b3a5c 0%, #24506f 65%, #2a5f71 100%);
  border-radius: 16px; padding: 2.1rem 2.1rem 1.5rem; margin: .4rem 0 1rem; }}
.st-key-mpb_hero label, .st-key-mpb_hero summary, .st-key-mpb_hero small,
.st-key-mpb_hero [data-testid="stWidgetLabel"] * {{ color: #eaf2f6 !important; }}
.st-key-mpb_hero [data-testid="stForm"] {{ border: none; padding: 0; }}
.st-key-mpb_hero [data-baseweb="input"] {{ border-radius: 10px; border: none; }}
.st-key-mpb_hero input {{ font-size: 1.05rem !important; padding: .8rem .6rem !important;
  color: #16222e !important; background: white !important; }}
.st-key-mpb_hero [data-baseweb="base-input"] {{ background: white !important; }}
/* The search action: teal on navy, so it is clearly the next step. */
.st-key-mpb_hero [data-testid="stBaseButton-primaryFormSubmit"] {{ background: var(--mpb-teal);
  border: 1px solid var(--mpb-teal); color: white; font-weight: 600; }}
.st-key-mpb_hero [data-testid="stBaseButton-primaryFormSubmit"]:hover {{ background: #26635f;
  border-color: #26635f; color: white; }}
.st-key-mpb_hero [data-testid="stExpander"] {{ border: none; background: rgba(255,255,255,.08);
  border-radius: 10px; }}
.mpb-hero {{ position: relative; padding: 0; margin: 0 0 1.1rem; }}
.mpb-hero h1 {{ color: white; font-size: 2.2rem; margin: 0 0 .3rem; padding: 0; letter-spacing: -.02em; }}
.mpb-hero .mpb-hero-lead {{ color: #9fe3da; font-size: 1.22rem; margin: 0 0 .5rem; font-weight: 500; }}
.mpb-hero p {{ color: #d7e3ea; font-size: 1.02rem; margin: 0; max-width: 33rem; line-height: 1.6; }}
.mpb-hero-text {{ position: relative; z-index: 1; }}
.mpb-hero-art {{ position: absolute; right: -.6rem; top: -1.4rem; width: 225px; height: 185px;
  pointer-events: none; }}
.mpb-hero-tags {{ margin: .2rem 0 .1rem; }}
.mpb-hero-tags .mpb-tag {{ display: inline-block; background: rgba(255,255,255,.14); color: #eaf2f6;
  border-radius: 999px; padding: .2rem .75rem; font-size: .8rem; margin: .35rem .4rem 0 0; }}

.mpb-highlights {{ display: flex; flex-wrap: wrap; gap: .7rem; margin: .2rem 0 .3rem; }}
.mpb-highlight {{ flex: 1 1 180px; background: white; border: 1px solid #e3e8ea; border-radius: 12px;
  padding: 1rem .8rem; text-align: center; }}
.mpb-highlight .value {{ font-size: 1.7rem; font-weight: 700; color: var(--mpb-teal); line-height: 1.1; }}
.mpb-highlight .label {{ font-size: .9rem; color: #4a5866; margin-top: .25rem; }}

.mpb-access {{ display: flex; align-items: center; justify-content: center; gap: .4rem;
  margin: .1rem 0 .3rem; font-size: .88rem; color: #5a6670; }}
.mpb-about {{ background: white; border: 1px solid #e3e8ea; border-radius: 12px;
  padding: 1rem 1.2rem .9rem; margin: .4rem 0 .2rem; }}
.mpb-about h3 {{ margin: 0 0 .4rem !important; }}
.mpb-about p {{ margin: 0 0 .5rem; font-size: .95rem; color: #3b4a59; }}
.mpb-about p:last-child {{ margin-bottom: 0; }}
.mpb-theme {{ min-height: 6rem; }}
.mpb-theme h4 {{ margin: .45rem 0 .2rem; font-size: 1.05rem; color: var(--mpb-navy); }}
.mpb-theme p {{ margin: 0; font-size: .92rem; color: #4a5866; }}
.mpb-example {{ display: flex; align-items: baseline; flex-wrap: wrap; gap: .45rem; }}
.mpb-example .mpb-icon, .mpb-theme .mpb-icon {{ vertical-align: middle; }}
.mpb-icon {{ display: inline-block; }}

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
.mpb-relevance-head {{ margin: .7rem 0 .15rem !important; font-size: .78rem; font-weight: 600;
  text-transform: uppercase; letter-spacing: .04em; color: #5a6670; }}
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
.mpb-step {{ flex: 1 1 220px; background: white; border: 1px solid #dde3e6; border-radius: 12px;
  padding: .9rem 1rem; }}
.mpb-step b {{ color: var(--mpb-navy); display: block; margin: .35rem 0 .2rem; }}
.mpb-step p {{ margin: 0; font-size: .92rem; color: #4a5866; }}
.mpb-brand {{ font-weight: 700; color: var(--mpb-navy); font-size: 1.1rem; margin-bottom: .6rem;
  display: flex; align-items: center; gap: .45rem; }}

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

@media (max-width: 760px) {{
  /* A phone sees a shorter hero and three metrics side by side, still readable. */
  .mpb-hero-art {{ display: none; }}
  .st-key-mpb_hero {{ padding: 1.1rem .9rem .8rem; }}
  .mpb-hero {{ margin-bottom: .7rem; }}
  .mpb-hero h1 {{ font-size: 1.55rem; margin-bottom: .2rem; }}
  .mpb-hero .mpb-hero-lead {{ font-size: 1.02rem; margin-bottom: .35rem; }}
  .mpb-hero p {{ font-size: .95rem; line-height: 1.5; }}
  .mpb-hero-tags .mpb-tag {{ font-size: .72rem; padding: .12rem .55rem; }}
  .mpb-highlights {{ gap: .4rem; }}
  .mpb-highlight {{ flex: 1 1 0; min-width: 0; padding: .55rem .35rem; border-radius: 10px; }}
  .mpb-highlight .value {{ font-size: 1.25rem; }}
  .mpb-highlight .label {{ font-size: .72rem; line-height: 1.25; }}
  .mpb-theme {{ min-height: 0; }}
}}

@media (max-width: 640px) {{
  .mpb-hero h1 {{ font-size: 1.55rem; }}
  .block-container {{ padding-left: .8rem; padding-right: .8rem; }}
}}
</style>
"""


def esc(text) -> str:
    return _html.escape(str(text if text is not None else ""))


def html(snippet: str) -> None:
    st.html(snippet)


def markup(snippet: str) -> None:
    """Like html(), but for snippets that contain SVG, which st.html() strips out."""
    st.markdown(snippet, unsafe_allow_html=True)


def inject_styles() -> None:
    st.html(STYLES)


def sidebar_brand() -> str:
    return ('<div class="mpb-brand">' + icon("microscope", 20, NAVY)
            + "<span>Microbial Protein Brief</span></div>")


ICONS = {   # original decorative line icons, drawn for this project (no third-party assets)
    "shield": '<path d="M12 3l7 3v5.5c0 4.2-2.9 7.6-7 8.5-4.1-.9-7-4.3-7-8.5V6l7-3z"/>'
              '<path d="M9 12.2l2 2 4-4.2"/>',
    "gear": '<circle cx="12" cy="12" r="3.2"/>'
            '<path d="M12 3.2v2.1M12 18.7v2.1M3.2 12h2.1M18.7 12h2.1'
            'M5.9 5.9l1.5 1.5M16.6 16.6l1.5 1.5M18.1 5.9l-1.5 1.5M7.4 16.6l-1.5 1.5"/>',
    "structure": '<circle cx="12" cy="12" r="2.4"/><circle cx="4.6" cy="7" r="1.8"/>'
                 '<circle cx="19.4" cy="7" r="1.8"/><circle cx="7" cy="19" r="1.8"/>'
                 '<circle cx="18" cy="18.4" r="1.8"/>'
                 '<path d="M6.2 7.9l3.7 2.7M17.8 7.9l-3.7 2.7M8.3 17.6l2.5-3.3M16.6 17l-2.7-3"/>',
    "flask": '<path d="M9.5 3.5h5M10.5 3.5v5.2L5.8 17a2.4 2.4 0 002.1 3.6h8.2a2.4 2.4 0 002.1-3.6'
             'l-4.7-8.3V3.5"/><path d="M8 14.4h8"/>',
    "search": '<circle cx="11" cy="11" r="6.4"/><path d="M15.8 15.8L21 21"/>',
    "book": '<path d="M4 5.2c2.7-.9 5.3-.9 8 0v13.6c-2.7-.9-5.3-.9-8 0V5.2z"/>'
            '<path d="M12 5.2c2.7-.9 5.3-.9 8 0v13.6c-2.7-.9-5.3-.9-8 0"/>',
    "dna": '<path d="M8 3.5c0 5 8 5 8 10s-8 5-8 10" transform="translate(0,-.5)"/>'
           '<path d="M16 3.5c0 5-8 5-8 10s8 5 8 10" transform="translate(0,-.5)"/>'
           '<path d="M9.2 7.5h5.6M8.3 11h7.4M8.3 14h7.4M9.2 17.5h5.6"/>',
    "scissors": '<circle cx="6.5" cy="6.5" r="2.4"/><circle cx="6.5" cy="17.5" r="2.4"/>'
                '<path d="M8.6 8.2L19 19M8.6 15.8L19 5"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2'
           'M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/>',
    "cell": '<circle cx="12" cy="12" r="8.4"/><circle cx="12" cy="12" r="3"/>'
            '<path d="M12 3.6v5.4M12 15v5.4"/>',
    "globe": '<circle cx="12" cy="12" r="8.4"/><path d="M3.6 12h16.8"/>'
             '<path d="M12 3.6c2.6 2.6 2.6 14.2 0 16.8-2.6-2.6-2.6-14.2 0-16.8z"/>',
    "microscope": '<path d="M9.5 4.2l4 2.3-3 5.2-4-2.3z"/><path d="M7.6 11.1l3.4 2"/>'
                  '<path d="M8.6 20.3a6 6 0 004.2-9.6"/><path d="M5.5 20.3h13"/>'
                  '<path d="M12.5 16.8h4"/>',
    "spark": '<path d="M12 3.5l1.9 5.1 5.1 1.9-5.1 1.9L12 17.5l-1.9-5.1L5 10.5l5.1-1.9z"/>'
             '<path d="M18.5 16.5l.8 2.1 2.1.8-2.1.8-.8 2.1-.8-2.1-2.1-.8 2.1-.8z"/>',
}


def icon(name: str, size: int = 24, colour: str = TEAL) -> str:
    """One line icon as inline SVG. Decorative, so it is hidden from screen readers."""
    body = ICONS.get(name, "")
    return (f'<svg class="mpb-icon" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
            f'stroke="{colour}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true" focusable="false">{body}</svg>')


def _hero_illustration() -> str:
    """A decorative drawing of a folded protein chain: original, drawn with plain SVG."""
    return (
        '<svg class="mpb-hero-art" viewBox="0 0 220 180" aria-hidden="true" focusable="false">'
        '<g fill="none" stroke="#6fd3c7" stroke-width="2" stroke-linecap="round" opacity=".55">'
        '<path d="M28 150c18-10 10-34-6-42 18-12 44-4 52-22 8-18-8-32 6-44 12-10 32-6 44 6"/>'
        '<path d="M58 152c22 4 40-6 52-24 12-18 30-24 48-16"/>'
        '<path d="M96 36c16-6 34 2 40 18"/>'
        "</g>"
        '<g fill="#8fe3d8" opacity=".85">'
        '<circle cx="28" cy="150" r="5"/><circle cx="74" cy="86" r="5"/><circle cx="86" cy="42" r="5"/>'
        '<circle cx="124" cy="48" r="5"/><circle cx="110" cy="128" r="5"/><circle cx="158" cy="112" r="5"/>'
        '<circle cx="136" cy="54" r="3"/><circle cx="58" cy="152" r="3"/><circle cx="190" cy="104" r="4"/>'
        "</g>"
        '<g fill="none" stroke="#2f7f7a" stroke-width="1.4" opacity=".5">'
        '<circle cx="186" cy="44" r="16"/><circle cx="186" cy="44" r="7"/>'
        "</g></svg>"
    )


def hero() -> str:
    """The welcome panel at the top of the home page. The search box sits under it."""
    return (
        '<section class="mpb-hero" aria-label="Welcome">'
        + _hero_illustration()
        + '<div class="mpb-hero-text">'
        "<h1>Microbial Protein Brief</h1>"
        '<p class="mpb-hero-lead">Discover the proteins behind microbial life.</p>'
        "<p>Explore protein function, molecular structure and biological significance through five "
        "scientific databases, brought together in one accessible report.</p>"
        "</div></section>"
    )


def hero_tags(names) -> str:
    tags = "".join(f'<span class="mpb-tag">{esc(n)}</span>' for n in names)
    return f'<div class="mpb-hero-tags">{tags}</div>'


def stat_strip(stats, note: str = "") -> str:
    """The three platform highlights under the hero. Each value is counted from the data."""
    cards = "".join(
        f'<div class="mpb-highlight"><div class="value">{esc(value)}</div>'
        f'<div class="label">{esc(label)}</div></div>' for value, label in stats)
    line = (f'<p class="mpb-access">{icon("globe", 16)}<span>{esc(note)}</span></p>' if note else "")
    return f'<div class="mpb-highlights">{cards}</div>{line}'


def theme_head(theme: dict) -> str:
    return (f'<div class="mpb-theme">{icon(theme.get("icon", "spark"), 26)}'
            f'<h4>{esc(theme["name"])}</h4><p>{esc(theme["blurb"])}</p></div>')


def example_head(text: str, why: str, icon_name: str = "search") -> str:
    return (f'<div class="mpb-example">{icon(icon_name, 18)}'
            f'<span class="mpb-row-title">{esc(text)}</span>'
            f'<span class="mpb-row-sub">{esc(why)}</span></div>')


def about_project() -> str:
    """A short, plain explanation of why this site exists. No scientific claims here."""
    return (
        '<section class="mpb-about" aria-label="About the project">'
        "<h3>About the project</h3>"
        "<p>What is known about a single microbial protein is spread across separate databases. "
        "Its sequence and curated notes sit in UniProt, its families and domains in InterPro, its "
        "measured structures in the PDB, a predicted structure in AlphaFold DB and its functional "
        "associations in STRING. Each one is excellent, each has its own vocabulary, and a learner "
        "meeting the subject for the first time rarely knows which to open, or how far to trust what "
        "it says.</p>"
        "<p>Microbial Protein Brief gathers those five records into one readable report, written for "
        "people who are learning. Every statement keeps its source link, an evidence label saying how "
        "it was produced, and the date it was retrieved, and anything missing is shown as a gap rather "
        "than filled in. It is a teaching project, not a clinical or diagnostic tool.</p>"
        "</section>"
    )


def how_it_works() -> str:
    steps = [
        ("search", "1. Discover", "Find a protein by name, gene or accession."),
        ("book", "2. Understand", "Read an accessible scientific report, with every claim sourced."),
        ("spark", "3. Explore", "Investigate the evidence, or carry on learning with your own AI assistant."),
    ]
    cards = "".join(f'<div class="mpb-step">{icon(i, 22)}<b>{esc(t)}</b><p>{esc(d)}</p></div>'
                    for i, t, d in steps)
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
                    f"been reviewed against those entries.</p></div>")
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
        if title == "Why it matters" and panel.get("relevance"):
            # The educational relevance belongs here, not in a banner of its own.
            relevance = panel["relevance"]
            inner += (f'<p class="mpb-relevance-head">Educational relevance</p>'
                      f"<p>{esc(relevance.text)}</p>{_citation(relevance)}")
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


def _domain_lanes(rows: list[dict], x) -> list[int]:
    """Which row of the drawing each domain goes in, so nested domains stay visible.

    InterPro domains often sit inside one another (Cas9 has a short motif inside a longer
    domain). Drawing them on one line hides the inner one, so each domain takes the first
    lane where it does not touch a domain already there.
    """
    lane_ends: list[float] = []
    lanes = []
    for row in rows:
        left, right = x(row["start"]), x(row["end"] + 1)
        for lane, taken_until in enumerate(lane_ends):
            if left >= taken_until + 3:          # a small gap, so blocks never look merged
                lanes.append(lane)
                lane_ends[lane] = right
                break
        else:
            lanes.append(len(lane_ends))
            lane_ends.append(right)
    return lanes


def _label_row(text: str, centre: float, width: float, taken: list[list[tuple]]) -> int | None:
    """Pick a line for a position label that no other label on that line occupies."""
    half = (len(text) * 6.6 + 8) / 2
    left, right = max(centre - half, 0), min(centre + half, width)
    for line, spans in enumerate(taken):
        if all(right <= a or left >= b for a, b in spans):
            spans.append((left, right))
            return line
    return None                                   # no room: the table still gives the position


def domain_diagram(rows: list[dict], length: int) -> str:
    """A bar the width of the protein, with each InterPro domain drawn where it sits.

    Overlapping or nested domains are stacked on their own lines, and a position label is
    only drawn where it fits without touching another one.
    """
    if not length:
        length = max((r["end"] for r in rows), default=1)
    width, top, bar_h, label_h, lane_gap = 800, 30, 40, 16, 6
    x = lambda pos: (pos - 1) / length * width
    lanes = _domain_lanes(rows, x)
    lane_count = max(lanes, default=0) + 1 if rows else 1
    lane_top = lambda lane: top + lane * (bar_h + 2 * label_h + lane_gap)
    # A grey backbone behind every line, so each line reads as the whole sequence.
    parts = [f'<rect x="0" y="{lane_top(lane) + bar_h / 2 - 7:.0f}" width="{width}" height="14" '
             f'rx="7" fill="#dfe5e8"/>' for lane in range(lane_count)]

    label_lines: dict[int, list[list[tuple]]] = {}
    for row, lane in zip(rows, lanes):
        left, right = x(row["start"]), x(row["end"] + 1)
        box = max(right - left, 6)
        y = lane_top(lane)
        parts.append(
            f'<rect x="{left:.1f}" y="{y:.0f}" width="{box:.1f}" height="{bar_h}" rx="8" '
            f'fill="{row["colour"]}"><title>{esc(row["name"])} ({row["start"]}-{row["end"]})</title></rect>'
            f'<text x="{left + box / 2:.1f}" y="{y + bar_h / 2 + 6:.0f}" text-anchor="middle" '
            f'font-size="17" font-weight="700" fill="white">{row["number"]}</text>')
        text = f'{row["start"]}\u2013{row["end"]}'
        lines = label_lines.setdefault(lane, [[], []])
        line = _label_row(text, left + box / 2, width, lines)
        if line is not None:
            label_y = y - 8 - line * label_h
            parts.append(f'<text x="{left + box / 2:.1f}" y="{label_y:.0f}" text-anchor="middle" '
                         f'font-size="13" fill="#1a2433">{text}</text>')

    axis_y = lane_top(lane_count - 1) + bar_h + 16
    ticks = sorted({1, *(round(length * f / 5) for f in range(1, 5)), length})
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
            f'viewBox="-8 0 {width + 16} {axis_y + 60}" width="100%" xmlns="http://www.w3.org/2000/svg">'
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
                    'review">pending scientific review</span>')
    else:
        plain = ("<i>No plain-language summary written yet. InterPro's own description is below.</i>")
        tag = ""
    return (f'<div class="mpb-fact"><p class="text"><b>{esc(row["name"])}</b> '
            f'<span class="mpb-row-sub">· amino acids {row["start"]}–{row["end"]} '
            f'({row["length"]} aa)</span></p>'
            f'<p class="text">{plain} {tag}</p>'
            f'<div class="meta"><a href="{esc(row["url"])}" target="_blank" rel="noopener">'
            f'{esc(row["ipr"])} on InterPro</a></div></div>')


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
