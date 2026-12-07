"""Runs the web page without internet, using pretend data.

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
    if not use_snapshots:  # pretend the protein is not in the saved library, so it is fetched "live"
        monkeypatch.setattr(brief.library, "load_snapshot", lambda accession: None)
    st.cache_data.clear()      # start every test with an empty memory
    st.cache_resource.clear()
    monkeypatch.setattr(uniprot, "find_candidates", lambda q, limit=10: [uniprot.summarise(UNREVIEWED_ENTRY)])
    monkeypatch.setattr(brief.collect, "build_factsheet", fake_factsheet)
    return AppTest.from_file("../app.py", default_timeout=30).run()


def page_text(at) -> str:
    return " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)


def test_search_builds_a_report_without_any_ai(monkeypatch):
    at = setup(monkeypatch)
    at.text_input[0].input("Q93IC2").run()
    at.button[0].click().run()
    assert not at.exception, at.exception
    text = page_text(at)
    assert "Hand-checked source" in text
    assert "Gap (STRING)" in text
    assert "retrieved" in text


def test_session_limit_stops_new_lookups(monkeypatch):
    at = setup(monkeypatch)
    at.session_state["lookups"] = 999
    at.text_input[0].input("Q93IC2").run()
    at.button[0].click().run()
    assert not at.exception
    assert any("limit" in w.value for w in at.warning)


def test_library_and_methods_pages_open(monkeypatch):
    at = setup(monkeypatch)
    at.sidebar.radio[0].set_value("📚 Featured library").run()
    assert not at.exception, at.exception
    assert "not** a list of the most searched" in page_text(at) or "most searched" in page_text(at)
    at.sidebar.radio[0].set_value("🔬 Methods & data sources").run()
    assert not at.exception, at.exception
    assert "Limitations" in page_text(at)


def test_saved_library_report_needs_no_lookup_and_ignores_limits(monkeypatch):
    at = setup(monkeypatch, use_snapshots=True)
    at.session_state["lookups"] = 999
    at.sidebar.radio[0].set_value("📚 Featured library").run()
    at.button(key="open_Q9F663").click().run()
    assert not at.exception, at.exception
    assert "Why featured" in page_text(at) or any("Why featured" in i.value for i in at.info)
    assert not any("limit" in w.value for w in at.warning)
