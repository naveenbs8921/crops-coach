"""Crop Coach - Streamlit app.   Run:  streamlit run app.py"""
import hashlib
import html
import io
import json
import re
from dataclasses import replace
from urllib.parse import quote

import streamlit as st

from src.crop_coach import agent, config, ingest_lib, llm, verify, weather as wx
from src.crop_coach.memory import Memory
from src.crop_coach.store import CropStore

st.set_page_config(page_title="Crop Coach", page_icon="🌾", layout="wide")

st.markdown("""<style>
.stApp{background:#f6f8f2}
.block-container{padding-top:1.25rem;padding-bottom:2.6rem;max-width:1140px}
section[data-testid="stSidebar"]{background:#eef3e7;border-right:1px solid #d5e0ca}
.stButton>button[kind="primary"],.stFormSubmitButton>button{min-height:46px;font-weight:700;font-size:1rem;border-radius:12px;background:#1f6b43;border-color:#1f6b43;color:#fff;box-shadow:0 4px 12px rgba(31,107,67,.18)}
.stButton>button[kind="primary"]:hover,.stFormSubmitButton>button:hover{background:#185535;border-color:#185535}
.stButton>button[kind="secondary"]{min-height:40px;border-radius:10px;font-weight:600;border:1px solid #c7d6bc;background:#fff;color:#1d3b26}
.stButton>button[kind="secondary"]:hover{border-color:#286244;background:#edf5ea}
.stTabs [data-baseweb="tab-list"]{gap:8px;background:#e8efe0;padding:5px;border-radius:12px}
.stTabs [data-baseweb="tab"]{border-radius:9px;padding:8px 16px;font-weight:700;color:#2e4835}
.stTabs [aria-selected="true"]{background:#fff !important;color:#184a2f !important;box-shadow:0 2px 8px rgba(24,63,44,.1)}
.cc-hero{background:linear-gradient(135deg,#153b27 0%,#1f603e 56%,#358258 100%);color:#fff;border-radius:18px;padding:22px 26px;margin-bottom:18px;border-top:5px solid #e2a93b;box-shadow:0 10px 26px rgba(21,59,39,.16)}
.cc-hero-top{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px}
.cc-hero h1{margin:0 0 6px;font-size:2.05rem;font-weight:800;letter-spacing:-.02em;color:#fff}
.cc-hero p{margin:0 0 14px;font-size:1.04rem;color:#e6f4ec;line-height:1.45}
.cc-pills{display:flex;flex-wrap:wrap;gap:8px}
.cc-pill{background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.26);color:#fff;border-radius:999px;padding:5px 13px;font-size:.85rem;font-weight:600}
.cc-wx-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:6px 0 8px}
.cc-wx-card{background:#fff;border:1px solid #d9e4d0;border-radius:14px;padding:14px 16px;box-shadow:0 3px 10px rgba(24,63,44,.05)}
.cc-wx-lbl{font-size:.82rem;font-weight:700;color:#4a5d4c;margin-bottom:4px}
.cc-wx-val{font-size:1.55rem;font-weight:800;color:#14281a;line-height:1.2;margin-bottom:6px}
.cc-wx-tag{display:inline-block;padding:2px 9px;border-radius:999px;font-size:.76rem;font-weight:700}
.wx-ok{background:#e2f4e6;color:#1b5c2c}.wx-warn{background:#fdf0d5;color:#7a5100}.wx-bad{background:#fde2de;color:#8e2519}
.cc-card{background:#fff;border:1px solid #d5e2cb;border-left:7px solid #1f6b43;border-radius:16px;padding:22px 24px;margin:10px 0 12px;box-shadow:0 6px 18px rgba(24,63,44,.07)}
.cc-card.cc-refuse{border-left-color:#7d857e;background:#f4f5f2}
.cc-head{font-size:.86rem;font-weight:800;text-transform:uppercase;letter-spacing:.05em;color:#1f6b43;margin-bottom:8px}
.cc-refuse .cc-head{color:#5c635d}
.cc-action{font-size:1.36rem;line-height:1.45;font-weight:700;color:#142217;margin-bottom:12px}
.cc-why{font-size:1.04rem;line-height:1.62;color:#273829}
.cc-meta{margin-top:14px;font-size:.92rem;color:#465748;line-height:1.75;display:flex;flex-wrap:wrap;align-items:center;gap:8px}
.cc-chip{display:inline-block;padding:3px 11px;border-radius:999px;font-weight:700;font-size:.82rem}
.conf-HIGH{background:#dcf2e0;color:#1b592b}.conf-MEDIUM{background:#fbf0c9;color:#735600}.conf-LOW{background:#fce0db;color:#8e2a1b}
.cc-clarity{background:#e7f1fa;color:#154c79}
.cc-badge{display:inline-block;background:#e3efe0;color:#1f5838;border:1px solid #c5dcc0;border-radius:5px;padding:0 6px;font-size:.76rem;font-weight:700;margin:0 2px;vertical-align:1px}
.cc-escalate{background:#fff1ee;border:1px solid #eabcb3;border-left:7px solid #b83823;border-radius:16px;padding:16px 20px;color:#5a2117;margin:8px 0 14px;box-shadow:0 4px 12px rgba(184,56,35,.07)}
.cc-alert{border-radius:14px;padding:13px 17px;margin:8px 0;border:1px solid;box-shadow:0 3px 10px rgba(0,0,0,.04)}
.cc-alert-HIGH{background:#fff2f0;border-color:#efb5ad;border-left:7px solid #c93424;color:#5f1a13}
.cc-alert-MEDIUM{background:#fffbe6;border-color:#f0d88b;border-left:7px solid #d48806;color:#5e4200}
.cc-alert-title{font-weight:800;font-size:1rem;margin-bottom:3px}
.cc-alert-trig{font-size:.86rem;opacity:.9;margin-bottom:4px}
.cc-win-ok{background:#ebf7ee;border:1px solid #b7dfc0;border-left:7px solid #1f6b43;border-radius:14px;padding:13px 17px;color:#163d28;margin:10px 0;font-size:.98rem}
.cc-win-warn{background:#fff4f1;border:1px solid #edc0b7;border-left:7px solid #c93424;border-radius:14px;padding:13px 17px;color:#632116;margin:10px 0;font-size:.98rem}
.cc-tl-wrap{background:#fff;border:1px solid #d8e3cf;border-radius:14px;padding:14px 16px;margin-bottom:14px;box-shadow:0 3px 10px rgba(24,63,44,.04)}
.cc-tl-day{font-size:.84rem;font-weight:700;color:#3d513f;margin:8px 0 4px}
.cc-tl-grid{display:grid;grid-template-columns:repeat(24,minmax(0,1fr));gap:3px}
.cc-slot{height:26px;border-radius:5px;display:flex;align-items:center;justify-content:center;font-size:.68rem;font-weight:700;cursor:default}
.cc-slot-safe{background:#247a4c;color:#fff}
.cc-slot-Rain{background:#d9534f;color:#fff}
.cc-slot-Wind{background:#e08e26;color:#fff}
.cc-slot-Heat{background:#c9302c;color:#fff}
.cc-tl-leg{display:flex;flex-wrap:wrap;gap:14px;font-size:.82rem;color:#445746;margin-top:10px}
.cc-dot{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:5px;vertical-align:-1px}
.cc-trace{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 10px}
.cc-step{background:#eef4ea;border:1px solid #c7d9bf;color:#24472c;border-radius:999px;padding:3px 10px;font-size:.8rem;font-weight:600}
.cc-quote{background:#f5f8f2;border-left:3px solid #9db892;border-radius:6px;padding:10px 14px;font-size:.92rem;color:#263427;white-space:pre-wrap;margin-bottom:10px}
@media(max-width:768px){.cc-wx-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.cc-tl-grid{grid-template-columns:repeat(12,minmax(0,1fr))}}
</style>""", unsafe_allow_html=True)

