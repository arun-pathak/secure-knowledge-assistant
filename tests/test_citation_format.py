"""Handbook citation labels."""

from datetime import date

from app.retrieval.schemas import EvidenceChunk
from app.services.citation_format import canonical_citation


def test_handbook_section_without_chapter_line() -> None:
    ev = EvidenceChunk(
        chunk_id="1",
        doc_id="all-employee-handbook",
        document_title="Employee Handbook",
        section_id="s",
        section_title="25.2 Abbreviations",
        content="CEO means Chief Executive Officer.",
        version="1.0",
        effective_date=date(2026, 1, 1),
        team="all",
        score=1.0,
    )
    cit = canonical_citation(ev)
    assert cit["section"] == "25.2 Abbreviations"