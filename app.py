"""The web page. Run it with:   streamlit run app.py

Streamlit turns this Python file into a web page. Each `st.something(...)` line puts one
thing on the page (a heading, a text box, a button...). When a reader clicks something,
Streamlit runs this file again from the top.

The page has three parts (chosen in the sidebar):
  1. Home / search: look up any protein live in five public databases.
  2. Featured library: curated proteins with ready-made reports (instant).
  3. Methods & data sources: how the tool works, its limits, and data licences.

Opening a report replaces the page you were on, with a "Back" button, so you always know
a report opened (st.session_state["open_report"] holds which one, and where you came from).

Every report starts with a "Quick answer": a few plain sentences built from the collected
facts and from curated text stored in this repository (brief/curated/). Details sit under
"Show the evidence" so a beginner is not met with everything at once.

There is no AI here and nothing that costs money per use. Reports are laid out from the
fetched database records with fixed templates (brief/report.py). The look (colours,
spacing, cards) lives in brief/ui.py so this file can focus on what the page does.
"""

import datetime
import html
import importlib
import os
import sys

import streamlit as st


def freshen_brief_modules() -> bool:
    """Reload our own `brief/...` files when they changed on disk since they were imported.

    Why this exists: when the host updates the code of a running app, it runs this file
    again from the top but keeps the already-imported `brief` modules in memory. The new
    app.py then calls a function the old, remembered module does not have yet, and the page
    fails with "module 'brief.ui' has no attribute ...". Reloading the changed files first
    keeps the page working without waiting for the app to be restarted by hand.

    Returns True when something was reloaded, so the caller can clear the caches.
    """
    reloaded = False
    names = sorted((n for n in list(sys.modules) if n == "brief" or n.startswith("brief.")),
                   key=len, reverse=True)       # deepest modules first, package last
    for name in names:
        module = sys.modules.get(name)
        path = getattr(module, "__file__", None)
        if not module or not path or not os.path.exists(path):
            continue
        changed_at = os.path.getmtime(path)
        seen = getattr(module, "_mpb_loaded_at", None)
        if seen is not None and seen != changed_at:
            importlib.reload(module)
            reloaded = True
        sys.modules[name]._mpb_loaded_at = changed_at
    return reloaded


if freshen_brief_modules():      # stale code was replaced, so remembered results may be stale too
    st.cache_data.clear()
    st.cache_resource.clear()

from brief import curated, library, overview, search as search_rules, ui  # noqa: E402
from brief.collect import build_factsheet  # noqa: E402
from brief.education import DATABASES, SECTION_INTROS, TRUST_EXPLAINED  # noqa: E402
from brief.facts import FactSheet, Trust  # noqa: E402
from brief.http import SourceError  # noqa: E402
from brief import report as report_module  # noqa: E402
from brief.report import DISCLAIMER, title_of, to_markdown  # noqa: E402
from brief.sources import uniprot  # noqa: E402

freshen_brief_modules()      # record when each module was loaded, for the next rerun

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
    "domains": "Families and domains (InterPro)", "structure": "Experimentally determined structures (PDB)",
    "prediction": "AI-predicted structure (AlphaFold)", "partners": "Functional associations (STRING)",
}
PAGES = ["Home", "Featured library", "Methods & data sources"]

# Questions a beginner can try with one click, across resistance, basic microbiology and
# biotechnology. "accession:" opens that featured report; the others run a real search.
# Every accession here is in library/featured.yaml, so none of them is a dead end.
EXAMPLES = [
    ("How do antibiotics stop bacteria?", "shield",
     "Opens PBP2a, the wall-building target that makes MRSA resistant", "accession:P07944"),
    ("How does PCR copy DNA?", "dna",
     "Opens Taq DNA polymerase, the heat-stable enzyme behind PCR", "accession:P19821"),
    ("How does CRISPR work?", "scissors",
     "Opens Cas9, a bacterial defence protein turned gene-editing tool", "accession:Q99ZW2"),
    ("How can microbes use sunlight?", "sun",
     "Opens bacteriorhodopsin, a light-driven pump from an archaeon", "accession:P02945"),
    ("How does a bacterium divide?", "cell",
     "Opens FtsZ, which forms the ring that pinches the cell in two", "accession:P0A9A6"),
    ("Why does one gene name mean two proteins?", "search",
     "Searches mecA, where unrelated proteins share the name", "mecA"),
]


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


