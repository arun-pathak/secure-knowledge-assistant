from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=4000,
        description="Employee question. Must not include team/role overrides.",
        examples=["What are the office hours?"],
    )


class Citation(BaseModel):
    document: str = Field(description="Authorized document title from evidence.")
    section: str = Field(description="Section heading cited in the answer.")


class AskResponse(BaseModel):
    answer: str = Field(description="Grounded answer or standard abstention message.")
    citations: list[Citation] = Field(
        default_factory=list,
        description="Document and section references supporting the answer.",
    )


class SourceItem(BaseModel):
    doc_id: str = Field(description="Stable document identifier.")
    title: str
    team: str = Field(description="Access tag: hr, finance, or all.")
    version: str


class SearchResult(BaseModel):
    doc_id: str
    document_title: str
    section_id: str
    section_title: str
    excerpt: str
    score: float = Field(description="Hybrid retrieval fusion score.")


class HealthResponse(BaseModel):
    status: str = Field(description="ok | starting | error")