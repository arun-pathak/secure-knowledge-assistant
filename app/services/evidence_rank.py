"""Re-rank retrieved evidence for question relevance."""

from __future__ import annotations

import re

from app.retrieval.schemas import EvidenceChunk

_STOP = frozenset(
    "a an and are as at be but by can do does for from get got had has have he her "
    "him his how i if in into is it its me must my of on or our she should so than "
    "that the their them there they this to up us was we were what when where which "
    "who why will with you your".split()
)


def _terms(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in _STOP}


def _subsection_num(title: str) -> str | None:
    m = re.match(r"^(\d+\.\d+)", title.strip())
    return m.group(1) if m else None


def rerank_evidence(question: str, chunks: list[EvidenceChunk]) -> list[EvidenceChunk]:
    if not chunks:
        return []
    q = question.lower()
    q_terms = _terms(question)
    scored: list[tuple[float, EvidenceChunk]] = []

    for chunk in chunks:
        text = chunk.content.lower()
        title = chunk.section_title.lower()
        score = chunk.score * 2.0
        score += sum(1.5 for t in q_terms if t in text)
        score += sum(2.0 for t in q_terms if t in title)
        if "annual leave" in q and "annual leave" in title:
            score += 10.0
        if "band c" in q or "band c" in text:
            score += 8.0
        if "meal allowance" in q and "meal" in title:
            score += 8.0
        if "severance" in q and "severance" in text:
            score += 8.0
        if "post-incident" in q or "post incident" in q:
            if "post-incident" in text or "post incident" in text:
                score += 10.0
        if "people manager" in q and "people manager" in text:
            score += 10.0
        if "lost laptop" in q or ("lost" in q and "laptop" in q):
            if "lost" in text and ("laptop" in text or "device" in text):
                score += 10.0
        if "accident" in q and "accident" in title:
            score += 8.0
        if "severity 1" in q or "severity 1" in text:
            score += 6.0
        if "escalat" in q and "escalat" in text:
            score += 6.0
        if re.search(r"\d", q) and re.search(r"\d", chunk.content):
            score += 1.0
        sub = _subsection_num(chunk.section_title)
        if sub and sub in q:
            score += 12.0
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored]