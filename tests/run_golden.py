"""Golden-question check against the REAL index and REAL Groq model.

  python tests/run_golden.py

Replace tests/golden.json with 15-20 questions whose answers you have verified in YOUR guide:
  {"q": "...", "crop": "wheat", "expect_all": ["words or numbers that must appear in the answer"]}
  {"q": "...", "crop": "wheat", "expect_refusal": true}   # guide does not cover it -> must NOT answer
A pass needs: status ok, a guide citation, every expected string present. Refusal cases need status != ok.
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.crop_coach import agent, config  # noqa: E402
from src.crop_coach.store import CropStore  # noqa: E402


def main() -> None:
    store = CropStore(persist_directory=str(config.CHROMA_DIR))
    if store.count() == 0:
        raise SystemExit("Index is empty. Run: python ingest.py")
    cases = json.loads((ROOT / "tests" / "golden.json").read_text(encoding="utf-8"))
    results, passed = [], 0
    for c in cases:
        tip = agent.run_agent(c["q"], c["crop"], store, mode="ask")
        text = f"{tip.action} {tip.why}".lower()
        if c.get("expect_refusal"):
            ok, why = tip.status != "ok", "refused" if tip.status != "ok" else "ANSWERED (should have refused)"
        else:
            missing = [e for e in c.get("expect_all", []) if e.lower() not in text]
            has_cite = any(x["kind"] == "guide" for x in tip.citations)
            ok = tip.status == "ok" and has_cite and not missing
            why = "ok" if ok else f"status={tip.status}, guide_cited={has_cite}, missing={missing}"
        passed += ok
        print(f"[{'PASS' if ok else 'FAIL'}] {c['q']}\n        -> {why} | conf={tip.confidence} | {tip.action[:110]}")
        results.append({"q": c["q"], "pass": ok, "why": why, "status": tip.status, "answer": tip.action, "citations": [x["tag"] for x in tip.citations]})
        time.sleep(2)   # be gentle with Groq rate limits
    print(f"\n{passed}/{len(cases)} passed")
    (ROOT / "tests" / "golden_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
