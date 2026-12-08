"""Runs the web page without internet, using pretend data and the saved library reports.

Streamlit's AppTest "clicks" through the page like a reader would.
"""

import html

import streamlit as st
from streamlit.testing.v1 import AppTest

import brief.collect
import brief.library
from brief.sources import uniprot
from tests.test_report import example_sheet
from tests.test_sources import UNREVIEWED_ENTRY


def fake_factsheet(accession, progress=lambda m: None):
    sheet = example_sheet()
    sheet.extras["plddt"] = [95.0] * 20 + [40.0] * 10 + [92.0] * 70
    sheet.extras["domains"] = [{"ipr": "IPR001460", "name": "Transpeptidase", "type": "domain", "start": 40, "end": 95}]
    return sheet


def setup(monkeypatch, use_snapshots=False):
    st.cache_data.clear()      # start every test with an empty memory
    st.cache_resource.clear()
    if not use_snapshots:  # pretend the protein is not in the saved library, so it is fetched "live"
        monkeypatch.setattr(brief.library, "load_snapshot", lambda accession: None)
    searches = []
    monkeypatch.setattr(uniprot, "find_candidates",
                        lambda q, limit=10, organism="": searches.append((q, organism)) or [uniprot.summarise(UNREVIEWED_ENTRY)])
    monkeypatch.setattr(brief.collect, "build_factsheet", fake_factsheet)
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    return at, searches


def page_text(at) -> str:
    parts = [m.value for m in at.markdown] + [c.value for c in at.caption]
    parts += [h.proto.body for h in at.get("html")]
    parts += [e.label for e in at.get("expander")]     # expander titles are part of the page too
    return " ".join(parts)


def search_and_build(at, query="Q93IC2", organism=""):
    at.text_input[0].input(query)
    at.text_input[1].input(organism)
    at.button[0].click().run()          # the Search button
    open_button = [b for b in at.button if b.label == "Open"][0]
    open_button.click().run()
    return at


def test_search_builds_a_tabbed_report(monkeypatch):
    at, searches = setup(monkeypatch)
    search_and_build(at, organism="Staphylococcus aureus")
    assert not at.exception, at.exception
    assert searches[-1] == ("Q93IC2", "")  # an exact accession is unique, so the organism filter is not needed
    text = page_text(at)
    assert [t.label for t in at.tabs] == ["Overview", "Biological function", "Domains", "Structures",
                                         "Functional associations", "Explore with AI", "Sources"]
    assert "Hand-checked source" in text and "retrieved" in text
    assert "Not available" in text and "STRING" in text
    assert "Sequence length" in text and "InterPro matches" in text


def test_open_replaces_the_list_with_the_report_and_offers_a_way_back(monkeypatch):
    """Caro's point: a reader must see that their click opened something."""
    at, _ = setup(monkeypatch)
    search_and_build(at)
    back = [b for b in at.button if b.label.startswith("← Back")]
    assert back, "the open report must offer a way back"
    assert not any(b.label == "Open" for b in at.button), "the list should be gone while a report is open"
    back[0].click().run()
    assert not at.exception, at.exception
    assert any(b.label == "Open" for b in at.button), "going back should show the list again"


def test_report_opens_with_a_plain_language_overview(monkeypatch):
    at, _ = setup(monkeypatch)
    search_and_build(at)
    text = page_text(at)
    for heading in ["At a glance", "The organism", "Why it matters",
                    "Supporting evidence and original database annotations"]:
        assert heading in text, heading


def test_explore_with_ai_offers_five_prompts_and_sends_nothing(monkeypatch):
    """The prompts must be copyable text and plain links: no AI service is called."""
    from brief import report

    at, _ = setup(monkeypatch)
    search_and_build(at)
    labels = [label for label, _ in report.PROMPT_CHOICES]
    assert len(labels) == 5
    options = [r.options for r in at.radio if set(labels) <= set(r.options)]
    assert options, "the five prompt choices are offered"
    code = " ".join(c.value for c in at.code)
    assert "Use only these facts" in code and "Q93IC2" in code
    assert [name for name, _ in report.ASSISTANTS] == ["Claude", "ChatGPT", "Gemini"]


