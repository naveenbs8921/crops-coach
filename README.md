# 🌾 Crop Coach — Agentic RAG Farming Assistant

**Crop Coach** turns a public agronomy guide and real-time weather forecasts into **plain-language daily farming decisions** (spraying timing, irrigation, and crop protection) with **inline source citations, stated uncertainty, safety verification, and extension-officer escalation**.

Built for **PS #46 (CropCoach)**.

---

## ✨ Key Features

- **12 Supported Crops (Crop-Filtered RAG)**:
  - **Cereals**: Wheat, Rice
  - **Vegetables**: Tomato, Potato, Onion, Brinjal, Chilli, Okra
  - **Fruits**: Mango, Banana, Grapes, Citrus
  - Retrieval in ChromaDB (`BAAI/bge-small-en-v1.5`) is filtered strictly to the chosen crop + `general` passages so advice never mixes across crops.
- **Deterministic Weather Engine + 72-Hour Spraying Planner (`[WX]`)**:
  - Uses the free **Open-Meteo** API (geocoding + 72h hourly forecast), plus an **offline Sample Weather** mode and interactive **What-If Simulator** sliders.
  - All rain/wind/temperature windows (6h / 12h / 24h) and the **48-Hour Safe Spraying Timeline** are computed in plain Python—never by the LLM.
- **Proactive Weather-Disease Risk Radar**:
  - Cross-checks 24h forecast conditions against guide thresholds (e.g., Potato/Tomato Late Blight, Wheat Yellow Rust, Rice Leaf Blast, Grapes Downy Mildew, Banana Wind Snapping, Heat Stress, Waterlogging) to warn farmers before symptoms spread.
- **Iterative Agentic Loop + Pre-Display Fact Verifier**:
  - Up to 3 agent steps (`SEARCH`, `ANSWER`/`ACTION`, or `INSUFFICIENT_CONTEXT`).
  - Before any answer is shown, `verify.py` verifies that every `[G#]`/`[WX]` citation exists and **every number in every sentence** appears in the cited evidence (or the farmer's question). One repair pass is allowed; otherwise the app refuses safely instead of guessing.
- **Voice Input & Verified-First Multilingual Output**:
  - Speak questions in any language using **Groq Whisper** (`whisper-large-v3-turbo`).
  - Output in **English, Hindi, Punjabi, Telugu, or Tamil**: retrieval and fact-verification always run in English first, then only the verified answer is translated while preserving all numbers and citations.
  - Includes **🔊 Listen** (browser speech synthesis) and **📲 Share on WhatsApp** controls.
- **Calibrated Confidence, Expert Escalation & Outcome Memory**:
  - Confidence (`HIGH` / `MEDIUM` / `LOW`) is capped by retrieval similarity scores.
  - Automatically displays a **Talk to an expert** box (KVK / Kisan Call Centre `1800-180-1551`) on serious keywords, low confidence, or refusals.
  - SQLite memory tracks `"How did it go?"` outcomes and surfaces past solutions marked `"Worked"` without polluting the LLM prompt.
- **🛡️ Accuracy & Audit Tab**:
  - Displays live golden-benchmark metrics, Flesch-Kincaid clarity grades, and an interactive **Live Hallucination Guardrail Simulator** to watch `verify.py` catch invented numbers in real time.

---

## 📊 Verified Results

- **Offline Unit Tests (`pytest tests -q`)**: **17/17 passed**
- **Live Golden Benchmark (`tests/run_golden.py`)**: **16/16 passed** (`openai/gpt-oss-20b` via Groq)
  - **Refusal Accuracy**: **3/3** out-of-scope questions safely refused (market price, exact pesticide dosage/litre, subsidy amount)
  - **Citation Coverage**: **13/13** answerable questions cited `[G#]` passages
  - **Average Clarity**: **Grade 7.7** (Flesch-Kincaid)

---

## 🚀 Quick Start

### 1. Clone & create a virtual environment
```powershell
git clone https://github.com/naveenbs8921/crops-coach.git
cd crops-coach
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure your Groq API key
```powershell
copy .env.example .env
```
Edit `.env` and set your key:
```env
GROQ_API_KEY=your_actual_groq_api_key
```
*(Open-Meteo weather requires no API key.)*

### 3. Index the agronomy guide & run tests
```powershell
python ingest.py --reset
python -m pytest tests -q
```

### 4. Launch the web app
```powershell
streamlit run app.py
```
Open `http://localhost:8501` in your browser.

---

## 📁 Project Structure

```text
├── app.py                        # Streamlit UI (4 tabs, What-If sliders, Voice, Audit)
├── ingest.py                     # CLI to preview and index PDF/MD/TXT guides into ChromaDB
├── build_guide_pdf.py            # Reproducible script to build data/guide/agronomy_field_guide.pdf
├── data/guide/                   # Agronomy guide PDF(s)
├── src/crop_coach/
│   ├── agent.py                  # Iterative agent loop, prompt formatting, confidence capping
│   ├── config.py                 # Crops, thresholds, model selection, escalation text
│   ├── ingest_lib.py             # Sentence-aware chunking & crop metadata tagging
│   ├── llm.py                    # Groq LLM client, retry/backoff, Whisper & translation
│   ├── memory.py                 # SQLite query & outcome follow-up memory
│   ├── store.py                  # ChromaDB vector store with crop metadata filtering
│   ├── verify.py                 # Pre-display citation/number verifier & readability scorer
│   └── weather.py                # Open-Meteo client, 72h spray planner, disease radar, What-If
└── tests/
    ├── test_cropcoach_logic.py   # Offline unit tests (17 tests)
    ├── golden.json               # 16 verified benchmark questions (including 3 refusals)
    └── run_golden.py             # Live evaluation runner against Groq + ChromaDB
```

---

## ⚠️ Known Limits

- **Guide scope**: `data/guide/agronomy_field_guide.pdf` is a compiled reference guide created for this project; you can swap in any official text-based ICAR/PAU/FAO PDF via the sidebar or `python ingest.py --reset`.
- **Scanned PDFs**: Scanned image-only PDFs are rejected (no OCR).
- **Number verifier**: Catches invented numbers and bad citation tags, while golden-question evaluations cover reasoning accuracy.
- **No chemical dosage advice**: The guide intentionally omits pesticide mixing doses and escalates serious or spreading crop issues to local extension officers / KVK.
