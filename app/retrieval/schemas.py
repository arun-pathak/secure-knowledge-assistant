"""Retrieval result types."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class EvidenceChunk:
    chunk_id: str
    doc_id: str
    document_title: str
    section_id: str
    section_title: str
    content: str
    version: str
    effective_date: date | None
    team: str
    score: float