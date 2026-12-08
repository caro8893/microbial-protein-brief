"""The web page. Run it with:   streamlit run app.py

Streamlit turns this Python file into a web page. Each `st.something(...)` line puts one
thing on the page (a heading, a text box, a button...). When a reader clicks something,
Streamlit runs this file again from the top.

The page has three parts (chosen in the sidebar):
  1. Home / search: look up any protein live in five public databases.
  2. Featured library: curated proteins with ready-made reports (instant).
  3. Methods & data sources: how the tool works, its limits, and data licences.

There is no AI here and nothing that costs money per use. Reports are laid out from the
fetched database records with fixed templates (brief/report.py). The look (colours,
spacing, cards) lives in brief/ui.py so this file can focus on what the page does.
"""

import datetime
import html

import streamlit as st

from brief import library, search as search_rules, ui
from brief.collect import build_factsheet
from brief.education import DATABASES, SECTION_INTROS, TRUST_EXPLAINED
from brief.facts import FactSheet, Trust
from brief.http import SourceError
from brief.report import DISCLAIMER, suggested_prompt, title_of, to_markdown
from brief.sources import uniprot

# --- Limits: keep the free host healthy and stay polite to the free databases --------
SESSION_LOOKUP_LIMIT = 15     # new live reports one visitor can request per visit
SESSION_SEARCH_LIMIT = 40     # UniProt searches one visitor can run per visit
DAILY_LIVE_LIMIT = 300        # new live reports for the whole site per day
CACHE_HOURS = 24              # how long a report is remembered
CACHE_MAX_REPORTS = 150       # how many reports are kept in memory at once

# Which report sections go in which tab.
TABS = [
    ("Overview", ["identity", "organism", "society", "detect"]),
    ("Biological function", ["function", "location"]),
    ("Domains", ["domains"]),
    ("Structures", ["structure", "prediction"]),
    ("Functional associations", ["partners"]),
]
SECTION_TITLES = {
    "identity": "Identity", "organism": "The organism", "society": "Why it matters",
    "detect": "What labs look for", "function": "Function", "location": "Location in the cell",
    "domains": "Families and domains (InterPro)", "structure": "Lab-measured structures (PDB)",
    "prediction": "AI-predicted structure (AlphaFold)", "partners": "Functional associations (STRING)",
}
PAGES = ["Home", "Featured library", "Methods & data sources"]


# ---------------------------------------------------------------------------
# Cached steps: Streamlit remembers results, so repeats are instant and free.
# ---------------------------------------------------------------------------

@st.cache_data(ttl=CACHE_HOURS * 3600, max_entries=500, show_spinner=False)
def search(query: str, organism: str = "") -> list[dict]:
    return uniprot.find_candidates(query, organism=organism)


@st.cache_data(show_spinner=False)
def featured_summaries() -> dict:
    """Saved UniProt summaries for every featured protein (read once from the files)."""
    return {e["accession"]: library.snapshot_summary(e["accession"]) for e in library.all_entries()}


def find_matches(query: str, organism: str) -> list[dict]:
    """Exact accession first; otherwise labelled featured matches, then all UniProt matches."""
    if uniprot.ACCESSION_PATTERN.match(query.strip().upper()):
        return [{**c, "origin": search_rules.UNIPROT} for c in search(query, "")]
    summaries = featured_summaries()
    featured = search_rules.featured_matches(query, organism, library.all_entries(), summaries.get)
    return search_rules.combine(query, organism, featured, search(query, organism))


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


def go_to(page: str, **state) -> None:
    """Switch page (used by buttons on the home page)."""
    st.session_state["nav"] = page
    st.session_state.update(state)


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------