def find_matches(query: str, organism: str) -> tuple[list[dict], str]:
    """Exact accession first; otherwise labelled featured matches, then all UniProt matches.

    Returns (matches, problem). If UniProt cannot be reached, the featured library matches
    (read from saved files) are still returned, with the reason in `problem`, so a reader
    is not left with nothing. With no featured match either, the SourceError is raised.
    """
    is_accession = bool(uniprot.ACCESSION_PATTERN.match(query.strip().upper()))
    summaries = featured_summaries()
    featured = search_rules.featured_matches(query, "" if is_accession else organism,
                                             library.all_entries(), summaries.get)
    try:
        if is_accession:
            return [{**c, "origin": search_rules.UNIPROT} for c in search(query, "")], ""
        return search_rules.combine(query, organism, featured, search(query, organism)), ""
    except SourceError as error:
        if featured:
            return featured, str(error)
        raise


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


def open_report(accession: str, came_from: str) -> None:
    """Show a report on its own, instead of the page the reader was browsing."""
    st.session_state["open_report"] = {"accession": accession, "from": came_from}


def close_report() -> None:
    st.session_state["open_report"] = None


def set_query(text: str) -> None:
    """Used by the example buttons under the search box."""
    st.session_state.update(query=text, organism="", open_report=None)


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------

def show_sections(sheet: FactSheet, keys: list[str], heading_level: str = "###") -> None:
    shown = False
    for key in keys:
        facts = sheet.by_section(key)
        gaps = [g for g in sheet.gaps if g.section == key]
        if not (facts or gaps):
            continue
        shown = True
        st.markdown(f"{heading_level} {SECTION_TITLES[key]}")
        st.caption(SECTION_INTROS.get(key, ""))
        ui.html("".join(ui.fact_card(f) for f in facts) + "".join(ui.gap_card(g) for g in gaps))
        if key == "prediction" and sheet.extras.get("plddt"):
            st.markdown("**Prediction confidence along the protein**")
            st.markdown(ui.confidence_picture(sheet.extras["plddt"], sheet.extras.get("domains", [])),
                        unsafe_allow_html=True)
            ui.html(ui.confidence_legend())
            st.caption("Each stripe is one amino acid, coloured as on the AlphaFold website. Grey boxes "
                       "are InterPro domains. Hover for exact scores.")
    if not shown:
        st.info("None of the databases returned information for this part of the report.")


def show_overview_tab(sheet: FactSheet) -> None:
    """At a glance, the organism, why it matters and the key words. Evidence underneath."""
    panel = overview.overview_panel(sheet)
    ui.html(ui.glance_panel(panel))
    st.caption('Summaries marked "Pending scientific review" were written for this site from the sources '
               "linked beside them and are awaiting scientific review.")
    if panel["concepts"]:
        with st.expander("What these key concepts mean"):
            ui.html(ui.concept_list(panel["concepts"]))
    with st.expander("Supporting evidence and original database annotations"):
        show_sections(sheet, ["identity", "organism", "society", "detect"], heading_level="####")


def show_function_tab(sheet: FactSheet) -> None:
    """How the protein works and where, without repeating the Overview's summary."""
    ui.html(ui.quick_answer(overview.function_explainer(sheet), title="How it works"))
    with st.expander("Supporting evidence and original database annotations"):
        show_sections(sheet, ["function", "location"], heading_level="####")