CROP_ICONS = {
    "wheat": "🌾",
    "rice": "🌾",
    "tomato": "🍅",
    "potato": "🥔",
    "onion": "🧅",
    "brinjal": "🍆",
    "chilli": "🌶️",
    "okra": "🌿",
    "mango": "🥭",
    "banana": "🍌",
    "grapes": "🍇",
    "citrus": "🍊",
}

LANG_TTS = {
    "English": "en",
    "Hindi": "hi",
    "Punjabi": "pa",
    "Telugu": "te",
    "Tamil": "ta",
    "Malayalam": "ml",
}


@st.cache_data(ttl=3600, show_spinner=False)
def synthesize_mp3(text: str, lang_name: str) -> bytes:
    from gtts import gTTS

    buf = io.BytesIO()
    gTTS(text=text, lang=LANG_TTS.get(lang_name, "en"), slow=False).write_to_fp(buf)
    return buf.getvalue()


# ---------------- cached resources ----------------
@st.cache_resource(show_spinner="Loading the embedding model (first run only)...")
def get_store() -> CropStore:
    store = CropStore(persist_directory=str(config.CHROMA_DIR))
    store.warmup()
    return store


@st.cache_resource
def get_memory() -> Memory:
    return Memory()


@st.cache_data(ttl=3600, show_spinner=False)
def cached_geocode(name: str):
    return wx.geocode(name)


@st.cache_data(ttl=900, show_spinner=False)
def cached_forecast(lat: float, lon: float):
    return wx.fetch_forecast(lat, lon)


def index_files(store: CropStore, paths, forced=None) -> int:
    total = 0
    for p in paths:
        total += store.add_chunks(ingest_lib.build_chunks(p, forced_crop=forced))
    return total


def guide_files():
    return sorted(p for p in config.GUIDE_DIR.glob("*") if p.suffix.lower() in (".pdf", ".md", ".txt"))


store, mem = get_store(), get_memory()
if store.count() == 0 and guide_files():
    with st.spinner("Indexing the guide for the first time..."):
        try:
            index_files(store, guide_files())
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not index the guide: {e}")

