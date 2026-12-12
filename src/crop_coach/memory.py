"""SQLite memory: every tip/answer, and how it went ("worked", "didn't work", ...)."""
import json
import re
import sqlite3
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import List, Optional

from . import config

_STOP = set("the a an of to in on is are my i for and or what how should do does can this that it with at be".split())


def _tokens(s: str) -> set:
    return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in _STOP and len(w) > 2}


class Memory:
    def __init__(self, path=None):
        self.path = str(path or config.DB_PATH)
        if self.path != ":memory:":
            import pathlib
            pathlib.Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._keep = sqlite3.connect(self.path) if self.path == ":memory:" else None
        with self._conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS queries(
                id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, crop TEXT, place TEXT, mode TEXT,
                question TEXT, action TEXT, why TEXT, confidence TEXT, escalate INTEGER, status TEXT,
                citations TEXT, outcome TEXT, outcome_note TEXT, outcome_at TEXT)""")

    def _conn(self):
        c = self._keep or sqlite3.connect(self.path)
        c.row_factory = sqlite3.Row
        return c

    def save(self, tip) -> int:
        d = asdict(tip) if is_dataclass(tip) else dict(tip)
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO queries(created_at,crop,place,mode,question,action,why,confidence,escalate,status,citations)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"), d["crop"], d.get("place", ""), d["mode"],
                 d["question"], d["action"], d.get("why", ""), d["confidence"], int(d["escalate"]), d["status"],
                 json.dumps([x["tag"] for x in d.get("citations", [])])))
            return cur.lastrowid

    def recent(self, limit: int = 50) -> List[sqlite3.Row]:
        with self._conn() as c:
            return c.execute("SELECT * FROM queries ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    def pending(self, exclude_id: Optional[int] = None) -> Optional[sqlite3.Row]:
        """Most recent answered-but-not-followed-up entry (asks 'how did it go?')."""
        with self._conn() as c:
            return c.execute(
                "SELECT * FROM queries WHERE outcome IS NULL AND status='ok' AND id != ? ORDER BY id DESC LIMIT 1",
                (exclude_id or -1,)).fetchone()

    def set_outcome(self, qid: int, outcome: str, note: str = "") -> None:
        with self._conn() as c:
            c.execute("UPDATE queries SET outcome=?, outcome_note=?, outcome_at=? WHERE id=?",
                      (outcome, note, datetime.now(timezone.utc).isoformat(timespec="seconds"), qid))

    def similar_solution(self, question: str, crop: str, threshold: float = 0.6) -> Optional[sqlite3.Row]:
        """A past answer for a similar question on the same crop that the farmer marked as 'worked'."""
        q = _tokens(question)
        if not q:
            return None
        best, best_s = None, 0.0
        with self._conn() as c:
            rows = c.execute("SELECT * FROM queries WHERE outcome='worked' AND crop=? AND status='ok'", (crop,)).fetchall()
        for r in rows:
            t = _tokens(r["question"])
            s = len(q & t) / len(q | t) if (q | t) else 0.0
            if s > best_s:
                best, best_s = r, s
        return best if best_s >= threshold else None
