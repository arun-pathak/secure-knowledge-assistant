"""Markdown document parsing."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

_FRONT_MATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_SLUG = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    doc_id: str
    title: str
    team: str
    version: str
    effective_date: date | None
    status: str
    searchable: bool
    source_path: str


@dataclass(frozen=True, slots=True)
class SectionChunk:
    section_id: str
    section_title: str
    content: str


def _slugify(text: str) -> str:
    s = _SLUG.sub("-", text.lower()).strip("-")
    return s or "section"


def parse_front_matter(text: str) -> tuple[dict, str]:
    match = _FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta = yaml.safe_load(match.group(1)) or {}
    body = text[match.end() :]
    return meta, body


def document_from_meta(meta: dict, path: Path) -> ParsedDocument:
    status = str(meta.get("status", "current"))
    searchable = status.lower() == "current"
    ed = meta.get("date")
    effective: date | None = None
    if ed:
        if isinstance(ed, date):
            effective = ed
        else:
            effective = date.fromisoformat(str(ed)[:10])
    return ParsedDocument(
        doc_id=str(meta["doc_id"]),
        title=str(meta.get("title", path.stem)),
        team=str(meta["team"]),
        version=str(meta.get("version", "1.0")),
        effective_date=effective,
        status=status,
        searchable=searchable,
        source_path=str(path),
    )


def chunk_markdown(body: str, *, handbook_subsections: bool) -> list[SectionChunk]:
    if not handbook_subsections:
        return _chunk_by_heading(body, level=2, id_prefix=None)

    h2_title: str | None = None
    h2_slug: str | None = None
    chunks: list[SectionChunk] = []
    current_title: str | None = None
    current_id: str | None = None
    buf: list[str] = []

    def flush() -> None:
        nonlocal buf
        if current_title and buf:
            content = "\n".join(buf).strip()
            if content:
                chunks.append(
                    SectionChunk(
                        section_id=current_id or _slugify(current_title),
                        section_title=current_title,
                        content=content,
                    )
                )
        buf = []

    for line in body.splitlines():
        if line.startswith("## ") and not line.startswith("###"):
            flush()
            h2_title = line[3:].strip()
            h2_slug = _slugify(h2_title)
            current_title = h2_title
            current_id = h2_slug
            buf = [line]
            continue
        if line.startswith("### "):
            flush()
            sub_title = line[4:].strip()
            current_title = sub_title
            current_id = f"{h2_slug}-{_slugify(sub_title)}" if h2_slug else _slugify(sub_title)
            buf = [line]
            continue
        if current_title:
            buf.append(line)

    flush()
    if not chunks and body.strip():
        chunks.append(SectionChunk(section_id="document", section_title="Document", content=body.strip()))
    return chunks


def _chunk_by_heading(body: str, level: int, id_prefix: str | None) -> list[SectionChunk]:
    prefix = "#" * level + " "
    chunks: list[SectionChunk] = []
    title: str | None = None
    buf: list[str] = []

    def flush() -> None:
        if title and buf:
            content = "\n".join(buf).strip()
            if content:
                sid = f"{id_prefix}-{_slugify(title)}" if id_prefix else _slugify(title)
                chunks.append(SectionChunk(section_id=sid, section_title=title, content=content))

    for line in body.splitlines():
        if line.startswith(prefix) and not line.startswith(prefix + "#"):
            flush()
            title = line[len(prefix) :].strip()
            buf = [line]
            continue
        if title:
            buf.append(line)
    flush()
    return chunks


def load_markdown_file(path: Path, *, handbook_subsections: bool) -> tuple[ParsedDocument, list[SectionChunk]]:
    text = path.read_text(encoding="utf-8")
    meta, body = parse_front_matter(text)
    doc = document_from_meta(meta, path)
    use_sub = handbook_subsections and doc.doc_id == "all-employee-handbook"
    chunks = chunk_markdown(body, handbook_subsections=use_sub)
    return doc, chunks