# ---------------- sidebar ----------------
st.sidebar.title("🌾 Crop Coach")
st.sidebar.caption("Pick your crop, language & local weather")
crop = st.sidebar.selectbox(
    "Crop",
    list(config.CROPS),
    key="crop",
    format_func=lambda c: f"{CROP_ICONS.get(c, '🌱')} {c.title()}",
)
language = st.sidebar.selectbox("Output language", list(LANG_TTS), key="language")

wx_mode = st.sidebar.radio(
    "Weather source",
    ["Live Open-Meteo", "Sample weather (offline demo)", "What-If Simulator (live sliders)"],
    key="wx_mode",
)

loc = None
place_q = config.DEFAULT_PLACE
sim_params = None

if wx_mode == "Live Open-Meteo":
    place_q = st.sidebar.text_input("Your place (village or town)", value=config.DEFAULT_PLACE, key="place")
    if place_q.strip():
        try:
            results = cached_geocode(place_q.strip())
            if results:
                label = st.sidebar.selectbox("Pick the right match", [r["label"] for r in results], key="match")
                loc = next(r for r in results if r["label"] == label)
            else:
                st.sidebar.warning("Place not found. Try a bigger nearby town.")
        except wx.WeatherError as e:
            st.sidebar.warning(f"{e}. Switch to Sample weather or What-If Simulator.")
elif wx_mode == "Sample weather (offline demo)":
    st.sidebar.caption("Offline demo forecast: dry now, shower starting in ~7 hours.")
else:
    st.sidebar.caption("Drag sliders to watch disease alerts, spraying windows & tips react live:")
    sim_rain_hr = st.sidebar.slider("Rain starts in (hours, -1 = no rain)", -1, 24, 8, key="sim_rain_hr")
    sim_rain_mm = st.sidebar.slider("24h rainfall (mm)", 0.0, 40.0, 4.0, step=0.5, key="sim_rain_mm")
    sim_wind = st.sidebar.slider("Wind speed (km/h)", 0, 45, 10, key="sim_wind")
    sim_temp = st.sidebar.slider("Max temperature (°C)", 10, 45, 26, key="sim_temp")
    sim_hum = st.sidebar.slider("Average humidity (%)", 20, 100, 65, key="sim_hum")
    sim_params = (sim_rain_hr, sim_rain_mm, sim_wind, sim_temp, sim_hum)

with st.sidebar.expander("📚 Guide (knowledge base)"):
    stats = store.stats()
    st.write(f"**{stats['chunks']}** passages from: {', '.join(stats['sources']) or 'nothing yet'}")
    st.caption(f"By crop tag: {stats['crops']}")
    up = st.file_uploader("Upload a guide (PDF, .md or .txt)", type=["pdf", "md", "txt"], key="upload")
    forced = st.selectbox("Crop tag for this file", ["auto-detect"] + list(config.CROPS), key="forced")
    if up and st.button("Add to knowledge base", key="add_guide"):
        dest = config.GUIDE_DIR / up.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(up.getvalue())
        try:
            n = index_files(store, [dest], None if forced == "auto-detect" else forced)
            st.success(f"Indexed {n} passages from {up.name}.")
            st.rerun()
        except ingest_lib.ScannedPdfError as e:
            st.error(str(e))
        except Exception as e:  # noqa: BLE001
            st.error(f"Could not read the file: {e}")
    if st.button("Rebuild index from data/guide", key="rebuild"):
        store.reset()
        try:
            st.success(f"Re-indexed {index_files(store, guide_files())} passages.")
            st.rerun()
        except Exception as e:  # noqa: BLE001
            st.error(str(e))
st.sidebar.caption(f"Model: {config.MODEL}")


# ---------------- shared helpers ----------------
def badge(text: str) -> str:
    return re.sub(r"\[(G\d+|WX)\]", r"<span class='cc-badge'>\1</span>", html.escape(text))


def load_weather_bundle():
    if wx_mode == "Sample weather (offline demo)":
        raw, place, is_sample = wx.sample_forecast(), "Sample place (offline)", True
    elif wx_mode == "What-If Simulator (live sliders)":
        raw, place, is_sample = wx.custom_forecast(*sim_params), "What-If Simulator", True
    else:
        if not loc:
            raise wx.WeatherError("Location not found. Check the place name or switch Weather source.")
        raw, place, is_sample = cached_forecast(loc["lat"], loc["lon"]), loc["label"], False
    summary = wx.summarize(raw, place=place, sample=is_sample)
    return raw, summary, wx.to_text(summary)