def show_domains_tab(sheet: FactSheet) -> None:
    rows = overview.domain_table(sheet)
    family_facts = [f for f in sheet.by_section("domains") if "places this protein in the family" in f.text]
    if not rows:
        if family_facts:
            st.markdown("#### Protein family")
            ui.html("".join(ui.fact_card(f) for f in family_facts))
        gaps = [g for g in sheet.gaps if g.section == "domains"]
        ui.html("".join(ui.gap_card(g) for g in gaps))
        if not gaps and not family_facts:
            st.info("InterPro listed no separate domains for this protein.")
        return

    st.markdown("#### Understanding the protein's domains")
    st.caption("A domain is a working part of a protein. Each coloured block below is one "
               "InterPro domain, drawn where it sits along the sequence.")
    length = (sheet.extras.get("uniprot") or {}).get("length") or 0
    st.markdown(ui.domain_diagram(rows, length), unsafe_allow_html=True)
    ui.html(ui.domain_table(rows))
    st.caption(overview.DOMAIN_CAVEAT)
    with st.expander("Original InterPro annotations and references"):
        if family_facts:
            st.markdown("**Protein family**")
            ui.html("".join(ui.fact_card(f) for f in family_facts))
        for row in rows:
            st.markdown(f"**{row['number']}. {row['name']} ({row['ipr']})**")
            st.write(row["original"] or "InterPro gives no description text for this entry.")
            st.caption(f"Source: InterPro {row['ipr']} · {row['url']}")


def show_explore_with_ai(sheet: FactSheet) -> None:
    """Five ready-made prompts the reader can take to their own AI account.

    Nothing is sent anywhere: the prompt is shown for copying, and the buttons are plain
    links to each assistant's website. No AI service is called by this site.
    """
    st.markdown("#### ✦ Explore with AI")
    st.caption("Choose how you would like to continue learning. The prompt below includes this "
               "protein's identity, the whole report, its evidence labels, retrieval dates and "
               "source links.")
    labels = [label for label, _ in report_module.PROMPT_CHOICES]
    choice = st.radio("What would you like to ask?", labels, key=f"prompt_{sheet.accession}")
    st.markdown(f"**The prompt asks the assistant to:** "
                f"{dict(report_module.PROMPT_CHOICES)[choice]}")
    st.code(report_module.prompt_for(sheet, choice), language=None, height=320,
            wrap_lines=True)        # wrapped, so a phone does not need sideways scrolling
    st.caption("The whole report, with its evidence labels, dates and links, is included below "
               "the instruction. Use the copy button at the top right of the box, then paste it "
               "into your own assistant account.")
    cols = st.columns(len(report_module.ASSISTANTS))
    for col, (name, url) in zip(cols, report_module.ASSISTANTS):
        col.link_button(name, url, width="stretch")
    st.caption("Optional, and free: you sign in to your own assistant. This site never sends "
               "your report anywhere and pays no AI charges.")


def show_sources_tab(sheet: FactSheet) -> None:
    st.markdown("### Every fact and its source")
    st.dataframe(
        [{"ID": f.id, "Section": SECTION_TITLES.get(f.section, f.section), "Evidence": f.trust.value,
          "Source": f.source_name, "Link": f.source_url, "Retrieved": f.retrieved} for f in sheet.facts],
        hide_index=True, width="stretch",
        column_config={"Link": st.column_config.LinkColumn("Link", display_text="open")},
    )
    st.markdown("### Plain-language summaries on this page")
    ui.html(ui.summary_provenance(sheet))
    if sheet.gaps:
        st.markdown("### Not available")
        ui.html("".join(ui.gap_card(g, show_section=SECTION_TITLES.get(g.section, g.section)) for g in sheet.gaps))
    st.markdown("### Evidence labels")
    ui.html("".join(f'<p class="mpb-legend-row">{ui.trust_badge(Trust[name])} {html.escape(meaning)}</p>'
                    for name, meaning in TRUST_EXPLAINED.items()))
    st.markdown("### Data licences")
    st.markdown("\n".join(f"- **[{name}]({d['url']})**: [{d['license']}]({d['license_url']})"
                          for name, d in DATABASES.items()))


