"""Relevance gating for abstention vs grounded answers."""

from app.retrieval.schemas import EvidenceChunk
from app.services.relevance import evidence_supports_question


def _chunk(**kwargs) -> EvidenceChunk:
    defaults = {
        "chunk_id": "1",
        "doc_id": "all-employee-handbook",
        "document_title": "Employee Handbook",
        "section_id": "s1",
        "section_title": "Office Guides",
        "content": "All offices are smoke-free.",
        "version": "1.0",
        "effective_date": "2026-01-01",
        "team": "all",
        "score": 1.0,
    }
    defaults.update(kwargs)
    return EvidenceChunk(**defaults)


def test_abstain_pets() -> None:
    assert not evidence_supports_question(
        "What is the company's policy on pets in the office?",
        [_chunk(content="Smoking is not allowed in the building.")],
    )


def test_abstain_general_annual_leave_without_hr_policy() -> None:
    assert not evidence_supports_question(
        "How many days of annual leave do employees get?",
        [_chunk(content="Annual leave may be discussed with your manager.")],
    )


def test_abstain_ceo_salary() -> None:
    assert not evidence_supports_question(
        "What is the CEO's salary?",
        [_chunk(section_title="25.2 Abbreviations", content="CEO means Chief Executive Officer.")],
    )


def test_support_hr_annual_leave_v2() -> None:
    assert evidence_supports_question(
        "How many days of annual leave do employees get?",
        [
            _chunk(
                doc_id="hr-leave-policy",
                document_title="Leave Policy",
                section_title="Annual Leave",
                content="Full-time employees receive 24 days of paid annual leave per calendar year.",
                team="hr",
                version="2.0",
            )
        ],
    )