"""Bounded LangGraph workflow for /ask."""

from __future__ import annotations

import re
from contextvars import ContextVar
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.identity import CallerIdentity
from app.core.constants import (
    ABSTENTION_MESSAGE,
    MAX_QUERY_REWRITES,
    MAX_RETRIEVAL_ATTEMPTS,
)
from app.retrieval.hybrid import hybrid_search
from app.services.evidence_rank import rerank_evidence
from app.retrieval.schemas import EvidenceChunk
from app.services.citations import validate_citations
from app.services.llm import generate_grounded_answer
from app.services.relevance import evidence_supports_question

_session_ctx: ContextVar[AsyncSession | None] = ContextVar("aska_session", default=None)
_identity_ctx: ContextVar[CallerIdentity | None] = ContextVar("aska_identity", default=None)


class AskState(TypedDict, total=False):
    question: str
    query: str
    retrieval_attempts: int
    rewrites_used: int
    evidence: list[EvidenceChunk]
    sufficient: bool
    answer: str
    citations: list[dict[str, str]]
    node_count: int


def _session() -> AsyncSession:
    session = _session_ctx.get()
    if session is None:
        raise RuntimeError("Database session not available in ask workflow")
    return session


def _identity() -> CallerIdentity:
    identity = _identity_ctx.get()
    if identity is None:
        raise RuntimeError("Caller identity not available in ask workflow")
    return identity


async def _inc(state: AskState) -> AskState:
    state["node_count"] = state.get("node_count", 0) + 1
    return state


async def retrieve_node(state: AskState) -> AskState:
    state = await _inc(state)
    query = state.get("query") or state["question"]
    raw = await hybrid_search(_session(), _identity(), query, limit=12)
    state["evidence"] = rerank_evidence(state["question"], raw)
    state["retrieval_attempts"] = state.get("retrieval_attempts", 0) + 1
    return state


async def sufficiency_node(state: AskState) -> AskState:
    state = await _inc(state)
    evidence = state.get("evidence") or []
    state["sufficient"] = evidence_supports_question(state["question"], evidence)
    return state


async def rewrite_node(state: AskState) -> AskState:
    state = await _inc(state)
    if state.get("rewrites_used", 0) >= MAX_QUERY_REWRITES:
        return state
    q = state["question"]
    if len(q.split()) > 10:
        state["query"] = q
    else:
        terms = re.findall(r"[A-Za-z0-9]+", q)
        kept = [t for t in terms if len(t) > 2][:12]
        state["query"] = " ".join(kept) if kept else q
    state["rewrites_used"] = state.get("rewrites_used", 0) + 1
    return state


def route_after_sufficiency(state: AskState) -> str:
    if state.get("sufficient"):
        return "generate"
    if (
        state.get("retrieval_attempts", 0) < MAX_RETRIEVAL_ATTEMPTS
        and state.get("rewrites_used", 0) < MAX_QUERY_REWRITES
    ):
        return "rewrite"
    return "end_abstain"


async def generate_node(state: AskState) -> AskState:
    state = await _inc(state)
    evidence = state.get("evidence") or []
    generated = await generate_grounded_answer(state["question"], evidence)
    answer, citations = validate_citations(
        generated.answer, generated.citations, evidence
    )
    if (
        re.search(r"\b(how many|how much)\b", state["question"].lower())
        and answer != ABSTENTION_MESSAGE
        and not re.search(r"\d", answer)
    ):
        answer, citations = ABSTENTION_MESSAGE, []
    state["answer"] = answer
    state["citations"] = citations
    return state


async def abstain_node(state: AskState) -> AskState:
    state = await _inc(state)
    state["answer"] = ABSTENTION_MESSAGE
    state["citations"] = []
    return state


_compiled_graph = None


def build_ask_graph() -> Any:
    graph = StateGraph(AskState)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("sufficiency", sufficiency_node)
    graph.add_node("rewrite", rewrite_node)
    graph.add_node("generate", generate_node)
    graph.add_node("abstain", abstain_node)

    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "sufficiency")
    graph.add_conditional_edges(
        "sufficiency",
        route_after_sufficiency,
        {"rewrite": "rewrite", "generate": "generate", "end_abstain": "abstain"},
    )
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("generate", END)
    graph.add_edge("abstain", END)
    return graph.compile()


def _get_compiled_graph() -> Any:
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_ask_graph()
    return _compiled_graph


async def run_ask_workflow(
    session: AsyncSession,
    identity: CallerIdentity,
    question: str,
) -> dict[str, Any]:
    session_token = _session_ctx.set(session)
    identity_token = _identity_ctx.set(identity)
    try:
        compiled = _get_compiled_graph()
        initial: AskState = {
            "question": question.strip(),
            "retrieval_attempts": 0,
            "rewrites_used": 0,
            "node_count": 0,
        }
        final = await compiled.ainvoke(initial)
        return {
            "answer": final.get("answer", ABSTENTION_MESSAGE),
            "citations": final.get("citations") or [],
        }
    finally:
        _session_ctx.reset(session_token)
        _identity_ctx.reset(identity_token)