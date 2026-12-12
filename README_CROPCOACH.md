# Crop Coach

Plain-language daily farming tips from **one public agronomy guide + the Open-Meteo forecast**, with
citations, stated uncertainty, and an "ask an extension officer" escalation.

## Setup (once)
Unzip on top of your `participant-repo` (so `app.py` sits next to `run_rag.py`), then:
```powershell
python -m pip install -r requirements.txt
python -m pytest tests -q                      # offline logic tests, should all pass
```
Your existing `.env` (with `GROQ_API_KEY`) is reused. Your course files are untouched.

## Load the guide
1. Put the real guide PDF in `data/guide/` and **delete `SAMPLE_guide_placeholder.md`** (its numbers are fake).
2. Check the extraction first:  `python ingest.py data/guide/yourguide.pdf --preview`
   (look at the page numbers, sections, crop tags and chunk text. Garbled text = bad answers.)
3. Index it: `python ingest.py` (or upload the PDF in the app sidebar).
4. If your crops are not wheat/rice, edit `CROPS` in `src/crop_coach/config.py`.

## Run
```powershell
streamlit run app.py
```
Tick **Use sample weather** in the sidebar if the Wi-Fi is bad. Tabs: Today's tip / Ask a question / History.

## Measure accuracy (do this before the demo)
Edit `tests/golden.json` with 15-20 questions whose answers you verified in the guide, then
`python tests/run_golden.py`. Fix retrieval/prompts until it passes; tune `SCORE_LOW/MEDIUM` in config.

## How it works (60-second version)
1. **Ingest**: PDF -> pages -> sentence-aware ~1000-char chunks, each tagged with source, page, section, crop.
2. **Retrieve**: bge-small embeddings in ChromaDB, filtered to the chosen crop + general passages.
3. **Weather**: Open-Meteo hourly data; rain/wind/temperature windows (6/12/24 h) are computed in plain Python, not by the LLM.
4. **Agent loop**: automatic first search, then the LLM may `SEARCH` again, `ANSWER`, or say `INSUFFICIENT_CONTEXT` (max 3 calls).
5. **Verification before display**: every cited tag must exist, and every number in a sentence must appear in the evidence
   it cites (or the farmer's own question). One repair attempt; if it still fails the app **refuses** instead of guessing.
6. **Confidence** = model's rating, capped by retrieval similarity of the cited passages and by missing weather.
7. **Escalation** box shows if the model flags it, the farmer mentions a serious keyword, confidence is low, or no verified answer exists.
8. **Memory** (SQLite): stores each answer, asks "how did it go?", and re-surfaces a past solution marked "worked".
   Memory is shown to the farmer but deliberately NOT fed to the LLM, so it cannot pollute factual accuracy.

## Known limits (say these out loud, judges respect it)
- The number check catches invented numbers, not wrong *reasoning* with correct numbers. Golden questions cover that.
- Weather is a forecast; rain probability is a probability. The card says so.
- Page headers/footers repeated in a PDF can leak into chunks; check with `--preview`. Scanned PDFs are rejected (no OCR).
- Crop tags are keyword-based; mixed passages are tagged `general` and shown for every crop.
- Verify the helpline number in `config.ESCALATION_TEXT` before the demo.
- Not built: disease-image CNN (cannot be cited from the guide; high risk of confident wrong diagnoses).

## Files
`app.py` UI · `ingest.py` indexing CLI · `src/crop_coach/` = `ingest_lib` (PDF->chunks), `store` (Chroma+crop filter),
`weather`, `agent` (loop + parsing), `verify` (citation/number checks), `memory`, `llm` (Groq + retry), `config`.