def show_weather(s: dict) -> None:
    w6, w24 = s["windows"][6], s["windows"][24]
    r6 = w6["rain_prob_max"]
    r24 = w24["rain_prob_max"]
    wind24 = w24["wind_max"]
    tmax = w24["temp_max"]
    tmin = w24["temp_min"]

    r6_tag, r6_cls = ("Rain likely" if (r6 is not None and r6 >= 50) else "Dry window"), ("wx-bad" if (r6 is not None and r6 >= 50) else "wx-ok")
    r24_tag, r24_cls = (f"{w24['rain_mm']} mm expected" if w24["rain_mm"] >= 0.2 else "Low rain"), ("wx-warn" if (r24 is not None and r24 >= 50) else "wx-ok")
    w_tag, w_cls = ("Too windy for spray" if (wind24 is not None and wind24 > 15) else "Calm wind"), ("wx-bad" if (wind24 is not None and wind24 > 15) else "wx-ok")
    t_tag, t_cls = ("Too hot (>35 °C)" if (tmax is not None and tmax > 35) else "Good field temp"), ("wx-bad" if (tmax is not None and tmax > 35) else "wx-ok")

    st.markdown(
        f"""<div class="cc-wx-grid">
          <div class="cc-wx-card">
            <div class="cc-wx-lbl">🌧️ Rain chance (next 6h)</div>
            <div class="cc-wx-val">{r6 if r6 is not None else '-'}%</div>
            <span class="cc-wx-tag {r6_cls}">{r6_tag}</span>
          </div>
          <div class="cc-wx-card">
            <div class="cc-wx-lbl">🌦️ Rain chance (24h)</div>
            <div class="cc-wx-val">{r24 if r24 is not None else '-'}%</div>
            <span class="cc-wx-tag {r24_cls}">{html.escape(r24_tag)}</span>
          </div>
          <div class="cc-wx-card">
            <div class="cc-wx-lbl">💨 Strongest wind (24h)</div>
            <div class="cc-wx-val">{wind24 if wind24 is not None else '-'} km/h</div>
            <span class="cc-wx-tag {w_cls}">{w_tag}</span>
          </div>
          <div class="cc-wx-card">
            <div class="cc-wx-lbl">🌡️ Temperature (24h)</div>
            <div class="cc-wx-val">{tmin}–{tmax} °C</div>
            <span class="cc-wx-tag {t_cls}">{t_tag}</span>
          </div>
        </div>""",
        unsafe_allow_html=True,
    )
    prefix = "SIMULATED / SAMPLE weather · " if s["sample"] else "Live Open-Meteo · "
    st.caption(f"{prefix}{s['place']} · updated {s['fetched_at']}")


def render_disease_radar(summary: dict, crop_name: str) -> None:
    alerts = wx.disease_risks(summary, crop_name)
    if not alerts:
        return
    st.markdown("#### 🚨 Proactive Weather-Disease Risk Radar")
    for a in alerts:
        st.markdown(
            f"<div class='cc-alert cc-alert-{html.escape(a['severity'])}'>"
            f"<div class='cc-alert-title'>{html.escape(a['title'])} ({html.escape(a['severity'])})</div>"
            f"<div class='cc-alert-trig'>Trigger: {html.escape(a['trigger'])}</div>"
            f"<div>{html.escape(a['action'])}</div></div>",
            unsafe_allow_html=True,
        )


def render_spray_timeline(raw: dict) -> None:
    plan = wx.safe_spray_windows(raw)
    nw = plan["next_window"]
    if nw:
        st.markdown(
            f"<div class='cc-win-ok'>✅ <b>Next safe spraying window:</b> {html.escape(nw['start'])} → "
            f"{html.escape(nw['end'])} ({nw['hours']} hrs) &nbsp;·&nbsp; "
            f"{plan['safe_hours']}/{plan['total_hours']} hrs safe over next 72h</div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='cc-win-warn'>⚠️ <b>No safe spraying window</b> found in the next {plan['total_hours']} hours "
            f"(rain within 6h, wind &gt;15 km/h, or temp &gt;35 °C).</div>",
            unsafe_allow_html=True,
        )

    slots = plan["slots"][:48]
    by_day = {}
    for sl in slots:
        by_day.setdefault(sl["day"], []).append(sl)

    rows_html = []
    for day, dslots in list(by_day.items())[:2]:
        cells = []
        for sl in dslots:
            cls = "cc-slot-safe" if sl["safe"] else f"cc-slot-{sl['reason']}"
            tip_txt = f"{sl['label']} · {sl['reason']} | Temp {sl['temp']}°C | Wind {sl['wind']} km/h | Rain {sl['rain_prob']}%"
            cells.append(f"<div class='cc-slot {cls}' title='{html.escape(tip_txt)}'>{sl['hour']:02d}</div>")
        rows_html.append(
            f"<div class='cc-tl-day'>{html.escape(day)}</div>"
            f"<div class='cc-tl-grid'>{''.join(cells)}</div>"
        )
    legend = (
        "<div class='cc-tl-leg'>"
        "<span><span class='cc-dot' style='background:#247a4c'></span>Safe to spray</span>"
        "<span><span class='cc-dot' style='background:#d9534f'></span>Rain risk (&lt;6h)</span>"
        "<span><span class='cc-dot' style='background:#e08e26'></span>Wind &gt;15 km/h</span>"
        "<span><span class='cc-dot' style='background:#c9302c'></span>Heat &gt;35 °C</span>"
        "</div>"
    )
    st.markdown(f"<div class='cc-tl-wrap'><b>⏱️ 48-Hour Spraying Window Timeline</b> (hover any hour for forecast details){''.join(rows_html)}{legend}</div>",
                unsafe_allow_html=True)


