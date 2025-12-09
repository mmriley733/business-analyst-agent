"""
Code Snippet Manager
Owner: Dev (Coder Agent)

Centralized snippet library with semantic search, versioning,
and context-aware suggestions.
"""

import difflib
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class SnippetLanguage(Enum):
    """Programming languages for snippets."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    JAVA = "java"
    GO = "go"
    RUST = "rust"
    SQL = "sql"
    SHELL = "shell"
    HTML = "html"
    CSS = "css"
    YAML = "yaml"
    JSON = "json"
    MARKDOWN = "markdown"
    OTHER = "other"


class SnippetCategory(Enum):
    """Categories for snippets."""
    ALGORITHM = "algorithm"
    DATA_STRUCTURE = "data_structure"
    DESIGN_PATTERN = "design_pattern"
    API = "api"
    DATABASE = "database"
    TESTING = "testing"
    SECURITY = "security"
    UTILITY = "utility"
    CONFIGURATION = "configuration"
    BOILERPLATE = "boilerplate"
    OTHER = "other"


@dataclass
class SnippetVersion:
    """A version of a snippet."""
    version_number: int
    code: str
    description: str
    created_at: datetime
    created_by: str
    change_notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version_number,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
            "change_notes": self.change_notes,
        }


@dataclass
class Snippet:
    """A code snippet."""
    id: str
    title: str
    description: str
    code: str
    language: SnippetLanguage
    category: SnippetCategory

    # Metadata
    author: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    # Organization
    tags: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    related_snippets: List[str] = field(default_factory=list)

    # Versioning
    versions: List[SnippetVersion] = field(default_factory=list)
    current_version: int = 1

    # Quality metrics
    usage_count: int = 0
    rating: float = 0.0
    rating_count: int = 0
    is_verified: bool = False

    # Sharing
    is_public: bool = True
    shared_with: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "language": self.language.value,
            "category": self.category.value,
            "author": self.author,
            "tags": self.tags,
            "version": self.current_version,
            "usage_count": self.usage_count,
            "rating": f"{self.rating:.1f}",
            "is_verified": self.is_verified,
        }

    @property
    def quality_score(self) -> float:
        """Calculate quality score based on various factors."""
        score = 50.0  # Base score

        # Usage bonus
        score += min(self.usage_count, 100) * 0.2

        # Rating bonus
        if self.rating_count > 0:
            score += self.rating * 5

        # Verified bonus
        if self.is_verified:
            score += 10

        # Documentation bonus
        if len(self.description) > 50:
            score += 5
        if self.tags:
            score += 5

        return min(score, 100.0)


@dataclass
class SnippetUsage:
    """Record of snippet usage."""
    snippet_id: str
    user_id: str
    context: str
    file_path: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snippet_id": self.snippet_id,
            "user_id": self.user_id,
            "context": self.context[:100],
            "timestamp": self.timestamp.isoformat(),
        }


@dataclass
class SnippetSuggestion:
    """A suggested snippet for a context."""
    snippet: Snippet
    relevance_score: float
    reason: str
    match_type: str  # keyword, semantic, pattern

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snippet": self.snippet.to_dict(),
            "relevance": f"{self.relevance_score:.0%}",
            "reason": self.reason,
            "match_type": self.match_type,
        }


class SnippetSearchEngine:
    """
    Semantic search engine for snippets.
    """

    def __init__(self):
        # Common programming patterns and their keywords
        self._pattern_keywords = {
            "singleton": ["singleton", "instance", "static", "shared"],
            "factory": ["factory", "create", "build", "make"],
            "observer": ["observer", "subscribe", "notify", "event", "listener"],
            "iterator": ["iterate", "iterator", "next", "loop", "yield"],
            "decorator": ["decorator", "wrap", "enhance", "extend"],
            "async": ["async", "await", "promise", "concurrent", "parallel"],
            "api": ["request", "response", "endpoint", "rest", "fetch", "http"],
            "database": ["query", "select", "insert", "update", "delete", "sql"],
            "validation": ["validate", "check", "verify", "sanitize", "clean"],
            "error": ["error", "exception", "try", "catch", "handle"],
        }

    def search(
        self,
        query: str,
        snippets: List[Snippet],
        language: Optional[SnippetLanguage] = None,
        category: Optional[SnippetCategory] = None,
        limit: int = 10,
    ) -> List[Tuple[Snippet, float]]:
        """Search for snippets matching query."""
        query_lower = query.lower()
        query_terms = set(query_lower.split())

        results = []
        for snippet in snippets:
            # Apply filters
            if language and snippet.language != language:
                continue
            if category and snippet.category != category:
                continue

            score = self._calculate_relevance(snippet, query_terms, query_lower)
            if score > 0:
                results.append((snippet, score))

        # Sort by score descending
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]

    def _calculate_relevance(
        self,
        snippet: Snippet,
        query_terms: Set[str],
        full_query: str,
    ) -> float:
        """Calculate relevance score."""
        score = 0.0

        # Title match (highest weight)
        title_lower = snippet.title.lower()
        if full_query in title_lower:
            score += 100
        else:
            title_matches = sum(1 for t in query_terms if t in title_lower)
            score += title_matches * 25

        # Description match
        desc_lower = snippet.description.lower()
        desc_matches = sum(1 for t in query_terms if t in desc_lower)
        score += desc_matches * 10

        # Tag match
        snippet_tags = set(t.lower() for t in snippet.tags)
        tag_matches = len(query_terms & snippet_tags)
        score += tag_matches * 20

        # Keyword match
        snippet_keywords = set(k.lower() for k in snippet.keywords)
        keyword_matches = len(query_terms & snippet_keywords)
        score += keyword_matches * 15

        # Code content match
        code_lower = snippet.code.lower()
        code_matches = sum(1 for t in query_terms if t in code_lower)
        score += code_matches * 5

        # Pattern keyword bonus
        for pattern, keywords in self._pattern_keywords.items():
            if any(k in query_terms for k in keywords):
                if any(k in snippet.code.lower() for k in keywords):
                    score += 15

        # Quality score bonus
        score += snippet.quality_score * 0.1

        return score

    def find_similar(
        self,
        snippet: Snippet,
        all_snippets: List[Snippet],
        limit: int = 5,
    ) -> List[Snippet]:
        """Find similar snippets."""
        similar = []

        for other in all_snippets:
            if other.id == snippet.id:
                continue

            similarity = self._calculate_similarity(snippet, other)
            if similarity > 0.3:
                similar.append((other, similarity))

        similar.sort(key=lambda x: x[1], reverse=True)
        return [s for s, _ in similar[:limit]]

    def _calculate_similarity(self, s1: Snippet, s2: Snippet) -> float:
        """Calculate similarity between two snippets."""
        score = 0.0

        # Same language
        if s1.language == s2.language:
            score += 0.3

        # Same category
        if s1.category == s2.category:
            score += 0.2

        # Tag overlap
        tags1 = set(s1.tags)
        tags2 = set(s2.tags)
        if tags1 and tags2:
            overlap = len(tags1 & tags2) / len(tags1 | tags2)
            score += overlap * 0.3

        # Code similarity (using sequence matcher)
        code_ratio = difflib.SequenceMatcher(None, s1.code, s2.code).ratio()
        score += code_ratio * 0.2

        return score


class SnippetTagger:
    """
    Automatic tagging and categorization.
    """

    def __init__(self):
        self._language_extensions = {
            ".py": SnippetLanguage.PYTHON,
            ".js": SnippetLanguage.JAVASCRIPT,
            ".ts": SnippetLanguage.TYPESCRIPT,
            ".java": SnippetLanguage.JAVA,
            ".go": SnippetLanguage.GO,
            ".rs": SnippetLanguage.RUST,
            ".sql": SnippetLanguage.SQL,
            ".sh": SnippetLanguage.SHELL,
            ".html": SnippetLanguage.HTML,
            ".css": SnippetLanguage.CSS,
            ".yaml": SnippetLanguage.YAML,
            ".yml": SnippetLanguage.YAML,
            ".json": SnippetLanguage.JSON,
            ".md": SnippetLanguage.MARKDOWN,
        }

        self._category_patterns = {
            SnippetCategory.ALGORITHM: [
                r"\bsort\b", r"\bsearch\b", r"\bgraph\b", r"\btree\b",
                r"\brecursion\b", r"\bdfs\b", r"\bbfs\b"
            ],
            SnippetCategory.DATA_STRUCTURE: [
                r"\bstack\b", r"\bqueue\b", r"\blinked\s*list\b",
                r"\bhash\s*map\b", r"\barray\b", r"\bset\b"
            ],
            SnippetCategory.DESIGN_PATTERN: [
                r"\bsingleton\b", r"\bfactory\b", r"\bobserver\b",
                r"\bdecorator\b", r"\bstrategy\b", r"\badapter\b"
            ],
            SnippetCategory.API: [
                r"\bfetch\b", r"\baxios\b", r"\brequest\b", r"\bresponse\b",
                r"\bendpoint\b", r"\brest\b", r"\bgraphql\b"
            ],
            SnippetCategory.DATABASE: [
                r"\bselect\b", r"\binsert\b", r"\bupdate\b", r"\bdelete\b",
                r"\bjoin\b", r"\bquery\b", r"\bmigration\b"
            ],
            SnippetCategory.TESTING: [
                r"\btest\b", r"\bspec\b", r"\bmock\b", r"\bassert\b",
                r"\bexpect\b", r"\bdescribe\b", r"\bit\b"
            ],
            SnippetCategory.SECURITY: [
                r"\bauth\b", r"\btoken\b", r"\bencrypt\b", r"\bhash\b",
                r"\bpassword\b", r"\bsanitize\b", r"\bvalidate\b"
            ],
            SnippetCategory.UTILITY: [
                r"\bhelper\b", r"\butil\b", r"\bformat\b", r"\bparse\b",
                r"\bconvert\b", r"\btransform\b"
            ],
            SnippetCategory.CONFIGURATION: [
                r"\bconfig\b", r"\benv\b", r"\bsettings\b", r"\boptions\b"
            ],
        }

        self._tag_patterns = {
            "async": [r"\basync\b", r"\bawait\b", r"\bpromise\b"],
            "error-handling": [r"\btry\b", r"\bcatch\b", r"\bexcept\b", r"\berror\b"],
            "validation": [r"\bvalidate\b", r"\bcheck\b", r"\bverify\b"],
            "logging": [r"\blog\b", r"\bprint\b", r"\bconsole\b", r"\blogger\b"],
            "caching": [r"\bcache\b", r"\bmemoize\b", r"\bttl\b"],
            "pagination": [r"\bpaginate\b", r"\bpage\b", r"\blimit\b", r"\boffset\b"],
            "authentication": [r"\bauth\b", r"\blogin\b", r"\btoken\b", r"\bjwt\b"],
        }

    def detect_language(self, code: str, filename: Optional[str] = None) -> SnippetLanguage:
        """Detect language from code or filename."""
        # Try filename first
        if filename:
            ext = Path(filename).suffix.lower()
            if ext in self._language_extensions:
                return self._language_extensions[ext]

        # Heuristic detection from code
        code_lower = code.lower()

        if "def " in code and "import " in code:
            return SnippetLanguage.PYTHON
        if "function " in code or "const " in code or "=>" in code:
            if ": " in code and "interface " in code:
                return SnippetLanguage.TYPESCRIPT
            return SnippetLanguage.JAVASCRIPT
        if "func " in code and "package " in code:
            return SnippetLanguage.GO
        if "fn " in code and "let mut" in code:
            return SnippetLanguage.RUST
        if "public class " in code:
            return SnippetLanguage.JAVA
        if "select " in code_lower and "from " in code_lower:
            return SnippetLanguage.SQL
        if code.strip().startswith("#!/"):
            return SnippetLanguage.SHELL
        if "<" in code and ">" in code and "/" in code:
            return SnippetLanguage.HTML
        if "{" in code and ":" in code and ";" in code:
            return SnippetLanguage.CSS

        return SnippetLanguage.OTHER

    def categorize(self, code: str, description: str = "") -> SnippetCategory:
        """Automatically categorize a snippet."""
        combined = f"{code} {description}".lower()

        best_category = SnippetCategory.OTHER
        best_matches = 0

        for category, patterns in self._category_patterns.items():
            matches = sum(1 for p in patterns if re.search(p, combined, re.IGNORECASE))
            if matches > best_matches:
                best_matches = matches
                best_category = category

        return best_category

    def generate_tags(self, code: str, description: str = "") -> List[str]:
        """Generate tags for a snippet."""
        combined = f"{code} {description}".lower()
        tags = []

        for tag, patterns in self._tag_patterns.items():
            if any(re.search(p, combined, re.IGNORECASE) for p in patterns):
                tags.append(tag)

        return tags

    def extract_keywords(self, code: str, description: str = "") -> List[str]:
        """Extract keywords from code and description."""
        # Extract identifiers from code
        identifiers = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', code)

        # Filter common keywords and short identifiers
        common = {"def", "class", "if", "else", "for", "while", "return", "import",
                  "from", "as", "in", "is", "not", "and", "or", "true", "false",
                  "none", "self", "this", "const", "let", "var", "function"}

        keywords = [
            w.lower() for w in identifiers
            if len(w) > 2 and w.lower() not in common
        ]

        # Count frequency
        freq = {}
        for kw in keywords:
            freq[kw] = freq.get(kw, 0) + 1

        # Return top keywords
        sorted_keywords = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [kw for kw, _ in sorted_keywords[:10]]


class SnippetRepository:
    """
    Versioned snippet repository.
    """

    def __init__(self, storage_path: str = "./snippets_repo"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._snippets_file = self._storage_path / "snippets.json"

        self._snippets: Dict[str, Snippet] = {}
        self._load_snippets()

    def _load_snippets(self):
        """Load snippets from storage."""
        if self._snippets_file.exists():
            with open(self._snippets_file, "r") as f:
                data = json.load(f)
                # Would deserialize snippets here
                pass

    def _save_snippets(self):
        """Save snippets to storage."""
        data = {
            sid: s.to_dict()
            for sid, s in self._snippets.items()
        }
        with open(self._snippets_file, "w") as f:
            json.dump(data, f, indent=2)

    def create(
        self,
        title: str,
        code: str,
        description: str,
        author: str,
        language: Optional[SnippetLanguage] = None,
        category: Optional[SnippetCategory] = None,
        tags: Optional[List[str]] = None,
    ) -> Snippet:
        """Create a new snippet."""
        tagger = SnippetTagger()

        # Auto-detect if not provided
        if language is None:
            language = tagger.detect_language(code)
        if category is None:
            category = tagger.categorize(code, description)
        if tags is None:
            tags = tagger.generate_tags(code, description)

        keywords = tagger.extract_keywords(code, description)

        snippet_id = hashlib.md5(
            f"{title}:{author}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        snippet = Snippet(
            id=snippet_id,
            title=title,
            description=description,
            code=code,
            language=language,
            category=category,
            author=author,
            tags=tags,
            keywords=keywords,
        )

        # Create initial version
        snippet.versions.append(SnippetVersion(
            version_number=1,
            code=code,
            description=description,
            created_at=datetime.now(),
            created_by=author,
            change_notes="Initial version",
        ))

        self._snippets[snippet_id] = snippet
        self._save_snippets()

        return snippet

    def update(
        self,
        snippet_id: str,
        code: str,
        description: str,
        updated_by: str,
        change_notes: str = "",
    ) -> Optional[Snippet]:
        """Update a snippet (creates new version)."""
        snippet = self._snippets.get(snippet_id)
        if not snippet:
            return None

        # Create new version
        new_version = snippet.current_version + 1
        snippet.versions.append(SnippetVersion(
            version_number=new_version,
            code=code,
            description=description,
            created_at=datetime.now(),
            created_by=updated_by,
            change_notes=change_notes,
        ))

        snippet.code = code
        snippet.description = description
        snippet.current_version = new_version
        snippet.updated_at = datetime.now()

        self._save_snippets()
        return snippet

    def get(self, snippet_id: str) -> Optional[Snippet]:
        """Get a snippet by ID."""
        return self._snippets.get(snippet_id)

    def get_version(self, snippet_id: str, version: int) -> Optional[SnippetVersion]:
        """Get a specific version of a snippet."""
        snippet = self._snippets.get(snippet_id)
        if not snippet:
            return None

        for v in snippet.versions:
            if v.version_number == version:
                return v

        return None

    def delete(self, snippet_id: str) -> bool:
        """Delete a snippet."""
        if snippet_id in self._snippets:
            del self._snippets[snippet_id]
            self._save_snippets()
            return True
        return False

    def list_all(self) -> List[Snippet]:
        """List all snippets."""
        return list(self._snippets.values())

    def get_diff(self, snippet_id: str, version1: int, version2: int) -> Optional[str]:
        """Get diff between two versions."""
        v1 = self.get_version(snippet_id, version1)
        v2 = self.get_version(snippet_id, version2)

        if not v1 or not v2:
            return None

        diff = difflib.unified_diff(
            v1.code.splitlines(keepends=True),
            v2.code.splitlines(keepends=True),
            fromfile=f"v{version1}",
            tofile=f"v{version2}",
        )

        return "".join(diff)


class ContextAwareSuggester:
    """
    Context-aware snippet suggestions.
    """

    def __init__(self, search_engine: SnippetSearchEngine):
        self._search = search_engine
        self._context_patterns = {
            "error_handling": [r"try\s*{", r"except\s+", r"catch\s*\(", r"\.catch\("],
            "api_call": [r"fetch\(", r"axios\.", r"requests\.", r"http\."],
            "database": [r"query\(", r"execute\(", r"SELECT\s+", r"INSERT\s+"],
            "testing": [r"def test_", r"describe\(", r"it\(", r"@Test"],
            "authentication": [r"login", r"authenticate", r"token", r"jwt"],
            "validation": [r"validate", r"is_valid", r"check_"],
        }

    def suggest_for_context(
        self,
        context: str,
        snippets: List[Snippet],
        cursor_position: Optional[int] = None,
        language: Optional[SnippetLanguage] = None,
        limit: int = 5,
    ) -> List[SnippetSuggestion]:
        """Get snippet suggestions based on current context."""
        suggestions = []

        # Detect context type
        context_type = self._detect_context_type(context)

        # Build search query from context
        query = self._build_query(context, context_type)

        # Search for matching snippets
        search_results = self._search.search(query, snippets, language, limit=limit * 2)

        for snippet, score in search_results[:limit]:
            reason = self._generate_reason(snippet, context_type, query)
            match_type = "semantic" if context_type else "keyword"

            suggestions.append(SnippetSuggestion(
                snippet=snippet,
                relevance_score=min(score / 100, 1.0),
                reason=reason,
                match_type=match_type,
            ))

        return suggestions

    def _detect_context_type(self, context: str) -> Optional[str]:
        """Detect the type of context."""
        for ctx_type, patterns in self._context_patterns.items():
            if any(re.search(p, context, re.IGNORECASE) for p in patterns):
                return ctx_type
        return None

    def _build_query(self, context: str, context_type: Optional[str]) -> str:
        """Build search query from context."""
        # Extract relevant identifiers
        identifiers = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', context)

        # Filter common keywords
        common = {"def", "class", "if", "else", "for", "while", "return",
                  "import", "from", "const", "let", "var", "function"}
        relevant = [w for w in identifiers if w.lower() not in common and len(w) > 2]

        query_parts = relevant[:5]  # Use top 5 identifiers

        if context_type:
            query_parts.append(context_type.replace("_", " "))

        return " ".join(query_parts)

    def _generate_reason(
        self,
        snippet: Snippet,
        context_type: Optional[str],
        query: str,
    ) -> str:
        """Generate reason for suggestion."""
        if context_type:
            return f"Matches {context_type.replace('_', ' ')} pattern"
        if snippet.quality_score > 80:
            return "High quality, frequently used snippet"
        return f"Matches keywords: {query[:50]}"


class SnippetManager:
    """
    Main snippet manager.
    """

    def __init__(self, storage_path: str = "./snippet_library"):
        self._repository = SnippetRepository(storage_path)
        self._search = SnippetSearchEngine()
        self._tagger = SnippetTagger()
        self._suggester = ContextAwareSuggester(self._search)

        self._usage_log: List[SnippetUsage] = []
        self._initialize_sample_snippets()

    def _initialize_sample_snippets(self):
        """Initialize with sample snippets."""
        if self._repository.list_all():
            return  # Already has snippets

        samples = [
            {
                "title": "Python Singleton Pattern",
                "code": '''class Singleton:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance''',
                "description": "Thread-safe singleton pattern implementation in Python",
                "language": SnippetLanguage.PYTHON,
                "category": SnippetCategory.DESIGN_PATTERN,
                "tags": ["singleton", "design-pattern", "creational"],
            },
            {
                "title": "Async Fetch with Error Handling",
                "code": '''async function fetchData(url) {
  try {
    const response = await fetch(url);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return await response.json();
  } catch (error) {
    console.error('Fetch error:', error);
    throw error;
  }
}''',
                "description": "Async fetch wrapper with proper error handling",
                "language": SnippetLanguage.JAVASCRIPT,
                "category": SnippetCategory.API,
                "tags": ["fetch", "async", "error-handling", "api"],
            },
            {
                "title": "SQL Pagination Query",
                "code": '''SELECT *
FROM users
WHERE active = true
ORDER BY created_at DESC
LIMIT :limit OFFSET :offset;''',
                "description": "Paginated query with offset-based pagination",
                "language": SnippetLanguage.SQL,
                "category": SnippetCategory.DATABASE,
                "tags": ["pagination", "query", "database"],
            },
            {
                "title": "Python Retry Decorator",
                "code": '''import functools
import time

def retry(max_attempts=3, delay=1):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            attempts = 0
            while attempts < max_attempts:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempts += 1
                    if attempts == max_attempts:
                        raise
                    time.sleep(delay)
        return wrapper
    return decorator''',
                "description": "Retry decorator with configurable attempts and delay",
                "language": SnippetLanguage.PYTHON,
                "category": SnippetCategory.UTILITY,
                "tags": ["retry", "decorator", "error-handling"],
            },
            {
                "title": "TypeScript Generic API Response",
                "code": '''interface ApiResponse<T> {
  data: T;
  status: number;
  message: string;
  timestamp: Date;
}

function createResponse<T>(data: T, status = 200): ApiResponse<T> {
  return {
    data,
    status,
    message: status === 200 ? 'Success' : 'Error',
    timestamp: new Date(),
  };
}''',
                "description": "Generic API response wrapper with TypeScript",
                "language": SnippetLanguage.TYPESCRIPT,
                "category": SnippetCategory.API,
                "tags": ["api", "generic", "response", "typescript"],
            },
        ]

        for sample in samples:
            self._repository.create(
                title=sample["title"],
                code=sample["code"],
                description=sample["description"],
                author="system",
                language=sample["language"],
                category=sample["category"],
                tags=sample["tags"],
            )

    def create_snippet(
        self,
        title: str,
        code: str,
        description: str,
        author: str,
        language: Optional[SnippetLanguage] = None,
        category: Optional[SnippetCategory] = None,
        tags: Optional[List[str]] = None,
    ) -> Snippet:
        """Create a new snippet."""
        return self._repository.create(
            title=title,
            code=code,
            description=description,
            author=author,
            language=language,
            category=category,
            tags=tags,
        )

    def update_snippet(
        self,
        snippet_id: str,
        code: str,
        description: str,
        updated_by: str,
        change_notes: str = "",
    ) -> Optional[Snippet]:
        """Update a snippet."""
        return self._repository.update(snippet_id, code, description, updated_by, change_notes)

    def get_snippet(self, snippet_id: str) -> Optional[Snippet]:
        """Get a snippet by ID."""
        return self._repository.get(snippet_id)

    def delete_snippet(self, snippet_id: str) -> bool:
        """Delete a snippet."""
        return self._repository.delete(snippet_id)

    def search(
        self,
        query: str,
        language: Optional[SnippetLanguage] = None,
        category: Optional[SnippetCategory] = None,
        limit: int = 10,
    ) -> List[Tuple[Snippet, float]]:
        """Search for snippets."""
        snippets = self._repository.list_all()
        return self._search.search(query, snippets, language, category, limit)

    def get_suggestions(
        self,
        context: str,
        language: Optional[SnippetLanguage] = None,
        limit: int = 5,
    ) -> List[SnippetSuggestion]:
        """Get context-aware suggestions."""
        snippets = self._repository.list_all()
        return self._suggester.suggest_for_context(context, snippets, language=language, limit=limit)

    def record_usage(
        self,
        snippet_id: str,
        user_id: str,
        context: str,
        file_path: Optional[str] = None,
    ):
        """Record snippet usage."""
        usage = SnippetUsage(
            snippet_id=snippet_id,
            user_id=user_id,
            context=context,
            file_path=file_path,
        )
        self._usage_log.append(usage)

        # Update snippet usage count
        snippet = self._repository.get(snippet_id)
        if snippet:
            snippet.usage_count += 1

    def rate_snippet(self, snippet_id: str, rating: float) -> bool:
        """Rate a snippet (1-5)."""
        snippet = self._repository.get(snippet_id)
        if not snippet:
            return False

        rating = max(1.0, min(5.0, rating))

        # Update running average
        total = snippet.rating * snippet.rating_count + rating
        snippet.rating_count += 1
        snippet.rating = total / snippet.rating_count

        return True

    def get_popular_snippets(self, limit: int = 10) -> List[Snippet]:
        """Get most popular snippets."""
        snippets = self._repository.list_all()
        snippets.sort(key=lambda s: s.usage_count, reverse=True)
        return snippets[:limit]

    def get_by_language(self, language: SnippetLanguage) -> List[Snippet]:
        """Get snippets by language."""
        return [s for s in self._repository.list_all() if s.language == language]

    def get_by_category(self, category: SnippetCategory) -> List[Snippet]:
        """Get snippets by category."""
        return [s for s in self._repository.list_all() if s.category == category]

    def find_similar(self, snippet_id: str, limit: int = 5) -> List[Snippet]:
        """Find snippets similar to given one."""
        snippet = self._repository.get(snippet_id)
        if not snippet:
            return []

        all_snippets = self._repository.list_all()
        return self._search.find_similar(snippet, all_snippets, limit)

    def get_version_history(self, snippet_id: str) -> List[SnippetVersion]:
        """Get version history for a snippet."""
        snippet = self._repository.get(snippet_id)
        if not snippet:
            return []
        return snippet.versions

    def get_diff(self, snippet_id: str, v1: int, v2: int) -> Optional[str]:
        """Get diff between two versions."""
        return self._repository.get_diff(snippet_id, v1, v2)

    def get_stats(self) -> Dict[str, Any]:
        """Get snippet library statistics."""
        snippets = self._repository.list_all()

        by_language = {}
        for lang in SnippetLanguage:
            count = len([s for s in snippets if s.language == lang])
            if count > 0:
                by_language[lang.value] = count

        by_category = {}
        for cat in SnippetCategory:
            count = len([s for s in snippets if s.category == cat])
            if count > 0:
                by_category[cat.value] = count

        return {
            "total_snippets": len(snippets),
            "by_language": by_language,
            "by_category": by_category,
            "total_usage": sum(s.usage_count for s in snippets),
            "verified_snippets": len([s for s in snippets if s.is_verified]),
        }


# Global snippet manager instance
snippet_manager = SnippetManager()