def show_report(sheet: FactSheet, back_label: str = "") -> None:
    if back_label:
        st.button(f"← Back to {back_label}", key="back", on_click=close_report)
    info = sheet.extras.get("uniprot", {})
    ui.html(ui.report_header(title_of(sheet), info, sheet.accession, sheet.retrieved_on))
    ui.html(ui.summary_cards(sheet))

    st.download_button("Download report (.md)", to_markdown(sheet),
                       file_name=f"{sheet.accession}_brief.md", mime="text/markdown",
                       icon=":material/download:")

    tabs = st.tabs([name for name, _ in TABS] + ["Explore with AI", "Sources"])
    with tabs[0]:
        show_overview_tab(sheet)
    with tabs[1]:
        show_function_tab(sheet)
    with tabs[2]:
        show_domains_tab(sheet)
    for tab, (_name, keys) in zip(tabs[3:len(TABS)], TABS[3:]):
        with tab:
            show_sections(sheet, keys)
    with tabs[-2]:
        show_explore_with_ai(sheet)
    with tabs[-1]:
        show_sources_tab(sheet)
    st.caption(DISCLAIMER)


def show_open_report() -> bool:
    """If a report is open, show only that. Returns True when it took over the page."""
    state = st.session_state.get("open_report")
    if not state:
        return False
    sheet = get_report(state["accession"])
    if not sheet:
        st.button("← Back", key="back_failed", on_click=close_report)
        return True
    show_report(sheet, back_label=state.get("from", "the list"))
    return True


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def page_home() -> None:
    if show_open_report():
        return

    # The welcome band: hero text and the search box share one navy panel.
    with st.container(key="mpb_hero"):
        ui.markup(ui.hero())
        with st.form("search"):
            query = st.text_input("Search protein, gene or accession",
                                  placeholder="e.g. mecA, KPC-2 or P07944",
                                  value=st.session_state.get("query", ""),
                                  help="A gene name, a protein name, or a UniProt accession like P07944.")
            with st.expander("Search within one organism (optional)"):
                organism = st.text_input("Organism", placeholder="e.g. Staphylococcus aureus",
                                         value=st.session_state.get("organism", ""),
                                         help="Useful when a gene name is shared by several organisms.")
            submitted = st.form_submit_button("Search", type="primary", width="stretch",
                                              icon=":material/search:")
        ui.html(ui.hero_tags(DATABASES))
    if submitted:
        st.session_state.update(query=query.strip(), organism=organism.strip(), open_report=None)

    query = st.session_state.get("query", "")
    if query:
        run_search(query, st.session_state.get("organism", ""))
        return

    # Platform highlights. Every number is counted from the data, not written by hand.
    ui.markup(ui.stat_strip([(len(DATABASES), "scientific databases"),
                             (len(library.all_entries()), "featured proteins"),
                             (library.species_count(), "featured organisms")],
                            note="Open access · No account required"))

    st.markdown("### Start with a topic")
    st.caption("Topics overlap: a protein can belong to more than one, and every protein also "
               "keeps its place in the technical categories.")
    themes = library.themes()
    cols = st.columns(2)
    for i, theme in enumerate(themes):
        with cols[i % 2].container(border=True):
            ui.markup(ui.theme_head(theme))
            n = len(library.theme_entries(theme["name"]))
            st.button(f"Explore {n} proteins", key=f"theme_{i}", width="stretch",
                      on_click=go_to, args=("Featured library",),
                      kwargs={"library_theme": theme["name"], "library_category": None})

    st.markdown("### Not sure where to start?")
    cols = st.columns(2)
    for i, (text, icon_name, why, target) in enumerate(EXAMPLES):
        with cols[i % 2].container(border=True):
            ui.markup(ui.example_head(text, why, icon_name))
            if target.startswith("accession:"):
                st.button("View report", key=f"ex_{i}", width="stretch",
                          on_click=open_report, args=(target.split(":", 1)[1], "the home page"))
            else:
                st.button("Run this search", key=f"ex_{i}", width="stretch",
                          on_click=set_query, args=(target,))

    ui.markup(ui.how_it_works())
    st.caption("Browse every featured protein, including all technical categories, "
               "on the Featured library page.")
    ui.markup(ui.about_project())