def render_action_bar(tip: agent.Tip, lang_name: str, key_prefix: str = "tip") -> None:
    clean_action = verify.strip_cites(tip.action).strip()
    clean_why = verify.strip_cites(tip.why).strip() if tip.why else ""
    spoken = f"{clean_action} {clean_why}".strip()
    if not spoken:
        return
    wa_msg = f"Crop Coach ({tip.crop.title()}): {clean_action}" + (f"\nWhy: {clean_why}" if clean_why else "")
    wa_url = f"https://wa.me/?text={quote(wa_msg)}"
    audio_id = hashlib.md5(f"{lang_name}:{spoken}".encode("utf-8")).hexdigest()
    play_key = f"play_audio_{key_prefix}"

    b1, b2, _ = st.columns([1.3, 1.4, 2.3])
    if b1.button(f"🔊 Listen ({lang_name})", key=f"btn_listen_{key_prefix}_{audio_id[:8]}", width="stretch"):
        st.session_state[play_key] = audio_id
    b2.link_button("📲 Share on WhatsApp", wa_url, width="stretch")

    if st.session_state.get(play_key) == audio_id:
        try:
            with st.spinner(f"Generating {lang_name} audio..."):
                mp3 = synthesize_mp3(spoken, lang_name)
            st.audio(mp3, format="audio/mp3", autoplay=True)
        except Exception as e:  # noqa: BLE001
            st.warning(f"Audio playback unavailable (check internet connection): {e}")


def translate_tip_for_display(tip: agent.Tip, target_lang: str) -> agent.Tip:
    if target_lang == "English" or tip.status != "ok":
        return tip
    try:
        return replace(
            tip,
            action=llm.translate_text(tip.action, target_lang),
            why=llm.translate_text(tip.why, target_lang) if tip.why else "",
            uncertainty=llm.translate_text(tip.uncertainty, target_lang) if tip.uncertainty else "",
        )
    except llm.LLMUnavailable:
        return tip


def render_tip(tip: agent.Tip, clarity: dict = None, lang_name: str = "English", key_prefix: str = "tip") -> None:
    if tip.status != "ok":
        st.markdown(f"<div class='cc-card cc-refuse'><div class='cc-head'>No verified answer</div>"
                    f"<div class='cc-action'>{html.escape(tip.action)}</div></div>", unsafe_allow_html=True)
        for w in tip.warnings:
            st.caption(w)
        if tip.status == "error":
            st.caption(f"Details: {tip.raw}")
    else:
        head = "Do this today" if tip.mode == "tip" else "Answer"
        why = f"<div class='cc-why'><b>Why: </b>{badge(tip.why)}</div>" if tip.why else ""
        clarity_chip = ""
        if clarity and clarity.get("words", 0) > 0:
            clarity_chip = (
                f"<span class='cc-chip cc-clarity'>Clarity: {html.escape(clarity['label'])} "
                f"(Grade {clarity['grade']})</span>"
            )
        st.markdown(
            f"<div class='cc-card'><div class='cc-head'>{head}</div>"
            f"<div class='cc-action'>{badge(tip.action)}</div>{why}"
            f"<div class='cc-meta'><span class='cc-chip conf-{tip.confidence}'>Confidence: {tip.confidence.title()}</span>"
            f"{clarity_chip}<span>{html.escape(tip.uncertainty)}</span></div></div>",
            unsafe_allow_html=True,
        )
        render_action_bar(tip, lang_name, key_prefix=key_prefix)

    if tip.escalate or tip.status != "ok":
        reasons = "".join(f"<li>{html.escape(r)}</li>" for r in tip.escalate_reasons)
        st.markdown(f"<div class='cc-escalate'><b>Talk to an expert</b><br>{html.escape(config.ESCALATION_TEXT)}"
                    f"<ul style='margin:6px 0 0 16px'>{reasons}</ul></div>", unsafe_allow_html=True)
    else:
        st.caption(config.FOOTER_TEXT)

    if tip.citations:
        with st.expander(f"Sources used ({len(tip.citations)})"):
            for c in tip.citations:
                st.markdown(f"**[{c['tag']}]** {c['label']}")
                st.markdown(f"<div class='cc-quote'>{html.escape(c['text'])}</div>", unsafe_allow_html=True)

    with st.expander("How this answer was made (Agent Trace)"):
        steps_trace = [f"1. Crop-Filtered Seed Search ({tip.crop} + general)"]
        if tip.searches:
            steps_trace.append(f"2. Agent Follow-up Search ({len(tip.searches)}x)")
        if any(c.get("kind") == "weather" for c in tip.citations):
            steps_trace.append("3. Python Weather [WX] Grounding")
        steps_trace.append("4. Number & Citation Fact-Check")
        steps_trace.append(f"5. Confidence Calibration ({tip.best_score:.2f} sim)")
        if lang_name != "English" and tip.status == "ok":
            steps_trace.append(f"6. Verified Translation ({lang_name})")
        pills = "".join(f"<span class='cc-step'>{html.escape(s)}</span>" for s in steps_trace)
        st.markdown(f"<div class='cc-trace'>{pills}</div>", unsafe_allow_html=True)
        st.caption(f"LLM calls: {tip.steps} · extra searches: {tip.searches or 'none'} · "
                   f"best cited passage similarity: {tip.best_score:.2f} · status: {tip.status}")
        for w in tip.warnings:
            st.warning(w)
        st.code(tip.raw or "(no model output)", language="text")


