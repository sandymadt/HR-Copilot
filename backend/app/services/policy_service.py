"""HR Policy RAG retrieval & management service."""

import math
import re
from collections import Counter
from typing import Optional

from sqlalchemy.orm import Session

from app.models.hr_policy import HRPolicy
from app.repositories.policy_repo import PolicyRepository
from app.schemas.ai import PolicyCreate, PolicyResponse, PolicySearchResult
from app.utils.exceptions import ConflictError, NotFoundError

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


def _slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "policy"


class PolicyService:
    """Implements TF-IDF/BM25-style local RAG retrieval over HR policies."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PolicyRepository(db)

    def list_policies(self, category: Optional[str] = None) -> list[HRPolicy]:
        return self.repo.list_active(category=category)

    def get_policy(self, policy_id: int) -> HRPolicy:
        policy = self.repo.get_by_id(policy_id)
        if not policy:
            raise NotFoundError("HRPolicy", policy_id)
        return policy

    def create_policy(self, payload: PolicyCreate, updated_by: str) -> HRPolicy:
        slug = _slugify(payload.title)
        if self.repo.get_by_slug(slug):
            raise ConflictError(f"Policy with slug '{slug}' already exists.")
        policy = HRPolicy(
            title=payload.title,
            slug=slug,
            category=payload.category,
            summary=payload.summary,
            content=payload.content,
            version=payload.version,
            is_active=True,
            updated_by=updated_by,
        )
        return self.repo.create(policy)

    def search_policies(self, query: str, top_k: int = 3) -> list[PolicySearchResult]:
        """Rank HR policies using lightweight TF-IDF cosine-like scoring."""
        policies = self.repo.list_active()
        if not policies or not query.strip():
            return []

        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        # Build document term frequencies
        docs_tokens: list[list[str]] = []
        df: Counter[str] = Counter()
        for policy in policies:
            combined = f"{policy.title} {policy.title} {policy.category} {policy.summary} {policy.content}"
            tokens = _tokenize(combined)
            docs_tokens.append(tokens)
            for tok in set(tokens):
                df[tok] += 1

        num_docs = len(policies)
        scored: list[tuple[float, HRPolicy]] = []
        for policy, tokens in zip(policies, docs_tokens):
            if not tokens:
                continue
            tf = Counter(tokens)
            doc_len = len(tokens)
            score = 0.0
            for q_tok in query_tokens:
                if q_tok in tf:
                    idf = math.log(1.0 + (num_docs / (1.0 + df[q_tok])))
                    score += (tf[q_tok] / doc_len) * idf * 10.0
            # Boost exact phrase match in title or summary
            q_lower = query.lower().strip()
            if q_lower in policy.title.lower():
                score += 2.5
            elif q_lower in policy.summary.lower():
                score += 1.2
            if score > 0:
                scored.append((round(score, 4), policy))

        scored.sort(key=lambda item: item[0], reverse=True)
        results: list[PolicySearchResult] = []
        for score, policy in scored[:top_k]:
            snippet = self._extract_snippet(policy.content, query_tokens)
            results.append(
                PolicySearchResult(
                    policy=PolicyResponse.model_validate(policy),
                    score=score,
                    snippet=snippet,
                )
            )
        return results

    @staticmethod
    def _extract_snippet(content: str, query_tokens: list[str], max_len: int = 240) -> str:
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", content) if s.strip()]
        if not sentences:
            return content[:max_len]
        best_sentence = max(
            sentences,
            key=lambda s: sum(1 for tok in query_tokens if tok in s.lower()),
        )
        return best_sentence[:max_len] + ("..." if len(best_sentence) > max_len else "")