def show_sections(sheet: FactSheet, keys: list[str]) -> None:
    shown = False
    for key in keys:
        facts = sheet.by_section(key)
        gaps = [g for g in sheet.gaps if g.section == key]
        if not (facts or gaps):
            continue
        shown = True
        st.markdown(f"### {SECTION_TITLES[key]}")
        st.caption(SECTION_INTROS.get(key, ""))
        ui.html("".join(ui.fact_card(f) for f in facts) + "".join(ui.gap_card(g) for g in gaps))
        if key == "domains" and sheet.extras.get("domains"):
            st.dataframe(
                [{"Domain": d.get("name"), "InterPro": d.get("ipr"), "Start": d["start"], "End": d["end"],
                  "Length (aa)": d["end"] - d["start"] + 1} for d in sheet.extras["domains"]],
                hide_index=True, width="stretch",
            )
        if key == "prediction" and sheet.extras.get("plddt"):
            st.markdown("**Prediction confidence along the protein**")
            st.markdown(ui.confidence_picture(sheet.extras["plddt"], sheet.extras.get("domains", [])),
                        unsafe_allow_html=True)
            ui.html(ui.confidence_legend())
            st.caption("Each stripe is one amino acid, coloured as on the AlphaFold website. Grey boxes "
                       "are InterPro domains. Hover for exact scores.")
    if not shown:
        st.info("None of the databases returned information for this part of the report.")


def show_sources_tab(sheet: FactSheet) -> None:
    st.markdown("### Every fact and its source")
    st.dataframe(
        [{"ID": f.id, "Section": SECTION_TITLES.get(f.section, f.section), "Evidence": f.trust.value,
          "Source": f.source_name, "Link": f.source_url, "Retrieved": f.retrieved} for f in sheet.facts],
        hide_index=True, width="stretch",
        column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")},
    )
    if sheet.gaps:
        st.markdown("### Not available")
        ui.html("".join(ui.gap_card(g, show_section=SECTION_TITLES.get(g.section, g.section)) for g in sheet.gaps))
    st.markdown("### Evidence labels")
    ui.html("".join(f'<p class="mpb-legend-row">{ui.trust_badge(Trust[name])} {html.escape(meaning)}</p>'
                    for name, meaning in TRUST_EXPLAINED.items()))
    st.markdown("### Data licences")
    st.markdown("\n".join(f"- **[{name}]({d['url']})**: [{d['license']}]({d['license_url']})"
                          for name, d in DATABASES.items()))


def show_report(sheet: FactSheet, note: str = "") -> None:
    info = sheet.extras.get("uniprot", {})
    ui.html(ui.report_header(title_of(sheet), info, sheet.accession, sheet.retrieved_on))
    ui.html(ui.summary_cards(sheet))
    if note:
        ui.html(ui.note_box(note))

    col1, col2 = st.columns(2)
    col1.download_button("Download report (.md)", to_markdown(sheet), file_name=f"{sheet.accession}_brief.md",
                         mime="text/markdown", width="stretch", icon=":material/download:")
    with col2.popover("Use with your own AI", width="stretch", icon=":material/content_copy:"):
        st.write("Copy this (button at the top right of the box) into Claude, ChatGPT or another assistant. "
                 "It includes the report and asks the AI to stay within these facts.")
        st.code(suggested_prompt(sheet), language=None)

    tabs = st.tabs([name for name, _ in TABS] + ["Sources"])
    for tab, (_name, keys) in zip(tabs, TABS):
        with tab:
            show_sections(sheet, keys)
    with tabs[-1]:
        show_sources_tab(sheet)
    st.caption(DISCLAIMER)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_home() -> None:
    ui.html(ui.hero())
    with st.form("search"):
        col1, col2 = st.columns([3, 2])
        query = col1.text_input("Protein, gene or UniProt accession", placeholder="e.g. mecA, KPC-2 or P07944",
                                value=st.session_state.get("query", ""))
        organism = col2.text_input("Organism (optional)", placeholder="e.g. Staphylococcus aureus",
                                   value=st.session_state.get("organism", ""),
                                   help="Narrows the matches when a name is shared by many organisms.")
        submitted = st.form_submit_button("Search", type="primary", width="stretch",
                                          icon=":material/search:")
    if submitted:
        st.session_state.update(query=query.strip(), organism=organism.strip(), search_accession=None)

    query = st.session_state.get("query", "")
    if query:
        run_search(query, st.session_state.get("organism", ""))
        return

    st.markdown("### Explore the featured library")
    st.caption("Curated proteins with ready-made reports, chosen using WHO priority lists, CARD and core microbiology.")
    categories = library.load_catalogue()["categories"]
    cols = st.columns(2)
    for i, category in enumerate(categories):
        with cols[i % 2].container(border=True):
            examples = ", ".join(p["label"] for p in category["proteins"][:3])
            st.markdown(f"**{category['name']}**")
            n = len(category["proteins"])
            st.caption(f"{n} protein{'s' if n != 1 else ''} · e.g. {examples}")
            st.button("Browse category", key=f"cat_{i}", on_click=go_to,
                      args=("Featured library",), kwargs={"library_category": category["name"]})
    ui.html(ui.how_it_works())