def test_session_limit_stops_new_lookups(monkeypatch):
    at, _ = setup(monkeypatch)
    at.session_state["lookups"] = 999
    search_and_build(at)
    assert not at.exception
    assert any("limit" in w.value for w in at.warning)


def test_library_and_methods_pages_open(monkeypatch):
    at, _ = setup(monkeypatch)
    at.sidebar.radio[0].set_value("Featured library").run()
    assert not at.exception, at.exception
    assert "Not a list of the most searched proteins" in page_text(at)
    at.sidebar.radio[0].set_value("Methods & data sources").run()
    assert not at.exception, at.exception
    assert "Limitations" in page_text(at)


def test_home_topic_card_opens_that_topic_in_the_library(monkeypatch):
    at, _ = setup(monkeypatch)
    at.button(key="theme_1").click().run()          # the second home-page topic card
    assert not at.exception, at.exception
    assert at.sidebar.radio[0].value == "Featured library"
    assert at.selectbox[0].value == "Topic: Cellular Machinery"
    # The technical categories are still there, nothing was replaced.
    assert any(o.startswith("Category: ") for o in at.selectbox[0].options)


def test_home_shows_counted_highlights_and_topics(monkeypatch):
    at, _ = setup(monkeypatch)
    text = html.unescape(page_text(at))      # the cards are HTML, so "&" arrives escaped
    assert "49" in text and "featured protein reports" in text
    assert "No account" in text
    for name in ["Antibiotics & Resistance", "Cellular Machinery",
                 "Protein Structure", "Biotechnology & Discovery"]:
        assert name in text
    assert "1. Discover" in text and "2. Understand" in text and "3. Explore" in text


def test_home_example_runs_the_search_it_promises(monkeypatch):
    at, searches = setup(monkeypatch)
    at.button(key="ex_0").click().run()             # "What makes MRSA resistant to antibiotics?"
    assert not at.exception, at.exception
    assert searches and searches[-1][0] == "mecA"
    assert "match" in page_text(at)


def test_home_example_can_open_a_saved_report_directly(monkeypatch):
    at, _ = setup(monkeypatch, use_snapshots=True)
    at.button(key="ex_3").click().run()             # "Show me a finished report" -> P07944
    assert not at.exception, at.exception
    text = page_text(at)
    assert "P07944" in text and "At a glance" in text


def test_library_topic_keeps_every_category_available(monkeypatch):
    at, _ = setup(monkeypatch, use_snapshots=True)
    at.sidebar.radio[0].set_value("Featured library").run()
    options = at.selectbox[0].options
    assert len([o for o in options if o.startswith("Topic: ")]) == 4
    assert len([o for o in options if o.startswith("Category: ")]) == 7
    at.selectbox[0].set_value("Category: Fungal drug target").run()
    assert not at.exception, at.exception
    assert "P10613" in page_text(at)


def test_saved_library_report_needs_no_lookup_and_ignores_limits(monkeypatch):
    at, _ = setup(monkeypatch, use_snapshots=True)
    at.session_state["lookups"] = 999
    at.sidebar.radio[0].set_value("Featured library").run()
    at.button(key="open_Q9F663").click().run()
    assert not at.exception, at.exception
    assert "Why featured" in page_text(at)
    assert not any("limit" in w.value for w in at.warning)


def test_no_accuracy_guarantee_claims():
    import pathlib
    for path in ["app.py", "README.md", "brief/report.py", "brief/ui.py", "brief/education.py"]:
        text = pathlib.Path(__file__).resolve().parent.parent.joinpath(path).read_text().lower()
        for phrase in ["nothing is invented", "nothing can be invented", "guarantee"]:
            assert phrase not in text, (path, phrase)
