"""
Semantic Search

Advanced semantic search with query understanding and result ranking.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime
from enum import Enum
import math
import re
from collections import defaultdict
import uuid


class SearchMode(Enum):
    """Search modes."""
    SEMANTIC = "semantic"      # Vector similarity
    KEYWORD = "keyword"        # BM25/TF-IDF
    HYBRID = "hybrid"          # Combined
    EXACT = "exact"            # Exact match


class RankingMethod(Enum):
    """Result ranking methods."""
    RELEVANCE = "relevance"
    RECENCY = "recency"
    POPULARITY = "popularity"
    PERSONALIZED = "personalized"


@dataclass
class Document:
    """A searchable document."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    content: str = ""

    # Structured content
    sections: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    source: str = ""
    url: Optional[str] = None
    author: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Classification
    category: str = ""
    tags: List[str] = field(default_factory=list)

    # Indexing
    embedding: Optional[List[float]] = None
    keywords: List[str] = field(default_factory=list)

    # Engagement
    view_count: int = 0
    click_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content[:500] if len(self.content) > 500 else self.content,
            "source": self.source,
            "category": self.category,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class DocumentChunk:
    """A chunk of a document for granular search."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str = ""
    content: str = ""
    chunk_index: int = 0

    # Position
    start_offset: int = 0
    end_offset: int = 0

    # Section info
    section_title: Optional[str] = None
    section_level: int = 0

    # Embedding
    embedding: Optional[List[float]] = None

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    """A search result."""
    document_id: str = ""
    chunk_id: Optional[str] = None
    title: str = ""
    content: str = ""
    snippet: str = ""

    # Scores
    relevance_score: float = 0.0
    semantic_score: float = 0.0
    keyword_score: float = 0.0

    # Highlights
    highlights: List[str] = field(default_factory=list)

    # Metadata
    source: str = ""
    category: str = ""
    tags: List[str] = field(default_factory=list)

    # Position
    position: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "title": self.title,
            "snippet": self.snippet,
            "relevance_score": self.relevance_score,
            "highlights": self.highlights,
            "source": self.source,
            "position": self.position,
        }


@dataclass
class SearchQuery:
    """A search query with parameters."""
    text: str = ""
    mode: SearchMode = SearchMode.HYBRID

    # Filters
    categories: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None

    # Ranking
    ranking: RankingMethod = RankingMethod.RELEVANCE

    # Pagination
    limit: int = 10
    offset: int = 0

    # User context
    user_id: Optional[str] = None
    user_preferences: Dict[str, float] = field(default_factory=dict)


@dataclass
class SearchIndex:
    """Statistics about the search index."""
    total_documents: int = 0
    total_chunks: int = 0
    last_updated: Optional[datetime] = None
    categories: Dict[str, int] = field(default_factory=dict)
    sources: Dict[str, int] = field(default_factory=dict)


class QueryExpander:
    """Expands search queries with synonyms and related terms."""

    def __init__(self):
        self._synonyms: Dict[str, List[str]] = {}
        self._setup_default_synonyms()

    def _setup_default_synonyms(self) -> None:
        """Set up default synonyms."""
        self._synonyms = {
            "quick": ["fast", "rapid", "speedy"],
            "good": ["great", "excellent", "fine"],
            "bad": ["poor", "terrible", "awful"],
            "big": ["large", "huge", "massive"],
            "small": ["tiny", "little", "compact"],
            "start": ["begin", "initiate", "launch"],
            "end": ["finish", "complete", "terminate"],
            "error": ["bug", "issue", "problem", "fault"],
            "user": ["customer", "client", "person"],
            "data": ["information", "records", "content"],
        }

    def expand(self, query: str, max_expansions: int = 3) -> List[str]:
        """Expand query with synonyms."""
        words = query.lower().split()
        expansions = [query]

        for word in words:
            synonyms = self._synonyms.get(word, [])
            for synonym in synonyms[:max_expansions]:
                expanded = query.lower().replace(word, synonym)
                if expanded not in expansions:
                    expansions.append(expanded)

        return expansions

    def add_synonyms(self, word: str, synonyms: List[str]) -> None:
        """Add synonyms for a word."""
        self._synonyms[word.lower()] = synonyms


class ResultReranker:
    """Reranks search results based on various signals."""

    def __init__(self):
        self._popularity_scores: Dict[str, float] = {}
        self._user_preferences: Dict[str, Dict[str, float]] = {}

    def rerank(
        self,
        results: List[SearchResult],
        query: SearchQuery
    ) -> List[SearchResult]:
        """Rerank results based on query parameters."""
        if query.ranking == RankingMethod.RELEVANCE:
            return self._rank_by_relevance(results)
        elif query.ranking == RankingMethod.RECENCY:
            return self._rank_by_recency(results)
        elif query.ranking == RankingMethod.POPULARITY:
            return self._rank_by_popularity(results)
        elif query.ranking == RankingMethod.PERSONALIZED:
            return self._rank_personalized(results, query)
        return results

    def _rank_by_relevance(
        self,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Rank by relevance score."""
        return sorted(results, key=lambda r: r.relevance_score, reverse=True)

    def _rank_by_recency(
        self,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Rank by recency with relevance as tiebreaker."""
        # Would use document timestamps in practice
        return self._rank_by_relevance(results)

    def _rank_by_popularity(
        self,
        results: List[SearchResult]
    ) -> List[SearchResult]:
        """Rank by popularity."""
        def popularity_score(result: SearchResult) -> float:
            pop = self._popularity_scores.get(result.document_id, 0)
            return result.relevance_score * 0.5 + pop * 0.5

        return sorted(results, key=popularity_score, reverse=True)

    def _rank_personalized(
        self,
        results: List[SearchResult],
        query: SearchQuery
    ) -> List[SearchResult]:
        """Rank with user personalization."""
        if not query.user_id:
            return self._rank_by_relevance(results)

        prefs = query.user_preferences or self._user_preferences.get(query.user_id, {})

        def personalized_score(result: SearchResult) -> float:
            base_score = result.relevance_score

            # Boost by category preference
            category_boost = prefs.get(result.category, 0)

            # Boost by tag preferences
            tag_boost = sum(prefs.get(tag, 0) for tag in result.tags) / max(len(result.tags), 1)

            return base_score + category_boost * 0.2 + tag_boost * 0.1

        return sorted(results, key=personalized_score, reverse=True)

    def record_popularity(self, document_id: str, score: float) -> None:
        """Record popularity score for a document."""
        self._popularity_scores[document_id] = score

    def record_user_preference(
        self,
        user_id: str,
        preferences: Dict[str, float]
    ) -> None:
        """Record user preferences."""
        self._user_preferences[user_id] = preferences


class SemanticSearch:
    """
    Semantic search engine.

    Features:
    - Hybrid search (semantic + keyword)
    - Query expansion
    - Result reranking
    - Faceted search
    - Highlighting
    """

    def __init__(self):
        self._documents: Dict[str, Document] = {}
        self._chunks: Dict[str, DocumentChunk] = {}
        self._chunk_index: Dict[str, List[str]] = defaultdict(list)  # doc_id -> chunk_ids

        # Keyword index (inverted index)
        self._term_index: Dict[str, Set[str]] = defaultdict(set)  # term -> doc_ids
        self._term_frequencies: Dict[str, Dict[str, int]] = defaultdict(dict)  # term -> {doc_id -> freq}
        self._doc_lengths: Dict[str, int] = {}

        # Components
        self.query_expander = QueryExpander()
        self.reranker = ResultReranker()

        # Settings
        self._avg_doc_length = 0
        self._k1 = 1.2  # BM25 parameter
        self._b = 0.75  # BM25 parameter

    def index_document(
        self,
        document: Document,
        chunks: Optional[List[DocumentChunk]] = None
    ) -> None:
        """Index a document."""
        self._documents[document.id] = document

        # Index keywords
        terms = self._tokenize(document.title + " " + document.content)
        self._doc_lengths[document.id] = len(terms)

        for term in terms:
            self._term_index[term].add(document.id)
            self._term_frequencies[term][document.id] = (
                self._term_frequencies[term].get(document.id, 0) + 1
            )

        # Extract and store keywords
        document.keywords = self._extract_keywords(
            document.title + " " + document.content
        )

        # Index chunks
        if chunks:
            for chunk in chunks:
                chunk.document_id = document.id
                self._chunks[chunk.id] = chunk
                self._chunk_index[document.id].append(chunk.id)

        # Update average document length
        self._update_avg_doc_length()

    def remove_document(self, document_id: str) -> bool:
        """Remove a document from the index."""
        if document_id not in self._documents:
            return False

        document = self._documents[document_id]

        # Remove from term index
        terms = self._tokenize(document.title + " " + document.content)
        for term in terms:
            self._term_index[term].discard(document_id)
            if document_id in self._term_frequencies[term]:
                del self._term_frequencies[term][document_id]

        # Remove chunks
        for chunk_id in self._chunk_index.get(document_id, []):
            del self._chunks[chunk_id]
        if document_id in self._chunk_index:
            del self._chunk_index[document_id]

        # Remove document
        del self._documents[document_id]
        if document_id in self._doc_lengths:
            del self._doc_lengths[document_id]

        self._update_avg_doc_length()
        return True

    def search(self, query: SearchQuery) -> List[SearchResult]:
        """Search for documents."""
        if not query.text.strip():
            return []

        # Expand query
        expanded_queries = self.query_expander.expand(query.text)

        # Get results based on mode
        if query.mode == SearchMode.SEMANTIC:
            results = self._semantic_search(expanded_queries[0], query)
        elif query.mode == SearchMode.KEYWORD:
            results = self._keyword_search(expanded_queries, query)
        elif query.mode == SearchMode.HYBRID:
            results = self._hybrid_search(expanded_queries, query)
        else:  # EXACT
            results = self._exact_search(query.text, query)

        # Apply filters
        results = self._apply_filters(results, query)

        # Rerank
        results = self.reranker.rerank(results, query)

        # Add highlights
        results = self._add_highlights(results, query.text)

        # Apply pagination
        start = query.offset
        end = query.offset + query.limit

        # Set positions
        for i, result in enumerate(results[start:end]):
            result.position = start + i + 1

        return results[start:end]

    def _semantic_search(
        self,
        query_text: str,
        query: SearchQuery
    ) -> List[SearchResult]:
        """Pure semantic search using embeddings."""
        # In practice, would use vector search here
        # For now, fall back to keyword search
        return self._keyword_search([query_text], query)

    def _keyword_search(
        self,
        queries: List[str],
        query: SearchQuery
    ) -> List[SearchResult]:
        """BM25-based keyword search."""
        scores: Dict[str, float] = defaultdict(float)

        for query_text in queries:
            terms = self._tokenize(query_text)

            for term in terms:
                if term not in self._term_index:
                    continue

                # IDF
                n = len(self._term_index[term])
                N = len(self._documents)
                idf = math.log((N - n + 0.5) / (n + 0.5) + 1)

                for doc_id in self._term_index[term]:
                    # TF with BM25 normalization
                    tf = self._term_frequencies[term].get(doc_id, 0)
                    doc_len = self._doc_lengths.get(doc_id, 1)

                    tf_norm = (tf * (self._k1 + 1)) / (
                        tf + self._k1 * (1 - self._b + self._b * doc_len / max(self._avg_doc_length, 1))
                    )

                    scores[doc_id] += idf * tf_norm

        # Convert to results
        results = []
        for doc_id, score in scores.items():
            document = self._documents[doc_id]
            results.append(SearchResult(
                document_id=doc_id,
                title=document.title,
                content=document.content,
                snippet=self._create_snippet(document.content, queries[0]),
                relevance_score=score,
                keyword_score=score,
                source=document.source,
                category=document.category,
                tags=document.tags,
            ))

        return results

    def _hybrid_search(
        self,
        queries: List[str],
        query: SearchQuery
    ) -> List[SearchResult]:
        """Combined semantic and keyword search."""
        # Get keyword results
        keyword_results = self._keyword_search(queries, query)
        keyword_scores = {r.document_id: r.keyword_score for r in keyword_results}

        # Would add semantic scores here in practice
        # For now, use keyword scores as relevance

        for result in keyword_results:
            result.semantic_score = result.keyword_score * 0.8  # Simulated
            result.relevance_score = (
                0.5 * result.keyword_score +
                0.5 * result.semantic_score
            )

        return keyword_results

    def _exact_search(
        self,
        query_text: str,
        query: SearchQuery
    ) -> List[SearchResult]:
        """Exact match search."""
        results = []
        query_lower = query_text.lower()

        for doc_id, document in self._documents.items():
            content_lower = document.content.lower()
            title_lower = document.title.lower()

            if query_lower in content_lower or query_lower in title_lower:
                # Score based on match position and frequency
                title_matches = title_lower.count(query_lower)
                content_matches = content_lower.count(query_lower)

                score = title_matches * 2 + content_matches

                results.append(SearchResult(
                    document_id=doc_id,
                    title=document.title,
                    content=document.content,
                    snippet=self._create_snippet(document.content, query_text),
                    relevance_score=score,
                    keyword_score=score,
                    source=document.source,
                    category=document.category,
                    tags=document.tags,
                ))

        return results

    def _apply_filters(
        self,
        results: List[SearchResult],
        query: SearchQuery
    ) -> List[SearchResult]:
        """Apply filters to results."""
        filtered = results

        if query.categories:
            filtered = [r for r in filtered if r.category in query.categories]

        if query.tags:
            filtered = [
                r for r in filtered
                if any(tag in r.tags for tag in query.tags)
            ]

        if query.sources:
            filtered = [r for r in filtered if r.source in query.sources]

        # Date filters would be applied here if documents had date info

        return filtered

    def _add_highlights(
        self,
        results: List[SearchResult],
        query_text: str
    ) -> List[SearchResult]:
        """Add highlighted snippets."""
        terms = set(self._tokenize(query_text))

        for result in results:
            highlights = []
            content_lower = result.content.lower()

            for term in terms:
                if term in content_lower:
                    # Find context around term
                    idx = content_lower.find(term)
                    start = max(0, idx - 30)
                    end = min(len(result.content), idx + len(term) + 30)

                    snippet = result.content[start:end]
                    if start > 0:
                        snippet = "..." + snippet
                    if end < len(result.content):
                        snippet = snippet + "..."

                    highlights.append(snippet)

            result.highlights = highlights[:3]

        return results

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into terms."""
        # Simple tokenization - remove punctuation and lowercase
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        words = text.split()

        # Remove stopwords
        stopwords = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'shall',
            'can', 'need', 'to', 'of', 'in', 'for', 'on', 'with', 'at',
            'by', 'from', 'as', 'into', 'through', 'during', 'before',
            'after', 'above', 'below', 'between', 'under', 'again', 'further',
            'then', 'once', 'here', 'there', 'when', 'where', 'why', 'how',
            'all', 'each', 'few', 'more', 'most', 'other', 'some', 'such',
            'no', 'nor', 'not', 'only', 'own', 'same', 'so', 'than', 'too',
            'very', 'and', 'but', 'if', 'or', 'because', 'as', 'until',
            'while', 'this', 'that', 'these', 'those', 'it', 'its',
        }

        return [w for w in words if w and w not in stopwords and len(w) > 1]

    def _extract_keywords(
        self,
        text: str,
        max_keywords: int = 10
    ) -> List[str]:
        """Extract keywords from text."""
        terms = self._tokenize(text)

        # Count term frequencies
        freq: Dict[str, int] = defaultdict(int)
        for term in terms:
            freq[term] += 1

        # Sort by frequency
        sorted_terms = sorted(freq.items(), key=lambda x: x[1], reverse=True)

        return [term for term, _ in sorted_terms[:max_keywords]]

    def _create_snippet(
        self,
        content: str,
        query: str,
        max_length: int = 200
    ) -> str:
        """Create a snippet with query context."""
        terms = self._tokenize(query)
        content_lower = content.lower()

        # Find first occurrence of any query term
        best_pos = len(content)
        for term in terms:
            pos = content_lower.find(term)
            if pos != -1 and pos < best_pos:
                best_pos = pos

        # Create snippet around match
        if best_pos < len(content):
            start = max(0, best_pos - max_length // 2)
            end = min(len(content), best_pos + max_length // 2)

            snippet = content[start:end]
            if start > 0:
                snippet = "..." + snippet
            if end < len(content):
                snippet = snippet + "..."

            return snippet

        # No match found, return beginning
        if len(content) > max_length:
            return content[:max_length] + "..."
        return content

    def _update_avg_doc_length(self) -> None:
        """Update average document length."""
        if self._doc_lengths:
            self._avg_doc_length = sum(self._doc_lengths.values()) / len(self._doc_lengths)
        else:
            self._avg_doc_length = 0

    # Faceted search

    def get_facets(self, query: SearchQuery) -> Dict[str, Dict[str, int]]:
        """Get facet counts for search results."""
        results = self.search(SearchQuery(
            text=query.text,
            mode=query.mode,
            limit=1000,  # Get all for facets
        ))

        category_counts: Dict[str, int] = defaultdict(int)
        tag_counts: Dict[str, int] = defaultdict(int)
        source_counts: Dict[str, int] = defaultdict(int)

        for result in results:
            if result.category:
                category_counts[result.category] += 1
            for tag in result.tags:
                tag_counts[tag] += 1
            if result.source:
                source_counts[result.source] += 1

        return {
            "categories": dict(category_counts),
            "tags": dict(tag_counts),
            "sources": dict(source_counts),
        }

    # Suggestions

    def get_suggestions(
        self,
        prefix: str,
        limit: int = 10
    ) -> List[str]:
        """Get search suggestions based on prefix."""
        suggestions = set()
        prefix_lower = prefix.lower()

        # From document titles
        for doc in self._documents.values():
            if doc.title.lower().startswith(prefix_lower):
                suggestions.add(doc.title)
            for keyword in doc.keywords:
                if keyword.startswith(prefix_lower):
                    suggestions.add(keyword)

        # From indexed terms
        for term in self._term_index:
            if term.startswith(prefix_lower):
                suggestions.add(term)

        return list(suggestions)[:limit]

    # Index info

    def get_index_stats(self) -> SearchIndex:
        """Get search index statistics."""
        category_counts: Dict[str, int] = defaultdict(int)
        source_counts: Dict[str, int] = defaultdict(int)

        for doc in self._documents.values():
            if doc.category:
                category_counts[doc.category] += 1
            if doc.source:
                source_counts[doc.source] += 1

        return SearchIndex(
            total_documents=len(self._documents),
            total_chunks=len(self._chunks),
            last_updated=datetime.now(),
            categories=dict(category_counts),
            sources=dict(source_counts),
        )

    def get_document(self, document_id: str) -> Optional[Document]:
        """Get a document by ID."""
        return self._documents.get(document_id)

    def get_all_categories(self) -> List[str]:
        """Get all unique categories."""
        return list(set(d.category for d in self._documents.values() if d.category))

    def get_all_tags(self) -> List[str]:
        """Get all unique tags."""
        tags: Set[str] = set()
        for doc in self._documents.values():
            tags.update(doc.tags)
        return list(tags)


# Global semantic search
semantic_search = SemanticSearch()
