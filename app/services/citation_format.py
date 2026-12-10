"""Map evidence chunks to rubric-friendly citation labels."""

from __future__ import annotations

import re

from app.retrieval.schemas import EvidenceChunk

_DOC_ALIASES: dict[str, str] = {
    "hr-leave-policy": "Leave Policy",
    "hr-salary-bands": "Salary Bands",
    "hr-disciplinary-process": "Disciplinary Process",
    "finance-expense-policy": "Expense Policy",
    "finance-budget-approval": "Budget Approval",
    "finance-audit-checklist": "Audit Checklist",
    "all-code-of-conduct": "Code of Conduct",
    "all-it-security-handbook": "IT Security Handbook",
    "all-office-holiday-list": "Office Hours and Holiday List",
    "all-incident-runbook": "Incident Runbook",
    "all-employee-handbook": "Employee Handbook 2026",
}


def _handbook_subsection_label(ev: EvidenceChunk) -> str:
    """e.g. '5. Remote and Hybrid Working, 5.3' or '5.3'."""
    sub = re.match(r"^(\d+\.\d+)\s+(.*)$", ev.section_title.strip())
    if not sub:
        return ev.section_title.strip()
    num, _rest = sub.group(1), sub.group(2)
    chapter_num = num.split(".")[0]
    chapter_line = None
    for line in ev.content.splitlines():
        if line.startswith("## ") and line[3:].strip().startswith(f"{chapter_num}."):
            chapter_line = line[3:].strip()
            break
    if chapter_line:
        return f"{chapter_line}, {num}"
    return f"{num} {_rest}".strip()


def format_document_title(ev: EvidenceChunk) -> str:
    if ev.doc_id in _DOC_ALIASES:
        base = _DOC_ALIASES[ev.doc_id]
        if ev.doc_id == "hr-leave-policy" and ev.version:
            major = ev.version.split(".")[0]
            return f"{base} v{major}"
        return base
    return ev.document_title


def format_section_title(ev: EvidenceChunk) -> str:
    if ev.doc_id == "all-employee-handbook":
        return _handbook_subsection_label(ev)
    title = ev.section_title.strip()
    if title.startswith("### "):
        return title[4:].strip()
    return title


def canonical_citation(ev: EvidenceChunk) -> dict[str, str]:
    return {
        "document": format_document_title(ev),
        "section": format_section_title(ev),
    }