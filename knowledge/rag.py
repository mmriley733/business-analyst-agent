"""
RAG Pipeline
Owner: Dev (Coder Agent)

Retrieval-Augmented Generation pipeline for knowledge-grounded responses.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .models import Document, SearchResult
from .vectordb import VectorStore
from .embeddings import EmbeddingProvider

logger = logging.getLogger(__name__)


class RetrievalStrategy(str, Enum):
    """Retrieval strategies."""
    SIMILARITY = "similarity"
    MMR = "mmr"  # Maximal Marginal Relevance
    HYBRID = "hybrid"  # Combine keyword and semantic search
    RERANK = "rerank"  # Retrieve then rerank


@dataclass
class RAGConfig:
    """Configuration for RAG pipeline."""
    # Retrieval settings
    top_k: int = 5
    similarity_threshold: float = 0.7
    retrieval_strategy: RetrievalStrategy = RetrievalStrategy.SIMILARITY

    # MMR settings
    mmr_lambda: float = 0.5  # Balance between relevance and diversity

    # Reranking settings
    rerank_top_k: int = 20  # Initial retrieval before reranking

    # Context settings
    max_context_tokens: int = 4000
    chunk_overlap_handling: str = "merge"  # merge, dedupe, or keep

    # Generation settings
    include_sources: bool = True
    source_citation_style: str = "inline"  # inline, footnote, or end

    # Advanced
    filter_metadata: Dict[str, Any] = field(default_factory=dict)
    collection: str = "default"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "top_k": self.top_k,
            "similarity_threshold": self.similarity_threshold,
            "retrieval_strategy": self.retrieval_strategy.value,
            "max_context_tokens": self.max_context_tokens,
            "include_sources": self.include_sources,
        }


@dataclass
class RetrievedContext:
    """Context retrieved from knowledge base."""
    chunks: List[SearchResult] = field(default_factory=list)
    total_tokens: int = 0
    query: str = ""
    retrieval_time_ms: float = 0.0

    def to_prompt_context(self) -> str:
        """Format chunks as context for prompt."""
        if not self.chunks:
            return ""

        context_parts = []
        for i, chunk in enumerate(self.chunks, 1):
            source = chunk.document_title or chunk.document_source or f"Source {i}"
            context_parts.append(f"[{i}] {source}:\n{chunk.content}")

        return "\n\n".join(context_parts)

    def get_sources(self) -> List[Dict[str, Any]]:
        """Get source information for citations."""
        sources = []
        for chunk in self.chunks:
            sources.append({
                "chunk_id": chunk.chunk_id,
                "document_id": chunk.document_id,
                "title": chunk.document_title,
                "source": chunk.document_source,
                "score": chunk.score,
            })
        return sources


@dataclass
class RAGResponse:
    """Response from RAG pipeline."""
    query: str = ""
    response: str = ""
    context: Optional[RetrievedContext] = None

    # Metadata
    model_used: str = ""
    total_latency_ms: float = 0.0
    retrieval_latency_ms: float = 0.0
    generation_latency_ms: float = 0.0

    # Sources
    sources: List[Dict[str, Any]] = field(default_factory=list)
    citations: List[str] = field(default_factory=list)

    # Quality metrics
    confidence_score: float = 0.0
    grounding_score: float = 0.0  # How well response is grounded in sources

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query,
            "response": self.response,
            "sources": self.sources,
            "model_used": self.model_used,
            "total_latency_ms": self.total_latency_ms,
            "confidence_score": self.confidence_score,
            "grounding_score": self.grounding_score,
        }


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline.

    Features:
    - Semantic search retrieval
    - Multiple retrieval strategies
    - Context assembly
    - Source citation
    """

    def __init__(
        self,
        vector_store: VectorStore,
        embedding_provider: EmbeddingProvider,
        config: RAGConfig = None,
    ):
        self.vector_store = vector_store
        self.embedding_provider = embedding_provider
        self.config = config or RAGConfig()

        self._document_store: Dict[str, Document] = {}
        self._stats = {
            "queries": 0,
            "retrievals": 0,
            "avg_chunks_retrieved": 0.0,
            "avg_retrieval_time_ms": 0.0,
        }

    def register_document(self, document: Document):
        """Register a document for source tracking."""
        self._document_store[document.id] = document

    async def retrieve(
        self,
        query: str,
        config: RAGConfig = None,
    ) -> RetrievedContext:
        """Retrieve relevant context for a query."""
        config = config or self.config
        start_time = datetime.utcnow()
        self._stats["retrievals"] += 1

        # Generate query embedding
        query_result = await self.embedding_provider.embed(query)
        query_embedding = query_result.embedding

        # Search based on strategy
        if config.retrieval_strategy == RetrievalStrategy.SIMILARITY:
            results = await self._similarity_search(
                query_embedding, config
            )
        elif config.retrieval_strategy == RetrievalStrategy.MMR:
            results = await self._mmr_search(
                query_embedding, config
            )
        elif config.retrieval_strategy == RetrievalStrategy.HYBRID:
            results = await self._hybrid_search(
                query, query_embedding, config
            )
        elif config.retrieval_strategy == RetrievalStrategy.RERANK:
            results = await self._rerank_search(
                query, query_embedding, config
            )
        else:
            results = await self._similarity_search(
                query_embedding, config
            )

        # Filter by threshold
        results = [
            r for r in results
            if r.score >= config.similarity_threshold
        ]

        # Enrich with document info
        for result in results:
            doc = self._document_store.get(result.document_id)
            if doc:
                result.document_title = doc.title
                result.document_source = doc.source_uri

        # Handle overlapping chunks
        if config.chunk_overlap_handling == "merge":
            results = self._merge_overlapping_chunks(results)
        elif config.chunk_overlap_handling == "dedupe":
            results = self._dedupe_chunks(results)

        # Estimate tokens
        total_tokens = sum(
            len(r.content.split()) * 1.3  # Rough token estimate
            for r in results
        )

        retrieval_time = (datetime.utcnow() - start_time).total_seconds() * 1000

        # Update stats
        self._stats["avg_chunks_retrieved"] = (
            (self._stats["avg_chunks_retrieved"] * (self._stats["retrievals"] - 1) + len(results))
            / self._stats["retrievals"]
        )
        self._stats["avg_retrieval_time_ms"] = (
            (self._stats["avg_retrieval_time_ms"] * (self._stats["retrievals"] - 1) + retrieval_time)
            / self._stats["retrievals"]
        )

        return RetrievedContext(
            chunks=results,
            total_tokens=int(total_tokens),
            query=query,
            retrieval_time_ms=retrieval_time,
        )

    async def _similarity_search(
        self,
        query_embedding: List[float],
        config: RAGConfig,
    ) -> List[SearchResult]:
        """Simple similarity search."""
        return await self.vector_store.search(
            query_embedding=query_embedding,
            collection=config.collection,
            top_k=config.top_k,
            filter=config.filter_metadata or None,
        )

    async def _mmr_search(
        self,
        query_embedding: List[float],
        config: RAGConfig,
    ) -> List[SearchResult]:
        """
        Maximal Marginal Relevance search.

        Balances relevance with diversity.
        """
        # Get more candidates than needed
        candidates = await self.vector_store.search(
            query_embedding=query_embedding,
            collection=config.collection,
            top_k=config.top_k * 3,
            filter=config.filter_metadata or None,
        )

        if not candidates:
            return []

        # MMR selection
        selected = []
        remaining = list(candidates)

        while len(selected) < config.top_k and remaining:
            best_score = -1
            best_idx = 0

            for i, candidate in enumerate(remaining):
                # Relevance score (similarity to query)
                relevance = candidate.score

                # Diversity score (dissimilarity to already selected)
                if selected:
                    max_sim_to_selected = max(
                        self._estimate_similarity(candidate, s)
                        for s in selected
                    )
                    diversity = 1 - max_sim_to_selected
                else:
                    diversity = 1.0

                # MMR score
                mmr_score = (
                    config.mmr_lambda * relevance +
                    (1 - config.mmr_lambda) * diversity
                )

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_idx = i

            selected.append(remaining.pop(best_idx))

        return selected

    def _estimate_similarity(self, a: SearchResult, b: SearchResult) -> float:
        """Estimate similarity between two results."""
        # Simple word overlap for efficiency
        words_a = set(a.content.lower().split())
        words_b = set(b.content.lower().split())

        if not words_a or not words_b:
            return 0.0

        intersection = len(words_a & words_b)
        union = len(words_a | words_b)

        return intersection / union if union > 0 else 0.0

    async def _hybrid_search(
        self,
        query: str,
        query_embedding: List[float],
        config: RAGConfig,
    ) -> List[SearchResult]:
        """
        Hybrid search combining keyword and semantic.

        Placeholder - would integrate keyword search.
        """
        # For now, just use semantic search
        return await self._similarity_search(query_embedding, config)

    async def _rerank_search(
        self,
        query: str,
        query_embedding: List[float],
        config: RAGConfig,
    ) -> List[SearchResult]:
        """
        Two-stage retrieval with reranking.

        Placeholder - would integrate reranker model.
        """
        # Get initial candidates
        candidates = await self.vector_store.search(
            query_embedding=query_embedding,
            collection=config.collection,
            top_k=config.rerank_top_k,
            filter=config.filter_metadata or None,
        )

        # Would rerank here with cross-encoder
        # For now, just return top_k
        return candidates[:config.top_k]

    def _merge_overlapping_chunks(
        self,
        results: List[SearchResult],
    ) -> List[SearchResult]:
        """Merge overlapping chunks from same document."""
        if not results:
            return results

        # Group by document
        by_doc: Dict[str, List[SearchResult]] = {}
        for r in results:
            if r.document_id not in by_doc:
                by_doc[r.document_id] = []
            by_doc[r.document_id].append(r)

        merged = []
        for doc_id, chunks in by_doc.items():
            # Sort by chunk index
            chunks.sort(key=lambda x: x.chunk_index)

            # Merge consecutive chunks
            current = chunks[0]
            for next_chunk in chunks[1:]:
                if next_chunk.chunk_index == current.chunk_index + 1:
                    # Merge
                    current = SearchResult(
                        chunk_id=f"{current.chunk_id}+{next_chunk.chunk_id}",
                        document_id=doc_id,
                        content=current.content + "\n" + next_chunk.content,
                        score=max(current.score, next_chunk.score),
                        document_title=current.document_title,
                        document_source=current.document_source,
                        chunk_index=current.chunk_index,
                    )
                else:
                    merged.append(current)
                    current = next_chunk
            merged.append(current)

        # Re-sort by score
        merged.sort(key=lambda x: x.score, reverse=True)
        return merged

    def _dedupe_chunks(
        self,
        results: List[SearchResult],
    ) -> List[SearchResult]:
        """Remove duplicate chunks."""
        seen_content = set()
        deduped = []

        for r in results:
            content_hash = hash(r.content[:200])  # First 200 chars
            if content_hash not in seen_content:
                seen_content.add(content_hash)
                deduped.append(r)

        return deduped

    async def query(
        self,
        query: str,
        generate_fn: Callable[[str, str], str] = None,
        config: RAGConfig = None,
    ) -> RAGResponse:
        """
        Full RAG query: retrieve context and generate response.

        Args:
            query: User query
            generate_fn: Async function(query, context) -> response
            config: Optional config override
        """
        config = config or self.config
        start_time = datetime.utcnow()
        self._stats["queries"] += 1

        # Retrieve context
        context = await self.retrieve(query, config)
        retrieval_time = context.retrieval_time_ms

        # Generate response
        gen_start = datetime.utcnow()

        if generate_fn:
            context_text = context.to_prompt_context()
            response_text = await generate_fn(query, context_text)
        else:
            # Default: just return context
            response_text = f"Retrieved {len(context.chunks)} relevant passages.\n\n"
            response_text += context.to_prompt_context()

        gen_time = (datetime.utcnow() - gen_start).total_seconds() * 1000
        total_time = (datetime.utcnow() - start_time).total_seconds() * 1000

        # Build response
        response = RAGResponse(
            query=query,
            response=response_text,
            context=context,
            retrieval_latency_ms=retrieval_time,
            generation_latency_ms=gen_time,
            total_latency_ms=total_time,
            sources=context.get_sources() if config.include_sources else [],
        )

        # Calculate grounding score
        response.grounding_score = self._calculate_grounding(
            response_text, context.chunks
        )

        return response

    def _calculate_grounding(
        self,
        response: str,
        chunks: List[SearchResult],
    ) -> float:
        """
        Calculate how well response is grounded in sources.

        Simple word overlap metric.
        """
        if not chunks:
            return 0.0

        response_words = set(response.lower().split())

        source_words = set()
        for chunk in chunks:
            source_words.update(chunk.content.lower().split())

        if not response_words:
            return 0.0

        grounded = response_words & source_words

        # Exclude common words
        common = {"the", "a", "an", "is", "are", "was", "were", "be", "been",
                  "being", "have", "has", "had", "do", "does", "did", "will",
                  "would", "could", "should", "may", "might", "must", "shall",
                  "can", "need", "dare", "ought", "used", "to", "of", "in",
                  "for", "on", "with", "at", "by", "from", "as", "into",
                  "through", "during", "before", "after", "above", "below",
                  "between", "under", "again", "further", "then", "once",
                  "and", "but", "or", "nor", "so", "yet", "both", "either",
                  "neither", "not", "only", "own", "same", "than", "too",
                  "very", "just", "also", "now", "here", "there", "when",
                  "where", "why", "how", "all", "each", "few", "more",
                  "most", "other", "some", "such", "no", "any", "every"}

        meaningful_response = response_words - common
        meaningful_grounded = grounded - common

        if not meaningful_response:
            return 1.0

        return len(meaningful_grounded) / len(meaningful_response)

    def get_stats(self) -> Dict[str, Any]:
        """Get pipeline statistics."""
        return {
            **self._stats,
            "documents_registered": len(self._document_store),
        }

    async def explain_retrieval(
        self,
        query: str,
        config: RAGConfig = None,
    ) -> Dict[str, Any]:
        """
        Explain why specific chunks were retrieved.

        Useful for debugging and improving retrieval.
        """
        config = config or self.config

        # Get query embedding
        query_result = await self.embedding_provider.embed(query)

        # Get all candidates
        all_results = await self.vector_store.search(
            query_embedding=query_result.embedding,
            collection=config.collection,
            top_k=20,
        )

        explanation = {
            "query": query,
            "query_tokens": query_result.tokens_used,
            "threshold": config.similarity_threshold,
            "strategy": config.retrieval_strategy.value,
            "candidates": [],
        }

        for result in all_results:
            doc = self._document_store.get(result.document_id)

            explanation["candidates"].append({
                "chunk_id": result.chunk_id,
                "document": doc.title if doc else result.document_id,
                "score": result.score,
                "above_threshold": result.score >= config.similarity_threshold,
                "preview": result.content[:200] + "..." if len(result.content) > 200 else result.content,
            })

        explanation["selected_count"] = sum(
            1 for c in explanation["candidates"]
            if c["above_threshold"]
        )

        return explanation
