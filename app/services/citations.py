"""Validate and repair citations against retrieved evidence."""

from __future__ import annotations

import re

from app.core.constants import ABSTENTION_MESSAGE
from app.retrieval.schemas import EvidenceChunk
from app.services.citation_format import canonical_citation, format_document_title, format_section_title
def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def _section_matches(cite_section: str, ev: EvidenceChunk) -> bool:
    cs = _norm(cite_section)
    es = _norm(ev.section_title)
    if cs == es or cs in es or es in cs:
        return True
    sub = re.match(r"^(\d+\.\d+)", cite_section.strip())
    if sub and sub.group(1) in ev.section_title:
        return True
    if _norm(format_section_title(ev)) == cs:
        return True
    return False


def _document_matches(cite_doc: str, ev: EvidenceChunk) -> bool:
    cd = _norm(cite_doc)
    targets = {
        _norm(ev.document_title),
        _norm(format_document_title(ev)),
    }
    return any(cd in t or t in cd for t in targets if t)


def validate_citations(
    answer: str,
    citations: list[dict[str, str]],
    evidence: list[EvidenceChunk],
) -> tuple[str, list[dict[str, str]]]:
    if answer.strip() == ABSTENTION_MESSAGE:
        return ABSTENTION_MESSAGE, []

    if answer.lstrip().startswith("#") or "### " in answer[:80]:
        return ABSTENTION_MESSAGE, []

    if not evidence:
        return ABSTENTION_MESSAGE, []

    valid: list[dict[str, str]] = []
    for c in citations:
        for ev in evidence:
            if _document_matches(c.get("document", ""), ev) and _section_matches(
                c.get("section", ""), ev
            ):
                valid.append(canonical_citation(ev))
                break
            if _section_matches(c.get("section", ""), ev):
                valid.append(canonical_citation(ev))
                break

    if not valid and answer.strip() != ABSTENTION_MESSAGE:
        best = evidence[0]
        repair = canonical_citation(best)
        if _answer_supported_by_chunk(answer, best):
            return answer, [repair]

    if not valid:
        return ABSTENTION_MESSAGE, []

    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, str]] = []
    for c in valid:
        key = (_norm(c["document"]), _norm(c["section"]))
        if key not in seen:
            seen.add(key)
            deduped.append(c)
    return answer, deduped


def _answer_supported_by_chunk(answer: str, ev: EvidenceChunk) -> bool:
    """Loose check that numeric answers appear in evidence (anti-hallucination)."""
    nums = re.findall(r"\d[\d,]*", answer)
    if not nums:
        return True
    body = ev.content
    return any(n.replace(",", "") in body.replace(",", "") for n in nums)