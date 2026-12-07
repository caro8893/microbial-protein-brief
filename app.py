"""The web page. Run it with:   streamlit run app.py

Streamlit turns this Python file into a web page. Each `st.something(...)` line puts one
thing on the page (a heading, a text box, a button...). When a reader clicks something,
Streamlit runs this file again from the top.

The page has three parts (chosen in the sidebar):
  1. Search any protein: live lookup in five public databases.
  2. Featured library: curated proteins with ready-made reports (instant).
  3. Methods & data sources: how the tool works, its limits, and data licences.

There is no AI here and nothing that costs money per use. Reports are built from the
fetched facts with fixed templates (brief/report.py).
"""

import datetime
import html

import streamlit as st

from brief import library
from brief.collect import build_factsheet
from brief.education import DATABASES, TRUST_EXPLAINED
from brief.facts import FactSheet, Trust
from brief.http import SourceError
from brief.report import DISCLAIMER, sections_with_content, suggested_prompt, title_of, to_markdown
from brief.sources import uniprot
from brief.sources.alphafold import BANDS

# --- Limits: keep the free host healthy and stay polite to the free databases --------
SESSION_LOOKUP_LIMIT = 15     # new live reports one visitor can request per visit
SESSION_SEARCH_LIMIT = 40     # UniProt searches one visitor can run per visit
DAILY_LIVE_LIMIT = 300        # new live reports for the whole site per day
CACHE_HOURS = 24              # how long a report is remembered
CACHE_MAX_REPORTS = 150       # how many reports are kept in memory at once

TRUST_COLOURS = {
    Trust.LAB_MEASURED: "#1b7f3b", Trust.EXPERT_REVIEWED: "#1f5fbf", Trust.HAND_CHECKED: "#6a3fb5",
    Trust.COMPUTER_INFERRED: "#b26b00", Trust.AI_PREDICTED: "#c0392b", Trust.TEXT_MINED: "#7f8c8d",
}
BAND_COLOURS = {"very high": "#0053d6", "confident": "#65cbf3", "low": "#ffdb13", "very low": "#ff7d45"}


# ---------------------------------------------------------------------------
# Cached steps: Streamlit remembers results, so repeats are instant and free.
# ---------------------------------------------------------------------------

@st.cache_data(ttl=CACHE_HOURS * 3600, max_entries=500, show_spinner=False)
def search(query: str) -> list[dict]:
    return uniprot.find_candidates(query)


@st.cache_data(ttl=CACHE_HOURS * 3600, max_entries=CACHE_MAX_REPORTS, show_spinner=False)
def live_report(accession: str) -> dict:
    return build_factsheet(accession).to_dict()


@st.cache_resource
def site_counter() -> dict:
    """Shared by all visitors: which proteins were fetched live today."""
    return {}


def todays_live_reports() -> set:
    return site_counter().setdefault(datetime.date.today().isoformat(), set())


def session_count(name: str) -> int:
    return st.session_state.get(name, 0)


def bump(name: str) -> None:
    st.session_state[name] = session_count(name) + 1


def get_report(accession: str) -> FactSheet | None:
    """Saved snapshot if we have one, otherwise a live (limited, cached) lookup."""
    snapshot = library.load_snapshot(accession)
    if snapshot:
        return snapshot

    already_today = accession in todays_live_reports()  # probably still in memory: free
    if not already_today:
        if session_count("lookups") >= SESSION_LOOKUP_LIMIT:
            st.warning(f"You've reached this visit's limit of {SESSION_LOOKUP_LIMIT} new live reports. "
                       "This keeps the free service fair for everyone. Featured library reports still "
                       "work, or come back later.")
            return None
        if len(todays_live_reports()) >= DAILY_LIVE_LIMIT:
            st.warning("The site has reached today's limit for new live reports. Featured library "
                       "reports still work. Please try again tomorrow.")
            return None
    with st.spinner("Reading five public databases. This usually takes 10 to 30 seconds..."):
        try:
            data = live_report(accession)
        except ValueError as error:          # UniProt has no such entry
            st.error(str(error))
            return None
        except SourceError as error:         # UniProt itself is down: nothing to build on
            st.error(f"UniProt could not be reached right now ({error}). Please try again in a few minutes.")
            return None
    if not already_today:
        todays_live_reports().add(accession)
        bump("lookups")
    return FactSheet.from_dict(data)


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------

def trust_badge(trust: Trust) -> str:
    meaning = html.escape(TRUST_EXPLAINED[trust.name])
    return (f'<span title="{meaning}" style="background:{TRUST_COLOURS[trust]};color:white;'
            f'border-radius:4px;padding:1px 6px;font-size:0.75em;white-space:nowrap;">{trust.value}</span>')


def confidence_picture(scores: list[float], domains: list[dict]) -> str:
    """AlphaFold explainer: one coloured stripe per amino acid, InterPro domains underneath."""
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
        label = html.escape(d.get("name") or d.get("ipr") or "domain")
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
    items = [f'<span style="background:{c};padding:0 10px;margin-right:4px;"></span>{name}'
             for name, c in BAND_COLOURS.items()]
    return '<div style="font-size:0.85em;">' + " &nbsp; ".join(items) + "</div>"


