"""Runs the web page without internet, using pretend data and the saved library reports.

Streamlit's AppTest "clicks" through the page like a reader would.
"""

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
    return " ".join(parts)


def search_and_build(at, query="Q93IC2", organism=""):
    at.text_input[0].input(query)
    at.text_input[1].input(organism)
    at.button[0].click().run()          # the Search button
    build = [b for b in at.button if b.label.startswith("Build report")][0]
    build.click().run()
    return at


def test_search_builds_a_tabbed_report(monkeypatch):
    at, searches = setup(monkeypatch)
    search_and_build(at, organism="Staphylococcus aureus")
    assert not at.exception, at.exception
    assert searches[-1] == ("Q93IC2", "")  # an exact accession is unique, so the organism filter is not needed
    text = page_text(at)
    assert [t.label for t in at.tabs] == ["Overview", "Biological function", "Domains", "Structures",
                                         "Functional associations", "Sources"]
    assert "Hand-checked source" in text and "retrieved" in text
    assert "Not available" in text and "STRING" in text
    assert "Sequence length" in text and "InterPro domains" in text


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


def test_home_category_button_opens_library(monkeypatch):
    at, _ = setup(monkeypatch)
    at.button(key="cat_1").click().run()
    assert not at.exception, at.exception
    assert at.sidebar.radio[0].value == "Featured library"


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
