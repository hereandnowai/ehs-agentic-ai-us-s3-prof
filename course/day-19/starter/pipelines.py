"""Catch-up kit: the two RAG pipelines that compete today.

- classic_rag: retrieve the top 3 chunks, then answer (the Day 16 style)
- corrective_rag: retrieve, grade each chunk, rewrite the query once, fall back to the web (Day 18, compact)

Both return (answer, contexts) so RAGAS can score them the same way.
"""

from ddgs import DDGS
from pydantic import BaseModel

from build_index import get_index
from helix import chat_model

llm = chat_model(temperature=0)
retriever = get_index().as_retriever(similarity_top_k=3)


class Grade(BaseModel):
    relevant: bool


class Rewrite(BaseModel):
    query: str


grader = llm.with_structured_output(Grade).with_retry(stop_after_attempt=3)  # small models sometimes return empty JSON
rewriter = llm.with_structured_output(Rewrite).with_retry(stop_after_attempt=3)


def _retrieve(query: str) -> list[str]:
    return [n.get_content() for n in retriever.retrieve(query)]


def _answer(question: str, contexts: list[str]) -> str:
    context = "\n\n---\n\n".join(contexts)
    reply = llm.invoke(
        "Answer the question using ONLY the context. If the context is not enough, say so. "
        f"Keep it to 2 sentences.\n\nContext:\n{context}\n\nQuestion: {question}"
    )
    return reply.content


def classic_rag(question: str) -> tuple[str, list[str]]:
    contexts = _retrieve(question)
    return _answer(question, contexts), contexts


def corrective_rag(question: str) -> tuple[str, list[str]]:
    query = question
    for attempt in range(2):  # first search plus one rewrite
        docs = _retrieve(query)
        grades = grader.batch(
            [f"Question: {question}\n\nDocument:\n{d}\n\nDoes this document help answer the question?"
             for d in docs]
        )
        relevant = [d for d, g in zip(docs, grades) if g.relevant]
        if relevant:
            return _answer(question, relevant), relevant
        if attempt == 0:
            query = rewriter.invoke(
                f"Write a better search query for the question '{question}'. "
                f"The query '{query}' found nothing useful."
            ).query
    web = [f"{r['title']}: {r['body']}" for r in DDGS().text(question, max_results=3)]
    return _answer(question, web), web


PIPELINES = {"classic": classic_rag, "corrective": corrective_rag}
