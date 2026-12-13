"""Offline tests: no Groq, no internet, no model download.  Run:  python -m pytest tests -q"""
import hashlib
import math
import re
from pathlib import Path

import pytest

from src.crop_coach import agent, config, ingest_lib, llm, verify, weather as wx
from src.crop_coach.memory import Memory
from src.crop_coach.store import CropStore

GUIDE = Path(__file__).resolve().parent / "fixtures" / "SAMPLE_guide_placeholder.md"


def fake_embed(texts):
    """Bag-of-words hashing embedding: deterministic, no downloads."""
    out = []
    for t in texts:
        v = [0.0] * 256
        for w in re.findall(r"[a-z0-9]+", t.lower()):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 256] += 1.0
        n = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / n for x in v])
    return out


@pytest.fixture()
def store():
    s = CropStore(embedding_fn=fake_embed)
    s.add_chunks(ingest_lib.build_chunks(GUIDE))
    return s


# ---------- ingestion ----------
def test_chunks_are_tagged_and_bounded():
    chunks = ingest_lib.build_chunks(GUIDE)
    crops = ingest_lib.summarize(chunks)
    assert {"wheat", "rice", "general"} <= set(crops)
    assert all(len(c["text"]) <= config.CHUNK_MAX_CHARS + 50 for c in chunks)
    assert all(c["meta"]["section"] for c in chunks)


def test_detect_crop():
    assert ingest_lib.detect_crop("Wheat > Irrigation", "water the field") == "wheat"
    assert ingest_lib.detect_crop("Spraying", "applies to wheat and rice") == "general"
    assert ingest_lib.detect_crop("Intro", "paddy needs water") == "rice"


def test_pdf_pages_and_headings(tmp_path):
    from fpdf import FPDF
    pdf = FPDF(); pdf.set_font("Helvetica", size=11)
    pdf.add_page(); pdf.set_font("Helvetica", "B", 12); pdf.cell(0, 8, "WHEAT IRRIGATION", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, "Give the first irrigation 21 days after sowing. " * 12)
    pdf.add_page(); pdf.set_font("Helvetica", "B", 12); pdf.cell(0, 8, "RICE WATER", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=11)
    pdf.multi_cell(0, 6, "Keep water in the rice field after transplanting. " * 12)
    p = tmp_path / "g.pdf"; pdf.output(str(p))
    chunks = ingest_lib.build_chunks(p)
    pages = {c["meta"]["page"] for c in chunks}
    assert pages == {1, 2}
    assert {c["meta"]["crop"] for c in chunks if c["meta"]["page"] == 1} == {"wheat"}
    assert {c["meta"]["crop"] for c in chunks if c["meta"]["page"] == 2} == {"rice"}


def test_scanned_pdf_rejected(tmp_path):
    from fpdf import FPDF
    pdf = FPDF(); pdf.add_page(); p = tmp_path / "scan.pdf"; pdf.output(str(p))
    with pytest.raises(ingest_lib.ScannedPdfError):
        ingest_lib.build_chunks(p)


# ---------- store ----------
def test_crop_filter_and_no_duplicates(store):
    store.add_chunks(ingest_lib.build_chunks(GUIDE))          # re-ingest same file
    n = store.count()
    assert n == len(ingest_lib.build_chunks(GUIDE))             # replaced, not doubled
    crops = {h["crop"] for h in store.search("irrigation water", "rice", 10)}
    assert "wheat" not in crops and crops <= {"rice", "general"}


