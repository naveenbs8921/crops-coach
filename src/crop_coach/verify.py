"""Fact/citation checks that run on every answer BEFORE the farmer sees it.

Checks per sentence: (1) cited tags exist, (2) every number in the sentence appears in the
evidence it cites (or any evidence if it cites nothing) or in the farmer's own question.
"""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Set, Tuple

CITE_RE = re.compile(r"\[(G\d+|WX)\]")
NUM_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)?")
_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
_SPLIT = re.compile(r"(?<=[.!?])\s+(?!\[)")   # don't split before a citation tag


def strip_cites(s: str) -> str:
    return CITE_RE.sub("", s)


def numbers_in(s: str) -> Set[float]:
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", strip_cites(s))
    return {float(x) for x in NUM_RE.findall(s)}


def evidence_numbers(text: str) -> Set[float]:
    spelled = re.sub(r"\b(" + "|".join(_WORDS) + r")\b", lambda m: _WORDS[m.group(1).lower()], text, flags=re.I)
    return numbers_in(text) | numbers_in(spelled)


def strip_invalid(text: str, valid: Set[str]) -> str:
    out = CITE_RE.sub(lambda m: m.group(0) if m.group(1) in valid else "", text)
    return re.sub(r"\s{2,}", " ", out).strip()


@dataclass
class Check:
    citations: List[str] = field(default_factory=list)            # valid tags, in order of first use
    invalid: List[str] = field(default_factory=list)              # tags the model made up
    unsupported: List[Tuple[str, List[float]]] = field(default_factory=list)
    uncited: List[str] = field(default_factory=list)              # sentences with no citation

    @property
    def guide_citations(self) -> List[str]:
        return [t for t in self.citations if t.startswith("G")]


def check(text: str, evidence: Dict[str, str], extra_allowed: str = "") -> Check:
    res = Check()
    extra = numbers_in(extra_allowed)
    cache = {t: evidence_numbers(v) for t, v in evidence.items()}
    for sent in (s.strip() for s in _SPLIT.split(text) if s.strip()):
        tags = CITE_RE.findall(sent)
        valid = [t for t in tags if t in evidence]
        res.invalid += [t for t in tags if t not in evidence and t not in res.invalid]
        for t in valid:
            if t not in res.citations:
                res.citations.append(t)
        if not valid:
            res.uncited.append(strip_cites(sent))
        nums = numbers_in(sent)
        if nums:
            pool = valid or list(evidence)
            allowed = set(extra).union(*[cache[t] for t in pool]) if pool else set(extra)
            missing = sorted(n for n in nums if n not in allowed)
            if missing:
                res.unsupported.append((strip_cites(sent), missing))
    return res


def _syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    groups = re.findall(r"[aeiouy]+", w)
    return max(1, len(groups))


def readability_stats(text: str) -> dict:
    """Compute plain-language clarity metrics (Flesch-Kincaid grade) on citation-stripped text."""
    clean = strip_cites(text or "").strip()
    if not clean:
        return {"grade": 1.0, "label": "Very Clear", "words": 0, "sentences": 0, "avg_words_per_sentence": 0.0}
    sents = [s for s in re.split(r"[.!?]+", clean) if re.search(r"[A-Za-z0-9]", s)]
    words = re.findall(r"[A-Za-z0-9]+", clean)
    n_sents = max(1, len(sents))
    n_words = max(1, len(words))
    n_syll = sum(_syllables(w) for w in words)
    avg_wps = n_words / n_sents
    grade = max(1.0, 0.39 * avg_wps + 11.8 * (n_syll / n_words) - 15.59)
    if grade <= 6.5:
        label = "Very Clear"
    elif grade <= 8.5:
        label = "Clear"
    elif grade <= 10.5:
        label = "Moderate"
    else:
        label = "Technical"
    return {
        "grade": round(grade, 1),
        "label": label,
        "words": len(words),
        "sentences": len(sents),
        "avg_words_per_sentence": round(avg_wps, 1),
    }