def run_search(query: str, organism: str) -> None:
    if session_count("searches") >= SESSION_SEARCH_LIMIT:
        st.warning("You've reached this visit's search limit. Please come back later.")
        return
    try:
        candidates, problem = find_matches(query, organism)
        bump("searches")
    except SourceError as error:
        st.error(f"UniProt could not be reached right now ({error}). Please try again in a few minutes.")
        return
    if problem:
        st.warning(f"UniProt could not be reached right now ({problem}), so only matches from this "
                   "site's featured library are shown. Try again in a few minutes for the full list.")
    if not candidates:
        st.warning("No matches. Check the spelling, remove the organism filter, "
                   "or paste an accession like P07944.")
        return

    featured = [c for c in candidates if c["origin"] == search_rules.FEATURED]
    st.markdown(f"### {len(candidates)} match{'es' if len(candidates) != 1 else ''} for “{query}”")
    st.caption("Gene and protein names are shared between unrelated proteins, so check the "
               "organism before you open a report."
               + (f" The first {len(featured)} {'are' if len(featured) != 1 else 'is'} from this "
                  "site's curated library, which is a convenience, not a judgement that they are "
                  "the right match." if featured else ""))
    for i, c in enumerate(candidates):
        with st.container(border=True):
            cols = st.columns([5, 1], vertical_alignment="center")
            with cols[0]:
                ui.html(ui.match_card(c, featured=c["origin"] == search_rules.FEATURED))
            cols[1].button("View report", key=f"hit_{i}_{c['accession']}", width="stretch", type="primary",
                           on_click=open_report, args=(c["accession"], "search results"))


def page_library() -> None:
    if show_open_report():
        return
    catalogue = library.load_catalogue()
    st.title("Featured Microbial Protein Library")
    sources = catalogue["selection_sources"]
    st.markdown(
        "Curated for learning, with an emphasis on antimicrobial resistance plus foundational microbiology. "
        "Not a list of the most searched proteins. Selection basis: "
        f"[WHO-BPPL-2024]({sources['WHO-BPPL-2024']}) · [WHO-FPPL-2022]({sources['WHO-FPPL-2022']}) · "
        f"[CARD]({sources['CARD']}) · Foundational (educational relevance)."
    )
    entries = library.all_entries()
    theme_names = [t["name"] for t in library.themes()]
    categories = [c["name"] for c in catalogue["categories"]]
    groups = [f"Topic: {name}" for name in theme_names] + [f"Category: {name}" for name in categories]

    chosen = st.session_state.get("library_theme")
    default = f"Topic: {chosen}" if chosen in theme_names else None
    if default is None:
        category = st.session_state.get("library_category")
        default = f"Category: {category}" if category in categories else groups[0]
    group = st.selectbox("Show", groups, index=groups.index(default) if default in groups else 0,
                         help="Topics are beginner entry points. Categories are the full technical list.")

    if group.startswith("Topic: "):
        name = group.removeprefix("Topic: ")
        theme = next(t for t in library.themes() if t["name"] == name)
        shown = library.theme_entries(name)
        st.caption(theme["note"] + " Every protein below also appears in its category.")
    else:
        name = group.removeprefix("Category: ")
        shown = [e for e in entries if e["category"] == name]
        st.caption(f"{len(shown)} protein{'s' if len(shown) != 1 else ''} in this category.")

    filter_text = st.text_input("Filter this list", placeholder="e.g. KPC, gyrase, Klebsiella, P07944",
                                key="library_filter",
                                help="Filters the proteins shown above by name, gene, organism or "
                                     "accession. It does not search UniProt; use the home page for that.")
    if filter_text.strip():
        shown = search_rules.filter_entries(shown, filter_text)
        if not shown:
            elsewhere = search_rules.filter_entries(entries, filter_text)
            if elsewhere:
                names = ", ".join(e["label"] for e in elsewhere[:3])
                st.info(f"Nothing in this list matches “{filter_text.strip()}”, but "
                        f"{len(elsewhere)} featured protein{'s' if len(elsewhere) != 1 else ''} "
                        f"elsewhere in the library do: {names}"
                        f"{'…' if len(elsewhere) > 3 else ''}. Choose another topic or category above.")
            else:
                st.info(f"No featured protein matches “{filter_text.strip()}”. "
                        "Try another word, or search UniProt from the home page.")
        else:
            st.caption(f"{len(shown)} match{'es' if len(shown) != 1 else ''} in this list.")

    for e in shown:
        cols = st.columns([5, 1], vertical_alignment="center")
        with cols[0]:
            ui.html(ui.library_row(e, ready=library.load_snapshot(e["accession"]) is not None))
        cols[1].button("View report", key=f"open_{e['accession']}", width="stretch", type="primary",
                       on_click=open_report, args=(e["accession"], "the library"))


