"""The web page. Run it with:   streamlit run app.py

Streamlit turns this Python file into a web page. Each `st.something(...)` line
puts one thing on the page (a heading, a text box, a button...). When the reader
clicks a button, Streamlit simply runs this file again from the top.

What happens when someone asks for a brief:
  1. They type a protein name, gene or UniProt accession.
  2. We search UniProt and show every match, so they pick the RIGHT protein
     (remember the mecA name trap: two different proteins share that gene name).
  3. We collect facts from five databases (brief/collect.py).
  4. Claude writes a draft using only those facts (brief/writer.py).
  5. A second Claude request checks every sentence (brief/checker.py).
  6. We show the checked brief, with sources, trust labels and honest gaps.
"""

import datetime
import html
import os

import streamlit as st

from brief.ai import AIError
from brief.checker import check_draft
from brief.collect import build_factsheet
from brief.facts import Trust
from brief.http import SourceError
from brief.sections import SECTIONS
from brief.sources import uniprot
from brief.sources.alphafold import BANDS
from brief.writer import write_draft

MAX_BRIEFS_PER_DAY = 40  # protects the Claude bill: each NEW brief costs a few cents

# On Streamlit Cloud the key lives in the app's "Secrets" box. The Claude library reads
# it from an environment variable, so we copy it across. The key is never in the code.
try:
    if "ANTHROPIC_API_KEY" in st.secrets:
        os.environ["ANTHROPIC_API_KEY"] = st.secrets["ANTHROPIC_API_KEY"]
except Exception:  # no secrets file when running on your own computer: that's fine
    pass

TRUST_BADGES = {  # colour + one-line meaning for each trust label
    Trust.LAB_MEASURED: ("#1b7f3b", "Measured in a lab experiment."),
    Trust.EXPERT_REVIEWED: ("#1f5fbf", "Checked by a human expert curator."),
    Trust.HAND_CHECKED: ("#6a3fb5", "From a public-health source we checked by hand."),
    Trust.COMPUTER_INFERRED: ("#b26b00", "Filled in by a computer rule, not yet checked by an expert."),
    Trust.AI_PREDICTED: ("#c0392b", "Predicted by AI, not measured."),
    Trust.TEXT_MINED: ("#7f8c8d", "Partly found by software reading papers."),
}
BAND_COLOURS = {"very high": "#0053d6", "confident": "#65cbf3", "low": "#ffdb13", "very low": "#ff7d45"}


# ---------------------------------------------------------------------------
# Cached steps: Streamlit remembers results, so a second request for the same
# protein is instant and costs nothing.
# ---------------------------------------------------------------------------

@st.cache_data(ttl=24 * 3600, show_spinner=False)
def search(query: str) -> list[dict]:
    return uniprot.find_candidates(query)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False)
def make_brief(accession: str):
    sheet = build_factsheet(accession)
    draft = write_draft(sheet)
    checked = check_draft(draft, sheet)
    return sheet, checked


@st.cache_resource
def daily_counter() -> dict:
    return {}


def todays_proteins() -> set:
    """The proteins briefed today. Repeats come from memory and cost nothing, so they don't count."""
    return daily_counter().setdefault(datetime.date.today().isoformat(), set())


def under_daily_limit(accession: str) -> bool:
    made = todays_proteins()
    return accession in made or len(made) < MAX_BRIEFS_PER_DAY


# ---------------------------------------------------------------------------
# Small drawing helpers
# ---------------------------------------------------------------------------

def trust_badge(trust: Trust) -> str:
    colour, meaning = TRUST_BADGES[trust]
    return (f'<span title="{html.escape(meaning)}" style="background:{colour};color:white;'
            f'border-radius:4px;padding:1px 6px;font-size:0.75em;">{trust.value}</span>')


def confidence_picture(scores: list[float], domains: list[dict]) -> str:
    """The AlphaFold explainer: one coloured stripe per amino acid, domains drawn underneath.

    It shows the same colours as the AlphaFold website, laid out flat along the protein,
    so a reader can see exactly WHERE the AI is confident and where it is unsure.
    """
    n = len(scores)
    width, bar_h = 800, 28
    x = lambda pos: (pos - 1) / n * width  # amino acid number -> position on the picture
    parts = []
    for i, score in enumerate(scores, start=1):
        colour = next(BAND_COLOURS[name] for lowest, name, _ in BANDS if score >= lowest)
        parts.append(f'<rect x="{x(i):.2f}" y="0" width="{width / n + 0.5:.2f}" height="{bar_h}" fill="{colour}">'
                     f'<title>Amino acid {i}: score {score:.0f}</title></rect>')
    y = bar_h + 10
    for row, d in enumerate(domains):
        top = y + (row % 2) * 26  # alternate rows so neighbouring labels do not overlap
        w = x(d["end"] + 1) - x(d["start"])
        label = html.escape(d["name"] or d["ipr"])
        parts.append(f'<rect x="{x(d["start"]):.1f}" y="{top}" width="{w:.1f}" height="20" rx="4" fill="#ddd" stroke="#888">'
                     f'<title>{label} ({d["start"]}-{d["end"]})</title></rect>'
                     f'<text x="{x(d["start"]) + 4:.1f}" y="{top + 14}" font-size="11" fill="#222">'
                     f'{label[: max(3, int(w / 6.5))]}</text>')
    total_h = y + 56
    parts.append(f'<text x="0" y="{total_h - 2}" font-size="11" fill="#555">1</text>'
                 f'<text x="{width - 30}" y="{total_h - 2}" font-size="11" fill="#555">{n}</text>')
    return (f'<svg viewBox="0 0 {width} {total_h}" width="100%" xmlns="http://www.w3.org/2000/svg">'
            + "".join(parts) + "</svg>")