# ---------- verify ----------
def test_verify_flags_invented_numbers_and_bad_tags():
    ev = {"G1": "Avoid spraying when wind speed is above 15 km/h.", "WX": "Next 6 hours: maximum wind 9 km/h."}
    ok = verify.check("Do not spray if wind is above 15 km/h [G1]. Wind is 9 km/h now [WX].", ev)
    assert not ok.unsupported and ok.citations == ["G1", "WX"]
    bad = verify.check("Do not spray if wind is above 40 km/h [G1].", ev)
    assert bad.unsupported and bad.unsupported[0][1] == [40.0]
    cite_after_period = verify.check("Avoid spraying above 15 km/h. [G1]", ev)
    assert not cite_after_period.unsupported and cite_after_period.citations == ["G1"]
    fake = verify.check("Spray today [G9].", ev)
    assert fake.invalid == ["G9"] and not fake.guide_citations
    assert verify.strip_invalid("Spray today [G9] [G1].", {"G1"}) == "Spray today [G1]."


def test_verify_allows_farmers_own_numbers_and_spelled_numbers():
    ev = {"G1": "Irrigate twenty to 25 days after sowing; wait six hours."}
    assert not verify.check("Your crop is 23 days old. Wait 6 hours [G1].", ev, "my wheat is 23 days old").unsupported


# ---------- weather ----------
def test_weather_summary_is_computed_in_python():
    s = wx.summarize(wx.sample_forecast(), place="Test", sample=True)
    assert s["windows"][6]["rain_prob_max"] < 50 <= s["windows"][24]["rain_prob_max"]
    assert 6 <= s["hours_until_rain"] <= 8
    text = wx.to_text(s)
    assert "Next 6 hours" in text and "SAMPLE DATA" in text and "expected in about" in text


def test_safe_spray_windows_and_what_if_and_disease_risks():
    plan = wx.safe_spray_windows(wx.sample_forecast())
    assert plan["total_hours"] == 72 and plan["next_window"] is not None
    assert any(not sl["safe"] and sl["reason"] == "Rain" for sl in plan["slots"])

    raw_blight = wx.custom_forecast(rain_in_hours=2, rain_mm_24h=12.0, wind_kmh=8.0, temp_max=19.0, humidity_avg=88.0)
    sum_blight = wx.summarize(raw_blight, place="Sim", sample=True)
    risks_potato = wx.disease_risks(sum_blight, "potato")
    assert any("Late Blight" in r["title"] for r in risks_potato)

    raw_wind = wx.custom_forecast(rain_in_hours=-1, rain_mm_24h=0.0, wind_kmh=30.0, temp_max=28.0, humidity_avg=60.0)
    sum_wind = wx.summarize(raw_wind, place="Sim", sample=True)
    risks_banana = wx.disease_risks(sum_wind, "banana")
    assert any("Wind Snapping" in r["title"] for r in risks_banana)


def test_readability_stats():
    st_plain = verify.readability_stats("Do not spray today [G1]. Rain is expected in 6 hours [WX].")
    assert st_plain["grade"] <= 8.5 and st_plain["words"] > 0 and st_plain["label"] in ("Very Clear", "Clear")


def test_i18n_covers_all_languages():
    from src.crop_coach import i18n
    for lang in ("English", "Hindi", "Punjabi", "Telugu", "Tamil", "Malayalam"):
        assert i18n.t(lang, "app_title")
        assert i18n.t(lang, "tab_tip")
        assert i18n.t(lang, "get_advice_btn")
        assert lang in i18n.t(lang, "listen_btn", lang=lang)


# ---------- agent (scripted fake LLM) ----------
class Script:
    def __init__(self, *replies): self.replies, self.prompts = list(replies), []
    def __call__(self, prompt):
        self.prompts.append(prompt)
        r = self.replies.pop(0)
        if isinstance(r, Exception): raise r
        return r


def _tip(store, script, **kw):
    return agent.run_agent("Should I spray my wheat today?", "wheat", store, weather_text="Next 6 hours: maximum wind 9 km/h.",
                           place="Test", mode="tip", ask=script, **kw)


def _first_spray_tag(store):
    hits = store.search("Should I spray my wheat today?", "wheat", config.TOP_K_SEED)
    for i, h in enumerate(hits, 1):
        if "Do not spray if rain" in h["text"]:
            return f"G{i}"
    pytest.skip("fake embeddings did not retrieve the spraying passage")


