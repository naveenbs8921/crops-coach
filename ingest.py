"""Build the search index from guide files.

  python ingest.py                          # index everything in data/guide/
  python ingest.py data/guide/my_guide.pdf  # index one file
  python ingest.py my_guide.pdf --preview   # show chunks only, do not index (CHECK THIS FIRST)
  python ingest.py wheat_notes.pdf --crop wheat   # force the crop tag for a whole file
  python ingest.py --reset                  # wipe the index first
"""
import argparse
from pathlib import Path

from src.crop_coach import config, ingest_lib
from src.crop_coach.store import CropStore


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--crop", choices=list(config.CROPS), help="tag every chunk of the given file(s) with this crop")
    ap.add_argument("--preview", action="store_true", help="print chunks, do not index")
    ap.add_argument("--reset", action="store_true", help="wipe the index before indexing")
    args = ap.parse_args()

    files = [Path(f) for f in args.files] or sorted(
        p for p in config.GUIDE_DIR.glob("*") if p.suffix.lower() in (".pdf", ".md", ".txt"))
    if not files:
        raise SystemExit(f"No guide files found. Put a PDF in {config.GUIDE_DIR}")

    store = None if args.preview else CropStore(persist_directory=str(config.CHROMA_DIR))
    if store and args.reset:
        store.reset()
    for f in files:
        try:
            chunks = ingest_lib.build_chunks(f, forced_crop=args.crop)
        except Exception as e:  # noqa: BLE001
            print(f"[skip] {f.name}: {e}")
            continue
        print(f"\n{f.name}: {len(chunks)} chunks, by crop: {ingest_lib.summarize(chunks)}")
        if args.preview:
            for c in chunks[:8]:
                m = c["meta"]
                print(f"  - [{m['crop']}] p.{m['page']} | {m['section']} | {len(c['text'])} chars\n    {c['text'][:160]}...")
            print("  (preview only: nothing indexed)")
        else:
            store.add_chunks(chunks)
            print("  indexed.")
    if store:
        print("\nIndex now holds:", store.stats())


if __name__ == "__main__":
    main()
