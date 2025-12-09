"""
Document Understanding

Document analysis, extraction, and processing.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple, Set
from datetime import datetime
from enum import Enum
import re
import uuid
from collections import defaultdict


class ContentType(Enum):
    """Types of extracted content."""
    TEXT = "text"
    TABLE = "table"
    LIST = "list"
    CODE = "code"
    FORMULA = "formula"
    IMAGE = "image"
    HEADER = "header"
    PARAGRAPH = "paragraph"
    QUOTE = "quote"
    FOOTNOTE = "footnote"


class DocumentFormat(Enum):
    """Document formats."""
    PLAIN_TEXT = "plain_text"
    MARKDOWN = "markdown"
    HTML = "html"
    PDF = "pdf"
    DOCX = "docx"
    JSON = "json"
    XML = "xml"
    CSV = "csv"


class EntityType(Enum):
    """Types of extracted entities."""
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    DATE = "date"
    TIME = "time"
    MONEY = "money"
    PERCENT = "percent"
    EMAIL = "email"
    URL = "url"
    PHONE = "phone"
    NUMBER = "number"
    CUSTOM = "custom"


@dataclass
class ExtractedEntity:
    """An extracted entity."""
    text: str = ""
    entity_type: EntityType = EntityType.CUSTOM
    start: int = 0
    end: int = 0
    confidence: float = 1.0
    normalized: Optional[str] = None  # Normalized form
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractedSection:
    """An extracted document section."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    content: str = ""
    level: int = 1  # Heading level (1-6)
    content_type: ContentType = ContentType.TEXT

    # Position
    start: int = 0
    end: int = 0

    # Hierarchy
    parent_id: Optional[str] = None
    children: List[str] = field(default_factory=list)

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExtractedTable:
    """An extracted table."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    headers: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    caption: Optional[str] = None

    # Position
    start: int = 0
    end: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "headers": self.headers,
            "rows": self.rows,
            "caption": self.caption,
        }


@dataclass
class ExtractedContent:
    """Complete extracted content from a document."""
    document_id: str = ""
    format: DocumentFormat = DocumentFormat.PLAIN_TEXT

    # Main content
    text: str = ""
    sections: List[ExtractedSection] = field(default_factory=list)

    # Structured content
    tables: List[ExtractedTable] = field(default_factory=list)
    lists: List[Dict[str, Any]] = field(default_factory=list)
    code_blocks: List[Dict[str, Any]] = field(default_factory=list)

    # Extracted entities
    entities: List[ExtractedEntity] = field(default_factory=list)

    # Keywords and topics
    keywords: List[str] = field(default_factory=list)
    topics: List[str] = field(default_factory=list)

    # Summary
    summary: str = ""

    # Metadata
    title: str = ""
    author: Optional[str] = None
    date: Optional[datetime] = None
    language: str = "en"
    word_count: int = 0
    char_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "format": self.format.value,
            "title": self.title,
            "summary": self.summary,
            "word_count": self.word_count,
            "keywords": self.keywords,
            "topics": self.topics,
            "entity_count": len(self.entities),
            "section_count": len(self.sections),
            "table_count": len(self.tables),
        }


@dataclass
class DocumentMetadata:
    """Document metadata."""
    title: str = ""
    author: Optional[str] = None
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    format: DocumentFormat = DocumentFormat.PLAIN_TEXT

    # Size
    file_size: int = 0
    page_count: int = 0
    word_count: int = 0

    # Classification
    language: str = "en"
    encoding: str = "utf-8"

    # Custom metadata
    custom: Dict[str, Any] = field(default_factory=dict)


class EntityExtractor:
    """Extracts named entities from text."""

    def __init__(self):
        self._patterns: Dict[EntityType, List[re.Pattern]] = {}
        self._setup_patterns()

    def _setup_patterns(self) -> None:
        """Set up extraction patterns."""
        self._patterns = {
            EntityType.EMAIL: [
                re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
            ],
            EntityType.URL: [
                re.compile(r'https?://(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&//=]*)')
            ],
            EntityType.PHONE: [
                re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'),
                re.compile(r'\b\(\d{3}\)\s*\d{3}[-.]?\d{4}\b'),
            ],
            EntityType.DATE: [
                re.compile(r'\b\d{1,2}/\d{1,2}/\d{2,4}\b'),
                re.compile(r'\b\d{4}-\d{2}-\d{2}\b'),
                re.compile(r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b', re.I),
            ],
            EntityType.TIME: [
                re.compile(r'\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM|am|pm)?\b'),
            ],
            EntityType.MONEY: [
                re.compile(r'\$[\d,]+(?:\.\d{2})?'),
                re.compile(r'(?:USD|EUR|GBP)\s*[\d,]+(?:\.\d{2})?'),
            ],
            EntityType.PERCENT: [
                re.compile(r'\b\d+(?:\.\d+)?%'),
            ],
            EntityType.NUMBER: [
                re.compile(r'\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b'),
            ],
        }

    def extract(self, text: str) -> List[ExtractedEntity]:
        """Extract entities from text."""
        entities = []

        for entity_type, patterns in self._patterns.items():
            for pattern in patterns:
                for match in pattern.finditer(text):
                    entities.append(ExtractedEntity(
                        text=match.group(),
                        entity_type=entity_type,
                        start=match.start(),
                        end=match.end(),
                        confidence=1.0,
                    ))

        # Sort by position
        entities.sort(key=lambda e: e.start)

        return entities


class TextChunker:
    """Chunks text into semantic units."""

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separator: str = "\n\n"
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separator = separator

    def chunk(self, text: str) -> List[Dict[str, Any]]:
        """Chunk text into pieces."""
        chunks = []

        # First, split by paragraphs
        paragraphs = text.split(self.separator)

        current_chunk = ""
        chunk_start = 0

        for para in paragraphs:
            if not para.strip():
                continue

            if len(current_chunk) + len(para) < self.chunk_size:
                current_chunk += para + self.separator
            else:
                if current_chunk:
                    chunks.append({
                        "content": current_chunk.strip(),
                        "start": chunk_start,
                        "end": chunk_start + len(current_chunk),
                    })
                    chunk_start += len(current_chunk) - self.chunk_overlap

                current_chunk = para + self.separator

        # Add final chunk
        if current_chunk:
            chunks.append({
                "content": current_chunk.strip(),
                "start": chunk_start,
                "end": chunk_start + len(current_chunk),
            })

        return chunks


class DocumentProcessor:
    """
    Document processing engine.

    Features:
    - Format detection
    - Text extraction
    - Structure analysis
    - Entity extraction
    """

    def __init__(self):
        self.entity_extractor = EntityExtractor()
        self.chunker = TextChunker()

    def process(
        self,
        content: str,
        format: DocumentFormat = DocumentFormat.PLAIN_TEXT,
        document_id: Optional[str] = None
    ) -> ExtractedContent:
        """Process a document."""
        result = ExtractedContent(
            document_id=document_id or str(uuid.uuid4()),
            format=format,
            text=content,
        )

        # Extract based on format
        if format == DocumentFormat.MARKDOWN:
            self._process_markdown(content, result)
        elif format == DocumentFormat.HTML:
            self._process_html(content, result)
        elif format == DocumentFormat.JSON:
            self._process_json(content, result)
        else:
            self._process_plain_text(content, result)

        # Extract entities
        result.entities = self.entity_extractor.extract(content)

        # Extract keywords
        result.keywords = self._extract_keywords(content)

        # Calculate stats
        result.word_count = len(content.split())
        result.char_count = len(content)

        # Generate summary
        result.summary = self._generate_summary(content)

        return result

    def _process_plain_text(
        self,
        content: str,
        result: ExtractedContent
    ) -> None:
        """Process plain text."""
        # Split into paragraphs
        paragraphs = content.split('\n\n')

        for i, para in enumerate(paragraphs):
            if para.strip():
                result.sections.append(ExtractedSection(
                    title=f"Paragraph {i + 1}",
                    content=para.strip(),
                    level=1,
                    content_type=ContentType.PARAGRAPH,
                ))

    def _process_markdown(
        self,
        content: str,
        result: ExtractedContent
    ) -> None:
        """Process Markdown."""
        lines = content.split('\n')
        current_section: Optional[ExtractedSection] = None
        section_content = []

        for line in lines:
            # Check for headers
            header_match = re.match(r'^(#{1,6})\s+(.+)$', line)

            if header_match:
                # Save previous section
                if current_section and section_content:
                    current_section.content = '\n'.join(section_content)
                    result.sections.append(current_section)

                # Start new section
                level = len(header_match.group(1))
                title = header_match.group(2)

                current_section = ExtractedSection(
                    title=title,
                    level=level,
                    content_type=ContentType.HEADER,
                )
                section_content = []

            elif line.startswith('```'):
                # Code block
                result.code_blocks.append({
                    "language": line[3:].strip() or "text",
                    "content": "",
                })

            elif line.startswith('- ') or line.startswith('* '):
                # List item
                section_content.append(line)

            elif re.match(r'^\|.*\|$', line):
                # Table row - would need more complex handling
                pass

            else:
                section_content.append(line)

        # Save final section
        if current_section and section_content:
            current_section.content = '\n'.join(section_content)
            result.sections.append(current_section)

        # Extract title
        if result.sections:
            result.title = result.sections[0].title

    def _process_html(
        self,
        content: str,
        result: ExtractedContent
    ) -> None:
        """Process HTML."""
        # Extract title
        title_match = re.search(r'<title>(.+?)</title>', content, re.I)
        if title_match:
            result.title = title_match.group(1)

        # Remove script and style tags
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.S | re.I)
        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.S | re.I)

        # Extract headers
        for level in range(1, 7):
            for match in re.finditer(rf'<h{level}[^>]*>(.+?)</h{level}>', content, re.I | re.S):
                header_text = re.sub(r'<[^>]+>', '', match.group(1))
                result.sections.append(ExtractedSection(
                    title=header_text.strip(),
                    level=level,
                    content_type=ContentType.HEADER,
                ))

        # Extract tables
        for table_match in re.finditer(r'<table[^>]*>(.*?)</table>', content, re.I | re.S):
            table_content = table_match.group(1)
            table = self._extract_html_table(table_content)
            if table:
                result.tables.append(table)

        # Strip remaining tags for plain text
        plain_text = re.sub(r'<[^>]+>', ' ', content)
        plain_text = re.sub(r'\s+', ' ', plain_text).strip()
        result.text = plain_text

    def _extract_html_table(self, table_html: str) -> Optional[ExtractedTable]:
        """Extract table from HTML."""
        headers = []
        rows = []

        # Extract headers
        for th_match in re.finditer(r'<th[^>]*>(.+?)</th>', table_html, re.I | re.S):
            header_text = re.sub(r'<[^>]+>', '', th_match.group(1))
            headers.append(header_text.strip())

        # Extract rows
        for tr_match in re.finditer(r'<tr[^>]*>(.*?)</tr>', table_html, re.I | re.S):
            row_html = tr_match.group(1)
            cells = []

            for td_match in re.finditer(r'<td[^>]*>(.+?)</td>', row_html, re.I | re.S):
                cell_text = re.sub(r'<[^>]+>', '', td_match.group(1))
                cells.append(cell_text.strip())

            if cells:
                rows.append(cells)

        if headers or rows:
            return ExtractedTable(headers=headers, rows=rows)

        return None

    def _process_json(
        self,
        content: str,
        result: ExtractedContent
    ) -> None:
        """Process JSON."""
        try:
            import json
            data = json.loads(content)

            if isinstance(data, dict):
                for key, value in data.items():
                    result.sections.append(ExtractedSection(
                        title=key,
                        content=str(value),
                        content_type=ContentType.TEXT,
                    ))
            elif isinstance(data, list):
                for i, item in enumerate(data):
                    result.sections.append(ExtractedSection(
                        title=f"Item {i + 1}",
                        content=str(item),
                        content_type=ContentType.TEXT,
                    ))

        except json.JSONDecodeError:
            # Fall back to plain text
            self._process_plain_text(content, result)

    def _extract_keywords(
        self,
        text: str,
        max_keywords: int = 20
    ) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction based on frequency
        words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

        # Remove stopwords
        stopwords = {
            'the', 'a', 'an', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'could', 'should', 'may', 'might', 'must', 'shall',
            'can', 'this', 'that', 'these', 'those', 'for', 'and', 'but',
            'with', 'from', 'not', 'all', 'any', 'each', 'which', 'who',
            'whom', 'what', 'when', 'where', 'how', 'why', 'some', 'more',
            'most', 'such', 'only', 'than', 'too', 'very', 'just', 'also',
        }

        words = [w for w in words if w not in stopwords]

        # Count frequencies
        freq: Dict[str, int] = defaultdict(int)
        for word in words:
            freq[word] += 1

        # Get top keywords
        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)

        return [word for word, _ in sorted_words[:max_keywords]]

    def _generate_summary(
        self,
        text: str,
        max_sentences: int = 3
    ) -> str:
        """Generate a simple summary."""
        # Split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)

        if len(sentences) <= max_sentences:
            return text

        # Score sentences by keyword density
        keywords = set(self._extract_keywords(text, 50))

        def score_sentence(sentence: str) -> float:
            words = set(re.findall(r'\b\w+\b', sentence.lower()))
            return len(words.intersection(keywords)) / max(len(words), 1)

        scored = [(s, score_sentence(s)) for s in sentences]
        scored.sort(key=lambda x: x[1], reverse=True)

        # Return top sentences in original order
        top_sentences = [s for s, _ in scored[:max_sentences]]
        summary_sentences = [s for s in sentences if s in top_sentences]

        return ' '.join(summary_sentences[:max_sentences])

    def chunk_document(
        self,
        content: str,
        chunk_size: int = 500,
        overlap: int = 50
    ) -> List[Dict[str, Any]]:
        """Chunk document into pieces."""
        self.chunker.chunk_size = chunk_size
        self.chunker.chunk_overlap = overlap
        return self.chunker.chunk(content)


class DocumentAnalyzer:
    """
    Document analysis for deeper understanding.

    Features:
    - Topic modeling
    - Sentiment analysis
    - Readability scoring
    - Similarity comparison
    """

    def __init__(self):
        self.processor = DocumentProcessor()

    def analyze(
        self,
        content: str,
        format: DocumentFormat = DocumentFormat.PLAIN_TEXT
    ) -> Dict[str, Any]:
        """Analyze a document."""
        extracted = self.processor.process(content, format)

        return {
            "content": extracted.to_dict(),
            "readability": self._analyze_readability(content),
            "sentiment": self._analyze_sentiment(content),
            "structure": self._analyze_structure(extracted),
            "topics": self._extract_topics(content),
        }

    def _analyze_readability(self, text: str) -> Dict[str, Any]:
        """Analyze text readability."""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        words = text.split()
        syllables = sum(self._count_syllables(w) for w in words)

        word_count = len(words)
        sentence_count = max(len(sentences), 1)
        syllable_count = syllables

        # Flesch Reading Ease
        if word_count > 0 and sentence_count > 0:
            flesch = (
                206.835 -
                1.015 * (word_count / sentence_count) -
                84.6 * (syllable_count / word_count)
            )
        else:
            flesch = 0

        # Flesch-Kincaid Grade Level
        if word_count > 0 and sentence_count > 0:
            fk_grade = (
                0.39 * (word_count / sentence_count) +
                11.8 * (syllable_count / word_count) -
                15.59
            )
        else:
            fk_grade = 0

        return {
            "flesch_reading_ease": round(flesch, 1),
            "flesch_kincaid_grade": round(max(0, fk_grade), 1),
            "avg_sentence_length": round(word_count / sentence_count, 1) if sentence_count > 0 else 0,
            "avg_word_length": round(len(text.replace(" ", "")) / word_count, 1) if word_count > 0 else 0,
        }

    def _count_syllables(self, word: str) -> int:
        """Count syllables in a word."""
        word = word.lower()
        count = 0
        vowels = "aeiouy"
        prev_was_vowel = False

        for char in word:
            is_vowel = char in vowels
            if is_vowel and not prev_was_vowel:
                count += 1
            prev_was_vowel = is_vowel

        # Adjust for silent e
        if word.endswith('e'):
            count = max(1, count - 1)

        return max(1, count)

    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Simple sentiment analysis."""
        positive_words = {
            'good', 'great', 'excellent', 'amazing', 'wonderful', 'fantastic',
            'positive', 'happy', 'love', 'best', 'perfect', 'success', 'win',
            'improve', 'benefit', 'advantage', 'growth', 'gain', 'profit',
        }

        negative_words = {
            'bad', 'terrible', 'awful', 'horrible', 'poor', 'negative',
            'sad', 'hate', 'worst', 'fail', 'failure', 'loss', 'problem',
            'issue', 'error', 'bug', 'decline', 'decrease', 'risk',
        }

        words = set(re.findall(r'\b\w+\b', text.lower()))

        positive_count = len(words.intersection(positive_words))
        negative_count = len(words.intersection(negative_words))

        total = positive_count + negative_count
        if total > 0:
            score = (positive_count - negative_count) / total
        else:
            score = 0

        if score > 0.1:
            sentiment = "positive"
        elif score < -0.1:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        return {
            "sentiment": sentiment,
            "score": round(score, 2),
            "positive_words": positive_count,
            "negative_words": negative_count,
        }

    def _analyze_structure(
        self,
        extracted: ExtractedContent
    ) -> Dict[str, Any]:
        """Analyze document structure."""
        return {
            "section_count": len(extracted.sections),
            "table_count": len(extracted.tables),
            "code_block_count": len(extracted.code_blocks),
            "list_count": len(extracted.lists),
            "entity_count": len(extracted.entities),
            "entity_types": list(set(e.entity_type.value for e in extracted.entities)),
            "has_structure": len(extracted.sections) > 1,
        }

    def _extract_topics(
        self,
        text: str,
        num_topics: int = 5
    ) -> List[Dict[str, Any]]:
        """Extract topics from text."""
        # Simple topic extraction based on noun phrases
        # In practice, would use LDA or similar

        keywords = self.processor._extract_keywords(text, 30)

        # Group related keywords
        topics = []
        used = set()

        for kw in keywords:
            if kw in used:
                continue

            # Find related keywords
            related = [kw]
            for other in keywords:
                if other in used or other == kw:
                    continue

                # Simple similarity based on shared characters
                if len(set(kw) & set(other)) > 2:
                    related.append(other)
                    used.add(other)

            used.add(kw)
            topics.append({
                "name": kw,
                "keywords": related[:5],
                "weight": len(related),
            })

            if len(topics) >= num_topics:
                break

        return topics

    def compare_documents(
        self,
        doc1: str,
        doc2: str
    ) -> Dict[str, Any]:
        """Compare two documents."""
        keywords1 = set(self.processor._extract_keywords(doc1, 50))
        keywords2 = set(self.processor._extract_keywords(doc2, 50))

        # Jaccard similarity
        intersection = keywords1.intersection(keywords2)
        union = keywords1.union(keywords2)

        jaccard = len(intersection) / len(union) if union else 0

        # Cosine similarity on word frequencies
        words1 = re.findall(r'\b\w+\b', doc1.lower())
        words2 = re.findall(r'\b\w+\b', doc2.lower())

        freq1: Dict[str, int] = defaultdict(int)
        freq2: Dict[str, int] = defaultdict(int)

        for w in words1:
            freq1[w] += 1
        for w in words2:
            freq2[w] += 1

        all_words = set(freq1.keys()).union(set(freq2.keys()))

        dot_product = sum(freq1.get(w, 0) * freq2.get(w, 0) for w in all_words)
        norm1 = sum(v * v for v in freq1.values()) ** 0.5
        norm2 = sum(v * v for v in freq2.values()) ** 0.5

        cosine = dot_product / (norm1 * norm2) if norm1 > 0 and norm2 > 0 else 0

        return {
            "jaccard_similarity": round(jaccard, 3),
            "cosine_similarity": round(cosine, 3),
            "shared_keywords": list(intersection)[:20],
            "unique_to_doc1": list(keywords1 - keywords2)[:10],
            "unique_to_doc2": list(keywords2 - keywords1)[:10],
        }

    def extract_key_information(
        self,
        content: str,
        format: DocumentFormat = DocumentFormat.PLAIN_TEXT
    ) -> Dict[str, Any]:
        """Extract key information from document."""
        extracted = self.processor.process(content, format)

        # Group entities by type
        entities_by_type: Dict[str, List[str]] = defaultdict(list)
        for entity in extracted.entities:
            entities_by_type[entity.entity_type.value].append(entity.text)

        return {
            "title": extracted.title,
            "summary": extracted.summary,
            "keywords": extracted.keywords[:10],
            "topics": self._extract_topics(content),
            "entities": {k: list(set(v)) for k, v in entities_by_type.items()},
            "sections": [s.title for s in extracted.sections if s.title],
            "tables": [t.caption or f"Table {i+1}" for i, t in enumerate(extracted.tables)],
            "statistics": {
                "word_count": extracted.word_count,
                "char_count": extracted.char_count,
                "section_count": len(extracted.sections),
                "entity_count": len(extracted.entities),
            },
        }


# Global instances
document_processor = DocumentProcessor()
document_analyzer = DocumentAnalyzer()