def page_methods() -> None:
    counts = curated.counts()
    st.title("Methods & data sources")
    st.markdown(f"""
**What this tool is.** A free, independent educational tool that gathers database records about one
protein and lays them out as a plain-language report. It is not affiliated with or endorsed by any of
the databases, the WHO, the CDC or CARD.

**How a report is made**
1. **Identify the exact protein** with UniProt. Gene names are not unique, so the reader chooses from
   all matches, optionally filtered by organism.
2. **Collect records** from UniProt, InterPro, RCSB PDB, AlphaFold DB and STRING. Each fact keeps its
   source link, an evidence label and its retrieval date.
3. **Add public-health context** (organism, public-health importance, lab testing) only where a person
   has checked it against sources such as the CDC, WHO or CARD.
4. **Lay out the report with fixed templates.** No AI writes the text. The report only repeats what the
   databases say, so it is as reliable as those records; errors in a database will appear here too.
   Missing or unreachable data is shown as "not available" instead of being filled in.

**The "Quick answer" and the plain-language summaries.** Every report opens with a few plain
sentences. They are assembled by fixed rules from the facts above plus short explanations written for
this project and stored in its code ({counts['organisms']} organisms, {counts['proteins']} proteins,
{counts['domains']} InterPro domains and a {counts['concepts']}-term glossary). Those explanations were drafted
during development with the help of an AI assistant (Claude), using only the sources listed beside each
one, and are stored as fixed text. Each shows its review status: "Source-reviewed" once the project's
author has checked it against those sources, "Pending scientific review" until then. No AI runs when you
use this site, and nothing is generated on the fly. Where no summary exists, the database's own wording
is shown and labelled as such.

**Featured library.** Curated proteins are fetched ahead of time and saved with their retrieval dates,
so they load instantly. Saved reports can become out of date; check the date on each fact.

**Explore with AI.** Each report has an "Explore with AI" tab with five ready-made prompts
(explain it to a beginner, its function, its structure and domains, its evidence and limits, a study
guide). Choosing one builds a prompt containing the protein's identity, the whole report, the
evidence labels, the retrieval dates and the source links, for you to copy into your own assistant
account. This site calls no AI service, sends your report nowhere, and pays no AI charges. What your
assistant then writes is outside this tool's checks.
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
- **Plain-language summaries exist only for part of the library.** Elsewhere the database wording is
  shown instead, and summaries still awaiting that review are labelled "Pending scientific review".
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
    ui.markup(ui.sidebar_brand())
    page = st.radio("Navigation", PAGES, key="nav", label_visibility="collapsed",
                    on_change=close_report)
    st.caption(DISCLAIMER)

{"Home": page_home, "Featured library": page_library, "Methods & data sources": page_methods}[page]()
