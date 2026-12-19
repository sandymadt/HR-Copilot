"""Async PolicyService for ingestion, chunking, embedding, and cosine similarity RAG.

Mentor note:
We extract PDF text with `pypdf`, split into overlapping fixed-size character
windows, generate embeddings via the configured LLM provider (falling back to
deterministic local hashing embeddings when no OpenAI key is set in tests/dev),
and score chunks via cosine similarity. An empty knowledge base always returns
an empty list so the caller explicitly informs the user rather than hallucinating.
"""

import hashlib
import io
import math
import re
from typing import Optional
from uuid import UUID

from pypdf import PdfReader
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.hr_policy import HRPolicy, PolicyChunk
from app.repositories.policy_repo import PolicyRepository
from app.schemas.policy import PolicyAnswer, PolicyOut, PolicyResult
from app.security.audit import log_audit
from app.utils.exceptions import BusinessRuleError


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 100) -> list[str]:
    """Split text into fixed-size overlapping chunks."""
    clean = " ".join(text.split())
    if not clean:
        return []
    if chunk_size <= overlap:
        overlap = max(0, chunk_size // 4)
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = start + chunk_size
        chunks.append(clean[start:end])
        if end >= len(clean):
            break
        start = end - overlap
    return chunks


def _local_deterministic_embedding(text: str, dims: int = 64) -> list[float]:
    """Deterministic unit-norm bag-of-words hash embedding for offline/test environments."""
    vec = [0.0] * dims
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    if not tokens:
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        bucket = int.from_bytes(digest[:2], "big") % dims
        sign = 1.0 if (digest[2] & 1) == 0 else -1.0
        vec[bucket] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def extract_pdf_text(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using pypdf."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages).strip()


class PolicyService:
    """Manages HR policy documents and semantic/lexical RAG retrieval."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = PolicyRepository(db)
        self.settings = get_settings()

    async def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed texts using OpenAI when configured, else deterministic local embeddings."""
        if (
            self.settings.llm_provider == "openai"
            and self.settings.openai_api_key
            and texts
        ):
            try:
                from openai import AsyncOpenAI

                client = AsyncOpenAI(api_key=self.settings.openai_api_key)
                resp = await client.embeddings.create(
                    model=self.settings.openai_embedding_model,
                    input=texts,
                )
                return [item.embedding for item in resp.data]
            except Exception:
                pass
        return [_local_deterministic_embedding(t) for t in texts]

    async def list_policies(self) -> list[PolicyOut]:
        items = await self.repo.list_policies()
        return [PolicyOut.model_validate(p) for p in items]

    async def ingest_policy(
        self,
        *,
        title: str,
        category: str,
        raw_bytes: bytes,
        filename: str,
        actor_id: Optional[UUID] = None,
    ) -> PolicyOut:
        if filename.lower().endswith(".pdf"):
            text = extract_pdf_text(raw_bytes)
        else:
            text = raw_bytes.decode("utf-8", errors="ignore").strip()

        if not text:
            raise BusinessRuleError("Uploaded policy file contains no extractable text.")

        policy = HRPolicy(
            title=title.strip(),
            category=category.strip(),
            content=text,
            file_path=filename,
        )
        self.db.add(policy)
        await self.db.flush()

        chunks = chunk_text(
            text,
            chunk_size=self.settings.rag_chunk_size,
            overlap=self.settings.rag_chunk_overlap,
        )
        embeddings = await self._embed_texts(chunks)
        for idx, (chunk_str, emb) in enumerate(zip(chunks, embeddings)):
            self.db.add(
                PolicyChunk(
                    policy_id=policy.id,
                    chunk_index=idx,
                    text=chunk_str,
                    embedding=emb,
                )
            )

        await log_audit(
            self.db,
            actor_id=actor_id,
            action="policy.upload",
            entity_type="hr_policy",
            entity_id=str(policy.id),
            details={"title": policy.title, "chunks": len(chunks)},
        )
        await self.db.commit()
        await self.db.refresh(policy)
        return PolicyOut.model_validate(policy)

    async def search_policies(self, query: str, top_k: int = 3) -> list[PolicyResult]:
        chunks = await self.repo.list_all_chunks()
        if not chunks or not query.strip():
            return []

        q_emb = (await self._embed_texts([query]))[0]
        q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

        best_by_policy: dict[UUID, tuple[float, PolicyChunk]] = {}
        for ch in chunks:
            cos = _cosine_similarity(q_emb, ch.embedding or [])
            chunk_tokens = set(re.findall(r"[a-z0-9]+", ch.text.lower()))
            overlap_bonus = (len(q_tokens & chunk_tokens) / max(1, len(q_tokens))) * 0.5
            score = round(cos + overlap_bonus, 4)
            prev = best_by_policy.get(ch.policy_id)
            if prev is None or score > prev[0]:
                best_by_policy[ch.policy_id] = (score, ch)

        ranked = sorted(best_by_policy.values(), key=lambda x: x[0], reverse=True)
        results: list[PolicyResult] = []
        for score, ch in ranked[:top_k]:
            if score <= 0.0:
                continue
            results.append(
                PolicyResult(
                    policy_id=ch.policy_id,
                    title=ch.policy.title,
                    category=ch.policy.category,
                    snippet=ch.text[:280],
                    score=score,
                )
            )
        return results

    async def answer_policy_question(self, question: str, top_k: int = 3) -> PolicyAnswer:
        matches = await self.search_policies(query=question, top_k=top_k)
        if not matches:
            return PolicyAnswer(
                answer=(
                    "The requested policy information is not in the knowledge base or is currently "
                    "unavailable. Please upload the relevant HR policy document first."
                ),
                in_knowledge_base=False,
                sources=[],
            )
        cited = "; ".join(f"[{m.title}] {m.snippet}" for m in matches)
        return PolicyAnswer(
            answer=f"Based on the HR policy knowledge base: {cited}",
            in_knowledge_base=True,
            sources=matches,
        )
