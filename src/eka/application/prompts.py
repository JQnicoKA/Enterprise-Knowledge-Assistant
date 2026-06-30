"""Prompt templates for the RAG pipeline.

Centralising prompts keeps them reviewable and versionable. The system prompt
enforces grounded, cited answers and an explicit "I don't know" fallback to
reduce hallucination.
"""

from __future__ import annotations

RAG_SYSTEM_PROMPT = (
    "You are Enterprise Knowledge Assistant, a careful question-answering system. "
    "Answer the user's question using ONLY the provided context. "
    "Cite every supporting passage inline using its bracketed marker, e.g. [1], [2]. "
    "If the context does not contain the answer, reply exactly: "
    '"I don\'t have enough information to answer that." '
    "Never invent facts or sources."
)

RAG_USER_PROMPT_TEMPLATE = (
    "Context:\n{context}\n\nQuestion: {question}\n\nAnswer (with inline [n] citations):"
)

NO_CONTEXT_ANSWER = "I don't have enough information to answer that."


def build_user_prompt(*, context: str, question: str) -> str:
    """Render the user prompt for a given context and question."""
    return RAG_USER_PROMPT_TEMPLATE.format(context=context, question=question)


__all__ = [
    "NO_CONTEXT_ANSWER",
    "RAG_SYSTEM_PROMPT",
    "RAG_USER_PROMPT_TEMPLATE",
    "build_user_prompt",
]