def run_search(query: str, organism: str) -> None:
    if session_count("searches") >= SESSION_SEARCH_LIMIT:
        st.warning("You've reached this visit's search limit. Please come back later.")
        return
    try:
        candidates = find_matches(query, organism)
        bump("searches")
    except SourceError as error:
        st.error(f"UniProt could not be reached right now ({error}). Please try again in a few minutes.")
        return
    if not candidates:
        st.warning("No matches. Check the spelling, remove the organism filter, "
                   "or paste an accession like P07944.")
        return

    st.markdown("### 1. Choose the exact protein")
    featured = [c for c in candidates if c["origin"] == search_rules.FEATURED]
    if featured:
        many = len(featured) != 1
        st.info(f"**{len(featured)} featured result{'s' if many else ''}** from this site's curated "
                f"library {'are' if many else 'is'} listed first for convenience. Being featured does not make a protein the right "
                "match: check the name, organism and length. All UniProt matches follow.")
    if len({c["name"] for c in candidates}) > 1:
        st.caption("These matches include **different proteins** that share a name or gene symbol. "
                   "The organism filter above can narrow the list.")

    def label(c: dict) -> str:
        tag = "Featured · " if c["origin"] == search_rules.FEATURED else "UniProt · "
        star = "★ " if c["reviewed"] else ""
        length = f'{c["length"]} aa' if c.get("length") else "length unknown"
        return (f'{tag}{star}{c["accession"]} · {c["name"]} · {c["gene"] or "no gene name"} '
                f'· {c["organism"]} · {length}')

    labels = [label(c) for c in candidates]
    choice = st.radio("Matches (★ = reviewed UniProt entry)", labels, index=0)
    accession = candidates[labels.index(choice)]["accession"]
    if st.button(f"Build report for {accession}", type="primary"):
        st.session_state["search_accession"] = accession

    chosen = st.session_state.get("search_accession")
    if chosen:
        st.markdown("### 2. Report")
        sheet = get_report(chosen)
        if sheet:
            show_report(sheet)


def page_library() -> None:
    catalogue = library.load_catalogue()
    st.title("Featured Microbial Protein Library")
    sources = catalogue["selection_sources"]
    st.markdown(
        "Curated for learning, with an emphasis on antimicrobial resistance plus foundational microbiology. "
        "Not a list of the most searched proteins. Selection basis: "
        f"[WHO-BPPL-2024]({sources['WHO-BPPL-2024']}) · [WHO-FPPL-2022]({sources['WHO-FPPL-2022']}) · "
        f"[CARD]({sources['CARD']}) · Foundational (curator choice)."
    )
    entries = library.all_entries()
    categories = [c["name"] for c in catalogue["categories"]]
    default = st.session_state.get("library_category")
    category = st.selectbox("Category", categories,
                            index=categories.index(default) if default in categories else 0)
    for e in [e for e in entries if e["category"] == category]:
        cols = st.columns([5, 1], vertical_alignment="center")
        with cols[0]:
            ui.html(ui.library_row(e, ready=library.load_snapshot(e["accession"]) is not None))
        cols[1].button("Open", key=f"open_{e['accession']}", width="stretch",
                       on_click=lambda a=e["accession"]: st.session_state.update(library_accession=a))

    chosen = st.session_state.get("library_accession")
    if chosen:
        st.divider()
        entry = next((e for e in entries if e["accession"] == chosen), None)
        sheet = get_report(chosen)
        if sheet:
            show_report(sheet, note=f"Why featured (curator note): {entry['why']}" if entry else "")


