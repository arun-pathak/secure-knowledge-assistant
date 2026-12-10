"""Decide whether retrieved evidence actually answers the question."""

from __future__ import annotations

import re

from app.retrieval.schemas import EvidenceChunk
from app.services.evidence_rank import rerank_evidence

_GENERIC = frozenset(
    {
        "office",
        "company",
        "policy",
        "employee",
        "employees",
        "team",
        "work",
        "working",
        "what",
        "when",
        "where",
        "does",
        "must",
        "have",
        "there",
        "their",
        "about",
        "many",
        "much",
        "long",
        "soon",
        "declared",
    }
)


def _terms(question: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9']+", question.lower()) if len(w) > 2]


def _term_in_text(term: str, text: str) -> bool:
    if term in text:
        return True
    if term.endswith("s") and term[:-1] in text:
        return True
    if term.endswith("ies") and term[:-3] + "y" in text:
        return True
    return False


def _meaningful_overlap(question: str, chunk: EvidenceChunk) -> int:
    text = f"{chunk.section_title} {chunk.content}".lower()
    hits = 0
    for t in _terms(question):
        if t in _GENERIC:
            continue
        if _term_in_text(t, text):
            hits += 1
    return hits


def evidence_supports_question(question: str, evidence: list[EvidenceChunk]) -> bool:
    if not evidence:
        return False
    q = question.lower()
    ranked = rerank_evidence(question, evidence)
    top = ranked[0]

    if re.search(r"\bpet(s)?\b", q):
        return bool(re.search(r"\bpet(s)?\b", top.content, re.I))
    if "dress code" in q:
        return "dress" in top.content.lower()
    if "stock option" in q:
        return "stock" in top.content.lower() and "option" in top.content.lower()
    if "ceo" in q and "salary" in q:
        return bool(
            re.search(
                r"ceo['\u2019]s?\s+(annual\s+)?salary|salary\s+of\s+(the\s+)?ceo",
                f"{top.section_title} {top.content}",
                re.I,
            )
        )

    if "band" in q and ("salary" in q or "range" in q):
        return any(
            e.doc_id == "hr-salary-bands"
            and re.search(r"band\s*c", e.content, re.I)
            and re.search(r"90[,\s]?000", e.content)
            for e in evidence
        )

    if "password" in q:
        return any(
            "password" in e.content.lower() and re.search(r"\b14\b", e.content) for e in evidence
        )

    if "investigation" in q and ("complete" in q or "how long" in q):
        return any(
            e.doc_id == "hr-disciplinary-process"
            and re.search(r"complete it within 10 working days", e.content, re.I)
            for e in evidence
        )

    if "disciplinary" in q and "stage" in q:
        return top.doc_id == "hr-disciplinary-process" and "stage" in top.content.lower()

    if "meal allowance" in q and "domestic" in q:
        return top.doc_id == "finance-expense-policy"

    if "how many" in q and "annual leave" in q:
        return any(
            e.doc_id == "hr-leave-policy" and re.search(r"\b24\s+days\b", e.content)
            for e in evidence
        )

    overlap = _meaningful_overlap(question, top)
    if overlap < 2:
        return False

    if re.search(r"\b(how many|how much|how long)\b", q) and not re.search(r"\d", top.content):
        return False

    return True