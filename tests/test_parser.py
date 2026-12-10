from pathlib import Path

from app.ingestion.parser import load_markdown_file

ROOT = Path(__file__).resolve().parents[1] / "sample_docs"


def test_superseded_leave_v1_not_searchable():
    doc, _ = load_markdown_file(ROOT / "hr_leave_policy_v1.md", handbook_subsections=True)
    assert doc.searchable is False


def test_current_leave_v2_searchable():
    doc, chunks = load_markdown_file(ROOT / "hr_leave_policy_v2.md", handbook_subsections=True)
    assert doc.searchable is True
    annual = [c for c in chunks if "annual" in c.section_id]
    assert annual
    assert "24 days" in annual[0].content


def test_handbook_subsection_chunking():
    _, chunks = load_markdown_file(ROOT / "employee_handbook.md", handbook_subsections=True)
    titles = {c.section_title for c in chunks}
    assert "5.3 Working from Another Location" in titles