def test_agent_happy_path_with_search_then_answer(store):
    tag = _first_spray_tag(store)
    s = Script("SEARCH: spraying rain wind",
               f"ACTION: Do not spray if rain is expected within 6 hours [{tag}].\nWHY: Rain washes the product off [{tag}]. Wind is 9 km/h [WX].\n"
               "CONFIDENCE: HIGH\nUNCERTAINTY: The forecast may change.\nESCALATE: NO")
    tip = _tip(store, s)
    assert tip.status == "ok" and tip.grounded and tip.searches == ["spraying rain wind"]
    assert tip.citations and tip.confidence in ("HIGH", "MEDIUM", "LOW") and not tip.warnings


def test_agent_refuses_after_failed_repair(store):
    tag = _first_spray_tag(store)
    bad = f"ACTION: Do not spray if wind is above 40 km/h [{tag}].\nWHY: Because [{tag}].\nCONFIDENCE: HIGH\nUNCERTAINTY: none\nESCALATE: NO"
    tip = _tip(store, Script(bad, bad))
    assert tip.status == "unverified" and tip.escalate and "not giving a recommendation" in tip.action


def test_agent_repair_can_fix(store):
    tag = _first_spray_tag(store)
    bad = f"ACTION: Do not spray if wind is above 40 km/h [{tag}].\nWHY: x [{tag}].\nCONFIDENCE: HIGH\nUNCERTAINTY: u\nESCALATE: NO"
    good = f"ACTION: Do not spray if rain is expected within 6 hours [{tag}].\nWHY: Rain washes it off [{tag}].\nCONFIDENCE: MEDIUM\nUNCERTAINTY: u\nESCALATE: NO"
    tip = _tip(store, Script(bad, good))
    assert tip.status == "ok" and tip.steps == 2


def test_agent_insufficient_and_llm_error(store):
    assert _tip(store, Script("INSUFFICIENT_CONTEXT")).status == "insufficient"
    err = _tip(store, Script(llm.LLMUnavailable("RateLimitError: 429")))
    assert err.status == "error" and "busy" in err.action and err.escalate


def test_agent_tolerates_markdown_and_preamble(store):
    tag = _first_spray_tag(store)
    reply = (f"Sure, here you go.\n**ACTION:** Do not spray if rain is expected within 6 hours [{tag}].\n"
             f"**WHY:** Rain washes it off [{tag}].\n**CONFIDENCE:** HIGH\n**UNCERTAINTY:** Forecast may change.\n**ESCALATE:** NO")
    assert _tip(store, Script(reply)).status == "ok"


def test_serious_keyword_forces_escalation(store):
    reply = "ANSWER: Contact the extension officer [G1].\nCONFIDENCE: HIGH\nUNCERTAINTY: u\nESCALATE: NO"
    tip = agent.run_agent("My wheat is dying and it is spreading", "wheat", store, mode="ask", ask=Script(reply))
    assert tip.status == "ok" and tip.escalate and any("serious" in r for r in tip.escalate_reasons)


# ---------- memory ----------
def test_memory_followup_and_saved_solution():
    m = Memory(":memory:")
    t = agent.Tip(status="ok", mode="ask", crop="wheat", question="yellow stripes on wheat leaves what to do",
                  action="Report yellow rust to the extension officer.", confidence="HIGH")
    qid = m.save(t)
    assert m.pending()["id"] == qid
    assert m.pending(exclude_id=qid) is None
    assert m.similar_solution("yellow stripes on my wheat leaves", "wheat") is None   # not marked worked yet
    m.set_outcome(qid, "worked", "thanks")
    assert m.pending() is None
    assert m.similar_solution("yellow stripes on my wheat leaves", "wheat")["id"] == qid
    assert m.similar_solution("yellow stripes on my wheat leaves", "rice") is None