def show_report(sheet: FactSheet, note: str = "") -> None:
    info = sheet.extras.get("uniprot", {})
    st.subheader(title_of(sheet))
    st.caption(f"{info.get('organism', '')} · gene {info.get('gene') or 'n/a'} · "
               f"{info.get('length', '?')} amino acids · UniProt {sheet.accession} · "
               f"database facts retrieved {sheet.retrieved_on}")
    if note:
        st.info(note)

    markdown = to_markdown(sheet)
    col1, col2 = st.columns(2)
    col1.download_button("⬇️ Download report (.md)", markdown, file_name=f"{sheet.accession}_brief.md",
                         mime="text/markdown", use_container_width=True)
    with col2.popover("🤖 Use with your own AI", use_container_width=True):
        st.write("Copy this (button at the top right of the box) and paste it into Claude, ChatGPT "
                 "or another assistant. It includes the whole report and asks the AI to stick to these facts.")
        st.code(suggested_prompt(sheet), language=None)

    for key, heading, intro, facts, gaps in sections_with_content(sheet):
        st.markdown(f"#### {heading}")
        st.caption(intro)
        for f in facts:
            hint = f"<br><small>🔎 Where to look: {html.escape(f.hint)}</small>" if f.hint else ""
            st.markdown(
                f'<b>[{f.id}]</b> {html.escape(f.text)} {trust_badge(f.trust)}<br>'
                f'<small><a href="{html.escape(f.source_url)}" target="_blank">{html.escape(f.source_name)}</a>'
                f' · retrieved {html.escape(f.retrieved)}</small>{hint}',
                unsafe_allow_html=True,
            )
        for g in gaps:
            st.markdown(f"🕳️ **Gap ({g.source_name}):** {g.reason}")
        if key == "prediction" and sheet.extras.get("plddt"):
            st.markdown("**Where the AI is confident, along the protein** (hover for details)")
            st.html(confidence_picture(sheet.extras["plddt"], sheet.extras.get("domains", [])))
            st.html(legend())
            st.caption("Each thin stripe is one amino acid, coloured like the AlphaFold website. "
                       "Grey boxes underneath are the domains from InterPro.")
    st.caption(DISCLAIMER)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_search() -> None:
    st.title("🧫 Microbial Protein Brief")
    st.write("A free, plain-language report on any microbial protein, built **only** from public science "
             "databases. Every line shows its source, how it was produced, and when it was retrieved. "
             "Nothing is generated by AI, so nothing is invented. Where data is missing, the report says so.")
    st.caption(DISCLAIMER)

    query = st.text_input("Protein name, gene, or UniProt accession", placeholder="e.g. mecA, PBP2a, or P07944")
    if not query:
        st.write("New here? Try the **Featured library** in the sidebar for instant examples.")
        return
    if session_count("searches") >= SESSION_SEARCH_LIMIT:
        st.warning("You've reached this visit's search limit. Please come back later.")
        return
    try:
        candidates = search(query.strip())
        bump("searches")
    except SourceError as error:
        st.error(f"UniProt could not be reached right now ({error}). Please try again in a few minutes.")
        return
    if not candidates:
        st.warning("UniProt found nothing for that. Try another name, or paste an accession like P07944.")
        return

    st.markdown("##### 1. Pick the exact protein")
    if len({c["name"] for c in candidates}) > 1:
        st.info("Several **different** proteins match this name. Gene names are not unique (for example, "
                "*mecA* names both the MRSA resistance protein and an unrelated adapter protein), so check "
                "the name, organism and length.")
    labels = [
        f'{"⭐ " if c["reviewed"] else ""}{c["accession"]} · {c["name"]} · {c["gene"] or "no gene name"} '
        f'· {c["organism"]} · {c["length"]} aa'
        for c in candidates
    ]
    choice = st.radio("Matches from UniProt (⭐ = reviewed by an expert curator)", labels, index=0)
    accession = candidates[labels.index(choice)]["accession"]
    if st.button(f"Make the report for {accession}", type="primary"):
        st.session_state["search_accession"] = accession

    chosen = st.session_state.get("search_accession")
    if chosen:
        st.markdown("##### 2. Report")
        sheet = get_report(chosen)
        if sheet:
            show_report(sheet)