def legend() -> str:
    items = [f'<span style="background:{c};padding:0 10px;margin-right:4px;"></span>{name} '
             for name, c in BAND_COLOURS.items()]
    return '<div style="font-size:0.85em;">' + " &nbsp; ".join(items) + "</div>"


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Microbial Protein Brief", page_icon="🧫", layout="centered")
st.title("🧫 Microbial Protein Brief")
st.write(
    "Type a microbial protein or gene. The tool gathers facts from five public science "
    "databases, has AI write a short plain-language brief using **only** those facts, "
    "then checks every sentence against its sources."
)
st.caption("For learning and research, not for treatment decisions.")

query = st.text_input("Protein name, gene, or UniProt accession", placeholder="e.g. mecA, PBP2a, or Q93IC2")

if query:
    try:
        candidates = search(query.strip())
    except SourceError as error:
        st.error(f"UniProt could not be reached right now ({error}). Please try again soon.")
        st.stop()
    if not candidates:
        st.warning("UniProt found nothing for that. Try another name, or paste an accession like Q93IC2.")
        st.stop()

    st.subheader("1. Pick the exact protein")
    if len({c["name"] for c in candidates}) > 1:
        st.info("Several **different** proteins match this name. Gene names are not unique "
                "(for example, *mecA* names both the MRSA resistance protein and an unrelated "
                "adapter protein), so check the name, organism and length.")
    labels = [
        f'{"⭐ " if c["reviewed"] else ""}{c["accession"]} · {c["name"]} · {c["gene"] or "no gene name"} '
        f'· {c["organism"]} · {c["length"]} aa'
        for c in candidates
    ]
    choice = st.radio("Matches from UniProt (⭐ = reviewed by an expert)", labels, index=0)
    accession = candidates[labels.index(choice)]["accession"]

    if st.button(f"Make the brief for {accession}", type="primary"):
        st.session_state["accession"] = accession

accession = st.session_state.get("accession")
if accession:
    if not under_daily_limit(accession):
        st.warning("Today's free limit for new briefs is used up. Please come back tomorrow, "
                   "or look at the example briefs.")
        st.stop()
    with st.spinner("Reading five databases, writing, then fact-checking. This takes about a minute..."):
        try:
            sheet, checked = make_brief(accession)
        except ValueError as error:
            st.error(str(error))
            st.stop()
        except (SourceError, AIError) as error:
            st.error(str(error))
            st.stop()
    todays_proteins().add(accession)

    info = sheet.extras.get("uniprot", {})
    st.subheader(f"2. Brief: {info.get('name', accession)}")
    st.caption(f"{info.get('organism', '')} · gene {info.get('gene') or 'n/a'} · "
               f"{info.get('length', '?')} amino acids · UniProt {accession}")

    facts_by_id = {f.id: f for f in sheet.facts}
    for key, heading, question in SECTIONS:
        sentences = checked.section(key)
        gaps = [g for g in sheet.gaps if g.section == key]
        section_facts = sheet.by_section(key)
        if not (sentences or gaps or section_facts):
            continue
        st.markdown(f"#### {heading}")
        st.caption(question)
        if sentences:
            text = " ".join(
                f'{html.escape(s.text)}{" ⚠️" if s.verdict == "partly" else ""}'
                f'<sup style="color:#888">[{", ".join(s.fact_ids)}]</sup>'
                for s in sentences
            )
            st.markdown(text, unsafe_allow_html=True)
        for g in gaps:
            st.markdown(f"🕳️ **Gap ({g.source_name}):** {g.reason}")

        if key == "prediction" and sheet.extras.get("plddt"):
            st.markdown("**Where the AI is confident, along the protein** (hover for details)")
            st.html(confidence_picture(sheet.extras["plddt"], sheet.extras.get("domains", [])))
            st.html(legend())
            st.caption("Each thin stripe is one amino acid, coloured like the AlphaFold website. "
                       "Grey boxes underneath are the domains from InterPro.")

        if section_facts:
            with st.expander("Sources and how far to trust them (go deeper)"):
                for f in section_facts:
                    hint = f"<br><small>🔎 Where to look: {html.escape(f.hint)}</small>" if f.hint else ""
                    st.markdown(
                        f'**[{f.id}]** {html.escape(f.text)} {trust_badge(f.trust)}<br>'
                        f'<small><a href="{html.escape(f.source_url)}" target="_blank">{html.escape(f.source_name)}</a></small>{hint}',
                        unsafe_allow_html=True,
                    )

    flagged = [s for s in checked.kept if s.verdict == "partly"]
    with st.expander(f"🔍 Fact-check report ({len(checked.removed)} removed, {len(flagged)} flagged)"):
        st.write("Every sentence the AI wrote was compared with the facts it cited. "
                 "Sentences the sources did not support were removed. ⚠️ marks sentences "
                 "where some detail goes a little beyond the sources.")
        for s in flagged:
            st.markdown(f"⚠️ *{s.text}*: {s.reason}")
        for s in checked.removed:
            st.markdown(f"❌ ~~{s.text}~~: {s.reason}")
        if not (flagged or checked.removed):
            st.write("All sentences were supported by their sources.")

st.divider()
st.caption("Data: UniProt, InterPro, RCSB PDB, AlphaFold DB, STRING, plus hand-checked CDC/WHO/CARD notes. "
           "Written by Claude, then checked by Claude against the collected facts. "
           "For learning and research, not for treatment decisions.")
