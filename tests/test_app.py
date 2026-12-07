"""Runs the web page without internet or a Claude key, using pretend data.

Streamlit's AppTest "clicks" through the page like a reader would, so we can check the
page works before putting it online.
"""

from streamlit.testing.v1 import AppTest

import brief.checker
import brief.collect
import brief.writer
from brief.sources import uniprot
from tests.test_sources import UNREVIEWED_ENTRY


def fake_factsheet(accession, progress=lambda m: None):
    from brief import big_picture
    from brief.facts import FactSheet

    sheet = FactSheet(accession)
    uniprot.collect(sheet, UNREVIEWED_ENTRY)
    big_picture.collect(sheet, accession, "mecA")
    sheet.extras["plddt"] = [95.0] * 20 + [40.0] * 10 + [92.0] * 70
    sheet.extras["domains"] = [{"ipr": "IPR001460", "name": "Transpeptidase", "type": "domain", "start": 40, "end": 95}]
    return sheet


def fake_draft(sheet, client=None):
    first = sheet.by_section("organism")[0]
    return [{"section": "organism", "sentences": [
        {"text": "MRSA is a staph germ that resists common antibiotics.", "fact_ids": [first.id]},
        {"text": "It was discovered on the moon.", "fact_ids": [first.id]},
    ]}]


def fake_ask(system, prompt, schema, effort="medium", client=None):
    return {"verdicts": [{"number": 1, "verdict": "supported", "reason": "ok"},
                         {"number": 2, "verdict": "unsupported", "reason": "Not in the source."}]}


def test_full_page_with_pretend_data(monkeypatch):
    monkeypatch.setattr(uniprot, "find_candidates",
                        lambda q, limit=10: [uniprot.summarise(UNREVIEWED_ENTRY)])
    monkeypatch.setattr(brief.collect, "build_factsheet", fake_factsheet)
    monkeypatch.setattr(brief.writer, "write_draft", fake_draft)
    monkeypatch.setattr(brief.checker, "ask_for_json", fake_ask)

    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.text_input[0].input("Q93IC2").run()
    assert not at.exception
    at.button[0].click().run()
    assert not at.exception, at.exception
    page = " ".join(m.value for m in at.markdown)
    assert "MRSA is a staph germ" in page
    assert "moon" in page and "~~" in page  # the false sentence appears only as struck out in the report
