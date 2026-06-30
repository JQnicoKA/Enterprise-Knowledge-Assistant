"""Offline, dependency-free LLM stub.

Not a real language model: it extracts the first context passage from the RAG
prompt and returns it as a grounded, ``[1]``-cited answer. This lets the entire
pipeline run end-to-end without any provider, key or network -- ideal for local
development, demos and CI.
"""

from __future__ import annotations

import re

from eka.application.prompts import NO_CONTEXT_ANSWER
from eka.domain.ports import LLM, LLMResponse
from eka.domain.value_objects import TokenUsage

# Capture the full first context block (which may itself span paragraphs),
# stopping at the next "[n] (source:" block or the trailing "Question:" section.
_FIRST_BLOCK = re.compile(
    r"\[1\]\s*\(source:[^)]*\)\n(.*?)(?=\n\n\[\d+\]\s*\(source:|\n\nQuestion:|\Z)",
    re.DOTALL,
)
_MODEL = "extractive"


class ExtractiveLLM(LLM):
    """Returns the most relevant context passage, cited as ``[1]``."""

    def __init__(self, *, max_sentences: int = 2) -> None:
        self._max_sentences = max_sentences

    async def generate(self, *, prompt: str, system: str | None = None) -> LLMResponse:
        match = _FIRST_BLOCK.search(prompt)
        if not match:
            return LLMResponse(text=NO_CONTEXT_ANSWER, model=_MODEL, usage=None)

        passage = " ".join(match.group(1).split())
        sentences = re.split(r"(?<=[.!?])\s+", passage)
        answer = " ".join(sentences[: self._max_sentences]).strip()
        text = f"{answer} [1]" if answer else NO_CONTEXT_ANSWER

        usage = TokenUsage(prompt_tokens=len(prompt.split()), completion_tokens=len(text.split()))
        return LLMResponse(text=text, model=_MODEL, usage=usage)


__all__ = ["ExtractiveLLM"]