def page_library() -> None:
    st.title("📚 Featured Microbial Protein Library")
    catalogue = library.load_catalogue()
    st.write("A curated set of proteins for learning, with an emphasis on antimicrobial resistance plus "
             "foundational microbiology proteins. This is **not** a list of the most searched proteins. "
             "Each one was chosen for a stated reason:")
    st.markdown(
        f"- **WHO-BPPL-2024**: the organism or resistance is on the [WHO Bacterial Priority Pathogens List 2024]"
        f"({catalogue['selection_sources']['WHO-BPPL-2024']})\n"
        f"- **WHO-FPPL-2022**: the organism is on the [WHO Fungal Priority Pathogens List 2022]"
        f"({catalogue['selection_sources']['WHO-FPPL-2022']})\n"
        f"- **CARD**: catalogued as a resistance determinant in [CARD]({catalogue['selection_sources']['CARD']})\n"
        "- **Foundational**: a protein every microbiology or biotech learner meets (curator choice)"
    )
    entries = library.all_entries()
    categories = [c["name"] for c in catalogue["categories"]]
    category = st.selectbox("Category", categories)
    in_category = [e for e in entries if e["category"] == category]
    for e in in_category:
        saved = "⚡ ready" if library.load_snapshot(e["accession"]) else "live lookup"
        cols = st.columns([5, 1])
        cols[0].markdown(f"**{e['label']}** · *{e['organism']}* · {e['accession']} · "
                         f"`{', '.join(e['basis'])}` · {saved}<br><small>Why featured (curator note): "
                         f"{html.escape(e['why'])}</small>", unsafe_allow_html=True)
        if cols[1].button("Open", key=f"open_{e['accession']}"):
            st.session_state["library_accession"] = e["accession"]

    chosen = st.session_state.get("library_accession")
    if chosen:
        st.divider()
        entry = next((e for e in entries if e["accession"] == chosen), None)
        sheet = get_report(chosen)
        if sheet:
            show_report(sheet, note=f"Why featured (curator note): {entry['why']}" if entry else "")


def page_methods() -> None:
    st.title("🔬 Methods & Data Sources")
    st.markdown("""
**What this tool is.** A free educational tool that gathers facts about one protein from five public
databases and lays them out as a plain-language report. It is independent and not affiliated with or
endorsed by any of the databases, the WHO, the CDC or CARD.

**How a report is made**
1. **Identify the exact protein** with UniProt. Gene names are not unique, so the reader picks from all matches.
2. **Collect facts** from UniProt, InterPro, RCSB PDB, AlphaFold DB and STRING. Each fact is stored with its
   source link, an evidence label and the date it was retrieved.
3. **Add hand-checked context** (organism, public-health importance, what labs test for), only where a person
   has checked it against sources such as the CDC, WHO or CARD.
4. **Lay out the report with fixed templates.** No text is generated by AI. If a database has nothing, or is
   down, the report shows a gap and explains why, instead of guessing.

**Featured library.** Curated proteins are fetched ahead of time and saved with their retrieval dates, so they
load instantly. Selection criteria are listed on the library page. Saved reports can become out of date; the
date on every fact tells you how fresh it is.

**Using your own AI.** Each report can be downloaded, or copied with a suggested prompt that asks your AI
assistant to use only the report's facts and to say when something is not covered. What your AI writes is
outside this tool's checks.
""")
    st.markdown("#### Evidence labels")
    for name, meaning in TRUST_EXPLAINED.items():
        st.markdown(f"{trust_badge(Trust[name])} {html.escape(meaning)}", unsafe_allow_html=True)

    st.markdown("#### The databases")
    for name, d in DATABASES.items():
        st.markdown(f"**[{name}]({d['url']})**: {d['what']}  \n*How it's made:* {d['how_made']}  \n"
                    f"*Licence:* [{d['license']}]({d['license_url']})")

    st.markdown("""
#### Limitations
- **Coverage depends on the databases.** Many microbial proteins have no lab structure, no reviewed entry,
  or no STRING data (STRING uses one reference genome per species, so genes not in that strain, such as
  *mecA* in MRSA, are missing).
- **Computer-inferred and AI-predicted facts can be wrong.** They are labelled so you can weigh them.
- **Hand-checked context exists only for some proteins.** Elsewhere that part is left as a gap.
- **Snapshots age.** Featured reports show the date they were retrieved.
- **Not for clinical use.** For learning and research, not for treatment decisions.

#### Fair use and limits
To keep this free service healthy and to respect the public databases, each visitor can request a limited
number of new live reports per visit, and the site has a daily total. Reports are remembered for a day, so
repeat views are instant. Featured library reports are always available.

#### Architecture
The data engine (`brief/sources/`, `brief/collect.py`) is separate from this web page, so it can also be
offered later as an MCP connector for people's own AI assistants. Code: Python + Streamlit, hosted free on
Streamlit Community Cloud.

#### Credits
Data from UniProt (CC BY 4.0), InterPro (CC0), RCSB PDB / wwPDB (CC0), AlphaFold DB (CC BY 4.0;
Fleming et al., 2025, *J Mol Biol*) and STRING (CC BY 4.0). Selection criteria reference the WHO priority
pathogen lists and CARD (McMaster University); CARD content is linked, not copied.
""")


st.set_page_config(page_title="Microbial Protein Brief", page_icon="🧫", layout="centered")
PAGES = {"🔎 Search any protein": page_search, "📚 Featured library": page_library,
         "🔬 Methods & data sources": page_methods}
with st.sidebar:
    page = st.radio("Go to", list(PAGES), label_visibility="collapsed")
    st.caption("Free and independent. No account needed. " + DISCLAIMER)
PAGES[page]()