OUTCOMES = {"Worked": "worked", "Partly worked": "partly", "Did not work": "failed", "Did not try it": "skipped"}


def followup_form(row, prefix: str) -> None:
    with st.form(f"{prefix}_{row['id']}"):
        choice = st.radio("How did it go?", list(OUTCOMES), horizontal=True, key=f"{prefix}_c_{row['id']}")
        note = st.text_input("Notes (optional)", key=f"{prefix}_n_{row['id']}")
        if st.form_submit_button("Save"):
            mem.set_outcome(row["id"], OUTCOMES[choice], note)
            if OUTCOMES[choice] == "failed":
                st.session_state.flash = config.ESCALATION_TEXT
            st.rerun()


# ---------------- hero header ----------------
stats = store.stats()
crop_icon = CROP_ICONS.get(crop, "🌱")
place_pill = loc["label"] if (wx_mode == "Live Open-Meteo" and loc) else wx_mode.split(" (")[0]
st.markdown(
    f"""<div class="cc-hero">
      <h1>🌾 Crop Coach</h1>
      <p>Clear daily farm decisions from a verified agronomy guide and local weather — with source citations, voice support, and expert escalation.</p>
      <div class="cc-pills">
        <span class="cc-pill">{crop_icon} {html.escape(crop.title())}</span>
        <span class="cc-pill">📍 {html.escape(place_pill)}</span>
        <span class="cc-pill">🌐 {html.escape(language)}</span>
        <span class="cc-pill">📚 {stats['chunks']} guide passages</span>
      </div>
    </div>""",
    unsafe_allow_html=True,
)

flash = st.session_state.pop("flash", None)
if flash:
    st.markdown(f"<div class='cc-escalate'><b>Sorry that did not work.</b><br>{html.escape(flash)}</div>", unsafe_allow_html=True)

banner_slot = st.container()

if store.count() == 0:
    st.warning(f"No guide is indexed yet. Put a PDF in {config.GUIDE_DIR} or upload one in the sidebar.")
    st.stop()

tab_tip, tab_ask, tab_hist, tab_audit = st.tabs([
    "☀️ Today's tip", "💬 Ask a question", "📒 History", "🛡️ Accuracy & Audit",
])

# ---------------- tab 1: daily tip + 72h planner + disease radar ----------------
with tab_tip:
    wx_bundle = None
    try:
        wx_bundle = load_weather_bundle()
        raw_wx, summary_wx, wtext_wx = wx_bundle
        show_weather(summary_wx)
        render_disease_radar(summary_wx, crop)
        render_spray_timeline(raw_wx)
    except wx.WeatherError as e:
        st.warning(f"Weather unavailable: {e}")

    TOPIC_MAP = {
        "🧴 Spraying": f"Should I spray my {crop} crop today? What spraying precautions apply given the weather?",
        "💧 Irrigation": f"Should I irrigate my {crop} crop today or wait?",
        "📋 Full Day Plan": f"What are the most important things to do for my {crop} crop today?",
    }
    topic_label = st.radio("What do you need help with today?", list(TOPIC_MAP), horizontal=True, key="topic")
    c1, c2 = st.columns(2)
    stage = c1.selectbox("Crop stage (optional)", ["Not sure", "Just sown or seedling", "Tillering or growing leaves",
                                                    "Flowering", "Grain filling", "Close to harvest"], key="stage")
    note = c2.text_input("Anything else happening in your field? (optional)", key="tip_note")
    if st.button("🌾 Get Today's Advice", type="primary", key="tip_go"):
        if not wx_bundle:
            st.error("Weather is required for Today's tip. Pick a valid place or switch Weather source in the sidebar.")
        else:
            raw_wx, summary_wx, wtext_wx = wx_bundle
            q = TOPIC_MAP[topic_label]
            if stage != "Not sure":
                q += f" The crop stage is: {stage}."
            note_en = note
            if note and (language != "English" or not note.isascii()):
                try:
                    note_en = llm.translate_to_english(note)
                except llm.LLMUnavailable:
                    note_en = note
            with st.spinner("Reading the guide, checking forecast, and verifying numbers..."):
                tip = agent.run_agent(q, crop, store, weather_text=wtext_wx, place=summary_wx["place"], mode="tip", note=note_en)
            st.session_state.just_saved = mem.save(tip)
            clarity = verify.readability_stats(f"{tip.action} {tip.why}")
            display_tip = translate_tip_for_display(tip, language)
            st.session_state.last_tip = {"tip": display_tip, "clarity": clarity, "lang": language}
    lt = st.session_state.get("last_tip")
    if lt:
        render_tip(lt["tip"], clarity=lt.get("clarity"), lang_name=lt.get("lang", "English"), key_prefix="tip")

