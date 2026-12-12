"""Turn a guide (PDF / Markdown / text) into tagged chunks for the vector store.

Every chunk carries: source file, page, section heading, and crop tag.
Chunks are sentence-aware (never cut mid-sentence) and ~CHUNK_MAX_CHARS long.
"""
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

from . import config


class ScannedPdfError(ValueError):
    """The PDF has (almost) no extractable text, so it is probably a scan."""


@dataclass
class Block:
    page: int          # 0 for non-PDF files
    heading: str       # heading path, e.g. "Wheat > Irrigation"
    paras: List[str]


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])")


# ---------- crop tagging ----------
def _crop_counts(text: str) -> Dict[str, int]:
    return {
        crop: sum(len(re.findall(rf"\b{re.escape(k)}\b", text, re.I)) for k in kws)
        for crop, kws in config.CROPS.items()
    }


def detect_crop(heading: str, text: str) -> str:
    """Heading wins; otherwise the body; mixed or none -> 'general'."""
    in_heading = [c for c, n in _crop_counts(heading).items() if n]
    if len(in_heading) == 1:
        return in_heading[0]
    in_text = [c for c, n in _crop_counts(text).items() if n]
    return in_text[0] if len(in_text) == 1 else config.GENERAL


def _crop_from_filename(stem: str) -> Optional[str]:
    hits = [c for c, n in _crop_counts(re.sub(r"[_\-]+", " ", stem)).items() if n]
    return hits[0] if len(hits) == 1 else None


# ---------- readers ----------
def _md_blocks(text: str) -> List[Block]:
    blocks: List[Block] = []
    stack: List[tuple] = []
    paras: List[str] = []
    para: List[str] = []
    bullet = re.compile(r"^([-*\u2022]|\d+[.)])\s+")

    def close():
        nonlocal paras, para
        if para:
            paras.append(" ".join(para)); para = []
        if paras:
            blocks.append(Block(0, " > ".join(t for _, t in stack), paras)); paras = []

    for line in text.splitlines():
        s = line.strip()
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            close()
            level = len(m.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, m.group(2).strip()))
        elif not s:
            if para:
                paras.append(" ".join(para)); para = []
        elif bullet.match(s):
            if para:
                paras.append(" ".join(para)); para = []
            paras.append(bullet.sub("", s))
        else:
            para.append(s)
    close()
    return blocks


def _is_heading(line: str) -> bool:
    if not 4 <= len(line) <= 70 or line.endswith((".", ",", ";", ":")):
        return False
    words = line.split()
    if re.match(r"^\d+(\.\d+)*[.)]?\s+[A-Z]", line) and len(words) <= 9:
        return True
    return line.isupper() and len(words) <= 8


def _pdf_blocks(path: Path) -> List[Block]:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    blocks: List[Block] = []
    section, total = "", 0
    for page_no, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        total += len(raw.strip())
        raw = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", raw)  # fix hyphenated line breaks
        buf: List[str] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            if _is_heading(line):
                if buf:
                    blocks.append(Block(page_no, section, [" ".join(buf)])); buf = []
                section = line.title() if line.isupper() else line
            else:
                buf.append(line)
        if buf:
            blocks.append(Block(page_no, section, [" ".join(buf)]))
    if total < 200:
        raise ScannedPdfError(
            "This PDF has almost no selectable text (it looks like a scan). "
            "Use a text-based PDF or run OCR on it first."
        )
    return blocks


# ---------- chunking ----------
def _units(paras: List[str]) -> List[str]:
    out: List[str] = []
    for p in paras:
        out += [s.strip() for s in _SENT_SPLIT.split(p) if s.strip()]
    return out


def _hard_split(text: str, n: int) -> List[str]:
    pieces, cur = [], ""
    for w in text.split():
        if cur and len(cur) + len(w) + 1 > n:
            pieces.append(cur); cur = w
        else:
            cur = f"{cur} {w}".strip()
    return pieces + ([cur] if cur else [])


def _pack(units: List[str], max_chars: int) -> List[str]:
    out: List[str] = []
    cur: List[str] = []
    size = 0
    for u in units:
        for piece in ([u] if len(u) <= max_chars else _hard_split(u, max_chars)):
            if cur and size + len(piece) + 1 > max_chars:
                out.append(" ".join(cur))
                carry = cur[-1] if len(cur[-1]) <= max_chars // 3 else None  # 1-sentence overlap
                cur = [carry] if carry else []
                size = sum(len(x) + 1 for x in cur)
            cur.append(piece)
            size += len(piece) + 1
    if cur:
        out.append(" ".join(cur))
    return out


def build_chunks(path, forced_crop: Optional[str] = None, max_chars: Optional[int] = None) -> List[dict]:
    """Read one guide file and return chunk dicts: {id, text, embed_text, meta}."""
    path = Path(path)
    max_chars = max_chars or config.CHUNK_MAX_CHARS
    ext = path.suffix.lower()
    if ext == ".pdf":
        blocks = _pdf_blocks(path)
    elif ext in (".md", ".txt"):
        blocks = _md_blocks(path.read_text(encoding="utf-8", errors="ignore"))
    else:
        raise ValueError(f"Unsupported file type: {ext} (use .pdf, .md or .txt)")

    forced = forced_crop or _crop_from_filename(path.stem)
    chunks: List[dict] = []
    for block in blocks:
        for piece in _pack(_units(block.paras), max_chars):
            if len(piece) < 25:
                continue
            section = block.heading or "(no heading)"
            chunks.append({
                "id": f"{path.stem}-{len(chunks)}",
                "text": piece,
                "embed_text": f"{section}. {piece}",   # heading helps retrieval; not shown as evidence
                "meta": {
                    "source": path.stem,
                    "page": block.page,
                    "section": section[:120],
                    "crop": forced or detect_crop(block.heading, piece),
                },
            })
    if not chunks:
        raise ValueError("No text could be extracted from this file.")
    return chunks


def summarize(chunks: List[dict]) -> Dict[str, int]:
    return dict(Counter(c["meta"]["crop"] for c in chunks))