def page_methods() -> None:
    st.title("Methods & data sources")
    st.markdown("""
**What this tool is.** A free, independent educational tool that gathers database records about one
protein and lays them out as a plain-language report. It is not affiliated with or endorsed by any of
the databases, the WHO, the CDC or CARD.

**How a report is made**
1. **Identify the exact protein** with UniProt. Gene names are not unique, so the reader chooses from
   all matches, optionally filtered by organism.
2. **Collect records** from UniProt, InterPro, RCSB PDB, AlphaFold DB and STRING. Each fact keeps its
   source link, an evidence label and its retrieval date.
3. **Add hand-checked context** (organism, public-health importance, lab testing) only where a person
   has checked it against sources such as the CDC, WHO or CARD.
4. **Lay out the report with fixed templates.** No AI writes the text. The report only repeats what the
   databases say, so it is as reliable as those records; errors in a database will appear here too.
   Missing or unreachable data is shown as "not available" instead of being filled in.

**Featured library.** Curated proteins are fetched ahead of time and saved with their retrieval dates,
so they load instantly. Saved reports can become out of date; check the date on each fact.

**Using your own AI.** Reports can be downloaded or copied with a suggested prompt that asks your AI
assistant to stay within the report's facts. What your AI writes is outside this tool's checks.
""")
    st.markdown("#### Evidence labels")
    ui.html("".join(f'<p class="mpb-legend-row">{ui.trust_badge(Trust[name])} {html.escape(meaning)}</p>'
                    for name, meaning in TRUST_EXPLAINED.items()))
    st.markdown("#### The databases")
    for name, d in DATABASES.items():
        with st.expander(name):
            st.markdown(f"{d['what']}\n\n*How it's made:* {d['how_made']}\n\n"
                        f"*Licence:* [{d['license']}]({d['license_url']}) · [Website]({d['url']})")
    st.markdown("""
#### Limitations
- **Reports are only as good as the databases.** Records can contain errors or be out of date.
- **Coverage varies.** Many microbial proteins have no lab structure, no reviewed entry, or no STRING
  data (STRING uses one reference genome per species, so genes absent from that strain, such as *mecA*
  in MRSA, are missing).
- **Automatically assigned and AI-predicted facts can be wrong.** They are labelled so you can weigh them.
- **Hand-checked context exists only for some proteins.** Elsewhere that part is shown as not available.
- **Not for clinical use.** For learning and research, not for treatment decisions.

#### Fair use and limits
Each visitor can request a limited number of new live reports per visit, and the site has a daily total.
Reports are remembered for a day, so repeat views are instant. Featured library reports are always available.

#### Architecture and credits
Python + Streamlit, hosted free on Streamlit Community Cloud. The data engine (`brief/sources/`,
`brief/collect.py`) is separate from the web page so it can later be offered as an MCP connector.
Data: UniProt (CC BY 4.0), InterPro (CC0), RCSB PDB / wwPDB (CC0), AlphaFold DB (CC BY 4.0;
Fleming et al., 2025, *J Mol Biol*) and STRING (CC BY 4.0). Selection criteria reference the WHO
priority pathogen lists and CARD (McMaster University); CARD content is linked, not copied.
""")


st.set_page_config(page_title="Microbial Protein Brief", page_icon="🧫", layout="wide")
ui.inject_styles()
with st.sidebar:
    ui.html(ui.sidebar_brand())
    page = st.radio("Navigation", PAGES, key="nav", label_visibility="collapsed")
    st.caption("Free and independent. No account needed.\n\n" + DISCLAIMER)

{"Home": page_home, "Featured library": page_library, "Methods & data sources": page_methods}[page]()