# ---------------- tab 2: ask (quick taps + Groq Whisper voice + verified translation) ----------------
with tab_ask:
    st.session_state.setdefault("ask_q", "")
    st.caption(f"Quick questions for {crop.title()} (tap to fill):")
    qc = st.columns(3)
    quick_items = [
        ("💧 Irrigation schedule", f"How often should I irrigate my {crop} crop and when should I stop before harvest?"),
        ("🧴 Safe to spray today?", f"Should I spray my {crop} crop today given the weather forecast?"),
        ("🐛 Leaf spots or pests", f"What common pests or leaf diseases affect {crop} and when should I call an extension officer?"),
    ]
    for col, (btn_label, btn_q) in zip(qc, quick_items):
        if col.button(btn_label, width="stretch", key=f"qq_{btn_label}"):
            st.session_state.ask_q = btn_q
            st.session_state.pop("last_voice_text", None)

    audio_val = st.audio_input("🎙️ Speak your question (any language — powered by Groq Whisper)", key="voice_q")
    with st.expander("📁 Mic not working? Upload a voice clip (.wav / .mp3 / .m4a / .ogg)"):
        st.caption("Tip: For live mic recording, open http://localhost:8501 in Chrome or Edge and allow microphone access.")
        up_audio = st.file_uploader("Upload voice recording", type=["wav", "mp3", "m4a", "ogg", "webm"], key="voice_upload")

    voice_src = audio_val if audio_val is not None else up_audio
    if voice_src is not None:
        audio_bytes = voice_src.getvalue()
        if audio_bytes:
            audio_hash = hashlib.md5(audio_bytes).hexdigest()
            if st.session_state.get("last_audio_hash") != audio_hash:
                raw_name = getattr(voice_src, "name", "") or "question.wav"
                fname = raw_name if "." in raw_name else "question.wav"
                with st.spinner("Transcribing voice with Groq Whisper..."):
                    try:
                        transcript = llm.transcribe_audio(audio_bytes, fname)
                        st.session_state.last_audio_hash = audio_hash
                        if transcript:
                            st.session_state.ask_q = transcript
                            st.session_state.last_voice_text = transcript
                            st.rerun()
                        else:
                            st.warning("No speech detected in the recording. Please try speaking closer to the mic.")
                    except llm.LLMUnavailable as e:
                        st.warning(f"Voice transcription unavailable: {e}")

    if st.session_state.get("last_voice_text"):
        st.success(f"🎙️ Heard: {st.session_state['last_voice_text']}")

    with st.form("ask_form"):
        q = st.text_area("Your question", key="ask_q", height=100,
                         placeholder=f"For example: My {crop} leaves have yellow spots. What should I do?")
        use_wx = st.checkbox("Include today's weather", value=True, key="ask_wx")
        submitted = st.form_submit_button("Ask Crop Coach", type="primary")
    if submitted and q.strip():
        q_raw = q.strip()
        q_en = q_raw
        if language != "English" or not q_raw.isascii():
            try:
                q_en = llm.translate_to_english(q_raw)
            except llm.LLMUnavailable:
                q_en = q_raw
        active_crop = crop
        detected_crop = ingest_lib.detect_crop("", q_en)
        if detected_crop != config.GENERAL and detected_crop != crop:
            active_crop = detected_crop
            st.info(f"🔎 Detected **{active_crop.title()}** in your question — searching the **{active_crop.title()}** guide.")
        past = mem.similar_solution(q_en, active_crop)
        if past:
            st.info(f"You asked something similar on {past['created_at'][:10]} and said it **worked**: {past['action']}")
        wtext, place = None, ""
        if use_wx:
            try:
                _, s, wtext = load_weather_bundle()
                place = s["place"]
            except wx.WeatherError as e:
                st.warning(f"Continuing without weather: {e}")
        with st.spinner("Searching the guide and verifying facts..."):
            tip = agent.run_agent(q_en, active_crop, store, weather_text=wtext, place=place, mode="ask")
        st.session_state.just_saved = mem.save(tip)
        clarity = verify.readability_stats(f"{tip.action} {tip.why}")
        display_tip = translate_tip_for_display(tip, language)
        st.session_state.last_ask = {"tip": display_tip, "clarity": clarity, "lang": language}
    la = st.session_state.get("last_ask")
    if la:
        render_tip(la["tip"], clarity=la.get("clarity"), lang_name=la.get("lang", "English"), key_prefix="ask")

# ---------------- tab 3: history ----------------
with tab_hist:
    rows = mem.recent(50)
    if not rows:
        st.info("Nothing yet. Your past questions and how they went will appear here.")
    for r in rows:
        status = {"worked": "✅ worked", "partly": "🟡 partly", "failed": "❌ did not work", "skipped": "⏭ not tried"}.get(r["outcome"], "⏳ no follow-up yet")
        with st.expander(f"{r['created_at'][:16].replace('T', ' ')} · {CROP_ICONS.get(r['crop'], '🌱')} {r['crop']} · {r['question'][:70]} · {status}"):
            st.write(r["action"])
            if r["why"]:
                st.caption(r["why"])
            st.caption(f"Confidence: {r['confidence']} · status: {r['status']} · place: {r['place'] or '-'}")
            if r["outcome_note"]:
                st.caption(f"Your note: {r['outcome_note']}")
            if r["outcome"] is None and r["status"] == "ok":
                followup_form(r, "hist")

# ---------------- tab 4: accuracy, clarity & guardrail audit ----------------
with tab_audit:
    st.subheader("🛡️ Factual Accuracy, Clarity & Guardrail Audit")
    st.caption("Measures Crop Coach directly against the hackathon rubric: factual accuracy, safe refusal, citations, and plain-language clarity.")
    res_path = config.ROOT / "tests" / "golden_results.json"
    gold_path = config.ROOT / "tests" / "golden.json"
    if res_path.exists():
        results = json.loads(res_path.read_text(encoding="utf-8"))
        golden_meta = {}
        if gold_path.exists():
            for g in json.loads(gold_path.read_text(encoding="utf-8")):
                golden_meta[g["q"]] = bool(g.get("expect_refusal"))
        total = len(results)
        passed = sum(1 for r in results if r.get("pass"))
        refusals = [r for r in results if golden_meta.get(r["q"], False)]
        ref_pass = sum(1 for r in refusals if r.get("pass"))
        answerable = [r for r in results if not golden_meta.get(r["q"], False)]
        cited_ok = sum(1 for r in answerable if r.get("citations"))
        grades = [verify.readability_stats(r.get("answer", ""))["grade"] for r in answerable if r.get("answer")]
        avg_grade = round(sum(grades) / len(grades), 1) if grades else 0.0

        m = st.columns(4)
        m[0].metric("Golden Benchmark", f"{passed}/{total}", f"{round(100 * passed / max(1, total))}% pass")
        m[1].metric("Refusal Accuracy", f"{ref_pass}/{len(refusals)}" if refusals else "-", "Out-of-scope blocked")
        m[2].metric("Citation Coverage", f"{cited_ok}/{len(answerable)}" if answerable else "-", "Grounded in [G#]")
        m[3].metric("Avg Clarity Grade", f"Grade {avg_grade}", "Plain language target <= 8")

        table_rows = []
        for r in results:
            st_read = verify.readability_stats(r.get("answer", ""))
            table_rows.append({
                "Result": "PASS" if r.get("pass") else "FAIL",
                "Question": r["q"],
                "Status": r.get("status", ""),
                "Citations": ", ".join(r.get("citations", [])) or "refused",
                "Clarity": f"{st_read['label']} (G{st_read['grade']})" if r.get("status") == "ok" else "-",
            })
        st.dataframe(table_rows, width="stretch", hide_index=True)
    else:
        st.info("Run `python tests/run_golden.py` to generate golden benchmark results.")

    st.divider()
    st.subheader("🧪 Live Hallucination Guardrail Simulator")
    st.caption("Test `verify.py` live: try introducing a wrong number (like `40 km/h`) or fake citation (`[G9]`) to see the pre-display verifier catch it.")
    g1, g2 = st.columns(2)
    sim_ev = g1.text_area("Source Guide Passage [G1]", value="Avoid spraying when wind speed is above 15 km/h.", height=90, key="audit_ev")
    sim_draft = g2.text_area("Simulated LLM Answer", value="Do not spray when wind speed is above 40 km/h [G1].", height=90, key="audit_draft")
    if st.button("Run Fact Verifier", type="primary", key="audit_run"):
        chk = verify.check(sim_draft, {"G1": sim_ev})
        if chk.unsupported or chk.invalid or not chk.guide_citations or chk.uncited:
            if chk.unsupported:
                st.error(f"🚫 BLOCKED — Invented/unsupported number(s): {chk.unsupported}")
            if chk.invalid:
                st.error(f"🚫 BLOCKED — Non-existent citation tag(s): {chk.invalid}")
            if not chk.guide_citations:
                st.warning("⚠️ Missing guide citation ([G1]) — repair triggered.")
            if chk.uncited:
                st.warning(f"⚠️ Uncited sentence(s): {chk.uncited}")
        else:
            st.success("✅ VERIFIED — Every citation exists and every number matches the source evidence!")

# ---------------- follow-up banner ----------------
with banner_slot:
    pending = mem.pending(exclude_id=st.session_state.get("just_saved"))
    if pending:
        with st.container(border=True):
            st.markdown(f"**Earlier advice - how did it go?** ({pending['created_at'][:10]}, {pending['crop']})")
            st.caption(f"Question: {pending['question']}")
            st.write(pending["action"])
            followup_form(pending, "banner")
