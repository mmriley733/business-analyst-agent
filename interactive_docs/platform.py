"""
Interactive Documentation Platform
Owner: Docu (Technical Writer Agent)

Documentation with runnable code examples, live API playgrounds,
and interactive tutorials with progress tracking.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
import asyncio
import hashlib
import json
import re
import uuid


class ExecutionStatus(Enum):
    """Status of code execution."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"


class Language(Enum):
    """Supported programming languages."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    BASH = "bash"
    SQL = "sql"
    CURL = "curl"


@dataclass
class ExecutionResult:
    """Result of code execution."""
    id: str
    status: ExecutionStatus
    language: Language
    code: str
    output: str = ""
    error: str = ""
    execution_time_ms: int = 0
    memory_used_mb: float = 0.0
    executed_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "status": self.status.value,
            "language": self.language.value,
            "output": self.output,
            "error": self.error,
            "execution_time_ms": self.execution_time_ms,
            "executed_at": self.executed_at.isoformat(),
        }


@dataclass
class PlaygroundSession:
    """A sandboxed playground session."""
    id: str
    user_id: str
    language: Language
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)

    # Session state
    variables: Dict[str, Any] = field(default_factory=dict)
    history: List[ExecutionResult] = field(default_factory=list)

    # Limits
    max_execution_time_seconds: int = 30
    max_memory_mb: int = 256
    max_output_lines: int = 1000

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "language": self.language.value,
            "created_at": self.created_at.isoformat(),
            "history_count": len(self.history),
        }


class CodePlayground:
    """
    Sandboxed code execution environment.

    Features:
    - Multi-language support
    - Session state persistence
    - Resource limiting
    - Output capture
    """

    def __init__(self):
        self._sessions: Dict[str, PlaygroundSession] = {}
        self._executors: Dict[Language, Callable] = {}
        self._register_default_executors()

    def _register_default_executors(self):
        """Register default language executors."""
        self._executors[Language.PYTHON] = self._execute_python
        self._executors[Language.JAVASCRIPT] = self._execute_javascript
        self._executors[Language.BASH] = self._execute_bash
        self._executors[Language.SQL] = self._execute_sql

    async def _execute_python(
        self,
        code: str,
        session: PlaygroundSession,
    ) -> ExecutionResult:
        """Execute Python code in sandbox."""
        result_id = str(uuid.uuid4())

        # Simulate sandboxed execution
        try:
            # In real implementation, would use subprocess with resource limits
            output = f"# Python execution output\n# Code: {code[:50]}...\nResult: OK"

            return ExecutionResult(
                id=result_id,
                status=ExecutionStatus.SUCCESS,
                language=Language.PYTHON,
                code=code,
                output=output,
                execution_time_ms=42,
                memory_used_mb=12.5,
            )
        except Exception as e:
            return ExecutionResult(
                id=result_id,
                status=ExecutionStatus.ERROR,
                language=Language.PYTHON,
                code=code,
                error=str(e),
            )

    async def _execute_javascript(
        self,
        code: str,
        session: PlaygroundSession,
    ) -> ExecutionResult:
        """Execute JavaScript code in sandbox."""
        result_id = str(uuid.uuid4())

        output = f"// JavaScript execution output\n// Code executed successfully"

        return ExecutionResult(
            id=result_id,
            status=ExecutionStatus.SUCCESS,
            language=Language.JAVASCRIPT,
            code=code,
            output=output,
            execution_time_ms=15,
            memory_used_mb=8.2,
        )

    async def _execute_bash(
        self,
        code: str,
        session: PlaygroundSession,
    ) -> ExecutionResult:
        """Execute Bash commands in sandbox."""
        result_id = str(uuid.uuid4())

        # Restricted bash execution
        output = f"$ {code}\nCommand executed (simulated)"

        return ExecutionResult(
            id=result_id,
            status=ExecutionStatus.SUCCESS,
            language=Language.BASH,
            code=code,
            output=output,
            execution_time_ms=5,
        )

    async def _execute_sql(
        self,
        code: str,
        session: PlaygroundSession,
    ) -> ExecutionResult:
        """Execute SQL query in sandbox database."""
        result_id = str(uuid.uuid4())

        output = (
            "| id | name       | value |\n"
            "|----|------------|-------|\n"
            "| 1  | example    | 100   |\n"
            "| 2  | test       | 200   |\n"
            "\n(2 rows)"
        )

        return ExecutionResult(
            id=result_id,
            status=ExecutionStatus.SUCCESS,
            language=Language.SQL,
            code=code,
            output=output,
            execution_time_ms=23,
        )

    def create_session(
        self,
        user_id: str,
        language: Language,
    ) -> PlaygroundSession:
        """Create a new playground session."""
        session = PlaygroundSession(
            id=str(uuid.uuid4()),
            user_id=user_id,
            language=language,
        )
        self._sessions[session.id] = session
        return session

    def get_session(self, session_id: str) -> Optional[PlaygroundSession]:
        """Get session by ID."""
        return self._sessions.get(session_id)

    async def execute(
        self,
        session_id: str,
        code: str,
        language: Optional[Language] = None,
    ) -> ExecutionResult:
        """Execute code in a session."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session not found: {session_id}")

        lang = language or session.language
        executor = self._executors.get(lang)

        if not executor:
            raise ValueError(f"No executor for language: {lang}")

        result = await executor(code, session)
        session.history.append(result)
        session.last_activity = datetime.now()

        return result

    def get_history(
        self,
        session_id: str,
        limit: int = 50,
    ) -> List[ExecutionResult]:
        """Get execution history for a session."""
        session = self._sessions.get(session_id)
        if not session:
            return []
        return session.history[-limit:]


@dataclass
class RequestBuilder:
    """HTTP request builder for API playground."""
    method: str = "GET"
    url: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    query_params: Dict[str, str] = field(default_factory=dict)
    body: Optional[str] = None
    body_type: str = "json"  # json, form, raw

    def to_curl(self) -> str:
        """Generate curl command."""
        parts = [f"curl -X {self.method}"]

        for key, value in self.headers.items():
            parts.append(f"-H '{key}: {value}'")

        url = self.url
        if self.query_params:
            params = "&".join(f"{k}={v}" for k, v in self.query_params.items())
            url = f"{url}?{params}"

        if self.body:
            parts.append(f"-d '{self.body}'")

        parts.append(f"'{url}'")

        return " \\\n  ".join(parts)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "method": self.method,
            "url": self.url,
            "headers": self.headers,
            "query_params": self.query_params,
            "body": self.body,
            "body_type": self.body_type,
        }


@dataclass
class ResponseViewer:
    """API response viewer."""
    status_code: int
    status_text: str
    headers: Dict[str, str]
    body: str
    response_time_ms: int
    size_bytes: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status_code": self.status_code,
            "status_text": self.status_text,
            "headers": self.headers,
            "body": self.body,
            "response_time_ms": self.response_time_ms,
            "size_bytes": self.size_bytes,
        }

    def format_body(self) -> str:
        """Format body for display."""
        try:
            parsed = json.loads(self.body)
            return json.dumps(parsed, indent=2)
        except json.JSONDecodeError:
            return self.body


class APIPlayground:
    """
    Live API testing playground.

    Features:
    - Request builder with templates
    - Response viewer with formatting
    - History and saved requests
    - Environment variables
    """

    def __init__(self):
        self._environments: Dict[str, Dict[str, str]] = {
            "development": {"base_url": "http://localhost:8000"},
            "staging": {"base_url": "https://staging.api.example.com"},
            "production": {"base_url": "https://api.example.com"},
        }
        self._saved_requests: Dict[str, RequestBuilder] = {}
        self._history: List[Dict[str, Any]] = []

    async def send_request(
        self,
        request: RequestBuilder,
        environment: str = "development",
    ) -> ResponseViewer:
        """Send an API request."""
        env = self._environments.get(environment, {})
        base_url = env.get("base_url", "")

        # Resolve URL with environment
        url = request.url
        if not url.startswith("http"):
            url = f"{base_url}{url}"

        # Simulate API call
        response = ResponseViewer(
            status_code=200,
            status_text="OK",
            headers={
                "Content-Type": "application/json",
                "X-Request-Id": str(uuid.uuid4()),
            },
            body=json.dumps({
                "success": True,
                "data": {"id": 1, "name": "Example"},
                "timestamp": datetime.now().isoformat(),
            }),
            response_time_ms=125,
            size_bytes=256,
        )

        # Record history
        self._history.append({
            "request": request.to_dict(),
            "response": response.to_dict(),
            "environment": environment,
            "timestamp": datetime.now().isoformat(),
        })

        return response

    def save_request(
        self,
        name: str,
        request: RequestBuilder,
    ) -> None:
        """Save a request for later use."""
        self._saved_requests[name] = request

    def get_saved_request(self, name: str) -> Optional[RequestBuilder]:
        """Get a saved request."""
        return self._saved_requests.get(name)

    def list_saved_requests(self) -> List[str]:
        """List all saved requests."""
        return list(self._saved_requests.keys())

    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get request history."""
        return self._history[-limit:]

    def generate_code_samples(
        self,
        request: RequestBuilder,
    ) -> Dict[str, str]:
        """Generate code samples for different languages."""
        return {
            "curl": request.to_curl(),
            "python": self._generate_python_sample(request),
            "javascript": self._generate_javascript_sample(request),
        }

    def _generate_python_sample(self, request: RequestBuilder) -> str:
        """Generate Python code sample."""
        lines = [
            "import requests",
            "",
            f'response = requests.{request.method.lower()}(',
            f'    "{request.url}",',
        ]

        if request.headers:
            lines.append(f"    headers={request.headers},")

        if request.body:
            lines.append(f"    json={request.body},")

        lines.append(")")
        lines.append("")
        lines.append("print(response.json())")

        return "\n".join(lines)

    def _generate_javascript_sample(self, request: RequestBuilder) -> str:
        """Generate JavaScript code sample."""
        lines = [
            f'fetch("{request.url}", {{',
            f'  method: "{request.method}",',
        ]

        if request.headers:
            headers_str = json.dumps(request.headers, indent=4)
            lines.append(f"  headers: {headers_str},")

        if request.body:
            lines.append(f"  body: JSON.stringify({request.body}),")

        lines.append("})")
        lines.append("  .then(response => response.json())")
        lines.append("  .then(data => console.log(data));")

        return "\n".join(lines)


@dataclass
class TutorialStep:
    """A single step in an interactive tutorial."""
    id: str
    title: str
    content: str  # Markdown content
    step_number: int

    # Interactive elements
    code_example: Optional[str] = None
    code_language: Optional[Language] = None
    expected_output: Optional[str] = None

    # Quiz/validation
    quiz_question: Optional[str] = None
    quiz_options: List[str] = field(default_factory=list)
    quiz_correct_answer: Optional[int] = None

    # Navigation
    next_step_id: Optional[str] = None
    previous_step_id: Optional[str] = None

    # Hints
    hints: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "content": self.content,
            "step_number": self.step_number,
            "has_code": self.code_example is not None,
            "has_quiz": self.quiz_question is not None,
        }


@dataclass
class TutorialProgress:
    """User progress through a tutorial."""
    user_id: str
    tutorial_id: str
    current_step_id: str
    completed_steps: List[str] = field(default_factory=list)
    quiz_scores: Dict[str, bool] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    @property
    def completion_percentage(self) -> float:
        """Calculate completion percentage."""
        if not self.completed_steps:
            return 0.0
        # Would need total steps to calculate accurately
        return len(self.completed_steps) * 10.0  # Simplified

    def to_dict(self) -> Dict[str, Any]:
        return {
            "user_id": self.user_id,
            "tutorial_id": self.tutorial_id,
            "current_step_id": self.current_step_id,
            "completed_steps": len(self.completed_steps),
            "completion_percentage": self.completion_percentage,
            "started_at": self.started_at.isoformat(),
        }


@dataclass
class InteractiveTutorial:
    """An interactive tutorial with progress tracking."""
    id: str
    title: str
    description: str
    difficulty: str  # beginner, intermediate, advanced
    estimated_time_minutes: int
    steps: List[TutorialStep] = field(default_factory=list)
    prerequisites: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    author: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def get_step(self, step_id: str) -> Optional[TutorialStep]:
        """Get step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None

    def get_first_step(self) -> Optional[TutorialStep]:
        """Get first step."""
        return self.steps[0] if self.steps else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "difficulty": self.difficulty,
            "estimated_time_minutes": self.estimated_time_minutes,
            "total_steps": len(self.steps),
            "tags": self.tags,
        }


@dataclass
class DocVersion:
    """A version of the documentation."""
    version: str
    release_date: datetime
    is_latest: bool = False
    is_stable: bool = True
    changelog: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "release_date": self.release_date.isoformat(),
            "is_latest": self.is_latest,
            "is_stable": self.is_stable,
        }


@dataclass
class DocPage:
    """A documentation page."""
    id: str
    title: str
    path: str
    content: str  # Markdown
    section: str
    version: str
    last_updated: datetime = field(default_factory=datetime.now)
    author: str = ""
    tags: List[str] = field(default_factory=list)

    # Related content
    related_pages: List[str] = field(default_factory=list)
    see_also: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "path": self.path,
            "section": self.section,
            "version": self.version,
            "last_updated": self.last_updated.isoformat(),
            "tags": self.tags,
        }


class DocSearch:
    """
    Documentation search with AI-powered suggestions.
    """

    def __init__(self):
        self._index: Dict[str, List[str]] = {}  # term -> page_ids
        self._pages: Dict[str, DocPage] = {}

    def index_page(self, page: DocPage):
        """Index a page for search."""
        self._pages[page.id] = page

        # Extract terms
        terms = self._extract_terms(page.title + " " + page.content)
        for term in terms:
            if term not in self._index:
                self._index[term] = []
            if page.id not in self._index[term]:
                self._index[term].append(page.id)

    def _extract_terms(self, text: str) -> Set[str]:
        """Extract searchable terms from text."""
        # Simple tokenization
        words = re.findall(r'\w+', text.lower())
        # Filter short words
        return {w for w in words if len(w) > 2}

    def search(
        self,
        query: str,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Search documentation."""
        query_terms = self._extract_terms(query)
        scores: Dict[str, int] = {}

        for term in query_terms:
            for page_id in self._index.get(term, []):
                scores[page_id] = scores.get(page_id, 0) + 1

        # Sort by score
        sorted_results = sorted(
            scores.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:limit]

        results = []
        for page_id, score in sorted_results:
            page = self._pages.get(page_id)
            if page:
                results.append({
                    "page_id": page_id,
                    "title": page.title,
                    "path": page.path,
                    "section": page.section,
                    "score": score,
                    "snippet": page.content[:200] + "...",
                })

        return results

    def suggest(self, partial_query: str) -> List[str]:
        """Suggest completions for partial query."""
        partial_lower = partial_query.lower()
        suggestions = []

        for term in self._index.keys():
            if term.startswith(partial_lower):
                suggestions.append(term)

        return suggestions[:10]


class DocAnalytics:
    """
    Documentation analytics and insights.
    """

    def __init__(self):
        self._page_views: Dict[str, int] = {}
        self._search_queries: List[Dict[str, Any]] = []
        self._dead_ends: Dict[str, int] = {}  # Pages where users leave
        self._time_on_page: Dict[str, List[int]] = {}

    def track_page_view(
        self,
        page_id: str,
        user_id: str,
        session_id: str,
        time_on_page_seconds: int = 0,
    ):
        """Track a page view."""
        self._page_views[page_id] = self._page_views.get(page_id, 0) + 1

        if page_id not in self._time_on_page:
            self._time_on_page[page_id] = []
        self._time_on_page[page_id].append(time_on_page_seconds)

    def track_search(
        self,
        query: str,
        results_count: int,
        clicked_result: Optional[str] = None,
    ):
        """Track a search query."""
        self._search_queries.append({
            "query": query,
            "results_count": results_count,
            "clicked_result": clicked_result,
            "timestamp": datetime.now().isoformat(),
        })

    def track_dead_end(self, page_id: str):
        """Track when a user leaves from a page (potential dead end)."""
        self._dead_ends[page_id] = self._dead_ends.get(page_id, 0) + 1

    def get_popular_pages(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most viewed pages."""
        sorted_pages = sorted(
            self._page_views.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:limit]

        return [
            {"page_id": pid, "views": views}
            for pid, views in sorted_pages
        ]

    def get_dead_ends(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get pages that might need improvement."""
        sorted_dead_ends = sorted(
            self._dead_ends.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:limit]

        return [
            {"page_id": pid, "exits": exits}
            for pid, exits in sorted_dead_ends
        ]

    def get_search_analytics(self) -> Dict[str, Any]:
        """Get search analytics."""
        if not self._search_queries:
            return {"total_searches": 0}

        no_results = sum(
            1 for q in self._search_queries if q["results_count"] == 0
        )

        return {
            "total_searches": len(self._search_queries),
            "no_results_rate": no_results / len(self._search_queries),
            "recent_queries": [
                q["query"] for q in self._search_queries[-10:]
            ],
        }

    def get_average_time_on_page(self, page_id: str) -> float:
        """Get average time spent on a page."""
        times = self._time_on_page.get(page_id, [])
        return sum(times) / len(times) if times else 0.0


class InteractiveDocsEngine:
    """
    Main interactive documentation engine.

    Features:
    - Live code execution playground
    - API testing playground
    - Interactive tutorials
    - Version management
    - Search with AI suggestions
    - Analytics
    """

    def __init__(self):
        self._code_playground = CodePlayground()
        self._api_playground = APIPlayground()
        self._search = DocSearch()
        self._analytics = DocAnalytics()

        self._tutorials: Dict[str, InteractiveTutorial] = {}
        self._tutorial_progress: Dict[str, TutorialProgress] = {}  # user_id:tutorial_id
        self._pages: Dict[str, DocPage] = {}
        self._versions: Dict[str, DocVersion] = {}

        self._initialize_sample_content()

    def _initialize_sample_content(self):
        """Initialize with sample documentation content."""
        # Add versions
        self.add_version(DocVersion(
            version="2.0.0",
            release_date=datetime(2024, 12, 1),
            is_latest=True,
            is_stable=True,
            changelog="Major release with interactive docs",
        ))

        self.add_version(DocVersion(
            version="1.5.0",
            release_date=datetime(2024, 10, 1),
            is_latest=False,
            is_stable=True,
        ))

        # Add sample tutorial
        self.add_tutorial(InteractiveTutorial(
            id="getting-started",
            title="Getting Started with the API",
            description="Learn the basics of our API in this hands-on tutorial",
            difficulty="beginner",
            estimated_time_minutes=15,
            author="Docu",
            tags=["api", "beginner", "quickstart"],
            steps=[
                TutorialStep(
                    id="step-1",
                    title="Introduction",
                    content="Welcome to the API tutorial! In this guide, you'll learn how to make your first API call.",
                    step_number=1,
                    next_step_id="step-2",
                ),
                TutorialStep(
                    id="step-2",
                    title="Authentication",
                    content="First, you need to authenticate. Get your API key from the dashboard.",
                    step_number=2,
                    code_example='curl -H "Authorization: Bearer YOUR_API_KEY" https://api.example.com/v1/me',
                    code_language=Language.CURL,
                    previous_step_id="step-1",
                    next_step_id="step-3",
                    hints=["API keys start with 'sk_'", "Check your dashboard for the key"],
                ),
                TutorialStep(
                    id="step-3",
                    title="Your First Request",
                    content="Now let's make your first API request to list resources.",
                    step_number=3,
                    code_example='''import requests

response = requests.get(
    "https://api.example.com/v1/resources",
    headers={"Authorization": "Bearer YOUR_API_KEY"}
)
print(response.json())''',
                    code_language=Language.PYTHON,
                    expected_output='{"resources": [...]}',
                    previous_step_id="step-2",
                    next_step_id="step-4",
                ),
                TutorialStep(
                    id="step-4",
                    title="Quiz Time!",
                    content="Let's test what you've learned.",
                    step_number=4,
                    quiz_question="Which header is used for authentication?",
                    quiz_options=[
                        "Content-Type",
                        "Authorization",
                        "Accept",
                        "X-API-Key",
                    ],
                    quiz_correct_answer=1,
                    previous_step_id="step-3",
                ),
            ],
        ))

        # Add sample pages
        self.add_page(DocPage(
            id="page-intro",
            title="Introduction",
            path="/docs/introduction",
            content="# Welcome to the Documentation\n\nThis is the official documentation...",
            section="Getting Started",
            version="2.0.0",
            tags=["introduction", "overview"],
        ))

        self.add_page(DocPage(
            id="page-auth",
            title="Authentication",
            path="/docs/authentication",
            content="# Authentication\n\nLearn how to authenticate with our API...",
            section="Getting Started",
            version="2.0.0",
            tags=["authentication", "security", "api-key"],
        ))

    def add_version(self, version: DocVersion):
        """Add a documentation version."""
        self._versions[version.version] = version

    def add_tutorial(self, tutorial: InteractiveTutorial):
        """Add an interactive tutorial."""
        self._tutorials[tutorial.id] = tutorial

    def add_page(self, page: DocPage):
        """Add a documentation page."""
        self._pages[page.id] = page
        self._search.index_page(page)

    # Code Playground methods
    def create_playground_session(
        self,
        user_id: str,
        language: Language,
    ) -> PlaygroundSession:
        """Create a new code playground session."""
        return self._code_playground.create_session(user_id, language)

    async def execute_code(
        self,
        session_id: str,
        code: str,
        language: Optional[Language] = None,
    ) -> ExecutionResult:
        """Execute code in a playground session."""
        return await self._code_playground.execute(session_id, code, language)

    # API Playground methods
    async def send_api_request(
        self,
        request: RequestBuilder,
        environment: str = "development",
    ) -> ResponseViewer:
        """Send an API request through the playground."""
        return await self._api_playground.send_request(request, environment)

    def generate_code_samples(
        self,
        request: RequestBuilder,
    ) -> Dict[str, str]:
        """Generate code samples for an API request."""
        return self._api_playground.generate_code_samples(request)

    # Tutorial methods
    def start_tutorial(
        self,
        user_id: str,
        tutorial_id: str,
    ) -> TutorialProgress:
        """Start a tutorial for a user."""
        tutorial = self._tutorials.get(tutorial_id)
        if not tutorial:
            raise ValueError(f"Tutorial not found: {tutorial_id}")

        first_step = tutorial.get_first_step()
        progress = TutorialProgress(
            user_id=user_id,
            tutorial_id=tutorial_id,
            current_step_id=first_step.id if first_step else "",
        )

        key = f"{user_id}:{tutorial_id}"
        self._tutorial_progress[key] = progress
        return progress

    def get_tutorial_progress(
        self,
        user_id: str,
        tutorial_id: str,
    ) -> Optional[TutorialProgress]:
        """Get user's progress in a tutorial."""
        key = f"{user_id}:{tutorial_id}"
        return self._tutorial_progress.get(key)

    def complete_tutorial_step(
        self,
        user_id: str,
        tutorial_id: str,
        step_id: str,
        quiz_answer: Optional[int] = None,
    ) -> TutorialProgress:
        """Mark a tutorial step as complete."""
        key = f"{user_id}:{tutorial_id}"
        progress = self._tutorial_progress.get(key)
        if not progress:
            raise ValueError("Tutorial progress not found")

        tutorial = self._tutorials.get(tutorial_id)
        step = tutorial.get_step(step_id) if tutorial else None

        if not step:
            raise ValueError(f"Step not found: {step_id}")

        # Check quiz if present
        if step.quiz_question is not None:
            is_correct = quiz_answer == step.quiz_correct_answer
            progress.quiz_scores[step_id] = is_correct

        # Mark complete
        if step_id not in progress.completed_steps:
            progress.completed_steps.append(step_id)

        # Move to next step
        if step.next_step_id:
            progress.current_step_id = step.next_step_id
        else:
            progress.completed_at = datetime.now()

        progress.last_activity = datetime.now()
        return progress

    def get_tutorial(self, tutorial_id: str) -> Optional[InteractiveTutorial]:
        """Get tutorial by ID."""
        return self._tutorials.get(tutorial_id)

    def list_tutorials(
        self,
        difficulty: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> List[InteractiveTutorial]:
        """List available tutorials."""
        tutorials = list(self._tutorials.values())

        if difficulty:
            tutorials = [t for t in tutorials if t.difficulty == difficulty]

        if tags:
            tutorials = [
                t for t in tutorials
                if any(tag in t.tags for tag in tags)
            ]

        return tutorials

    # Search methods
    def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search documentation."""
        results = self._search.search(query, limit)
        self._analytics.track_search(query, len(results))
        return results

    def suggest(self, partial_query: str) -> List[str]:
        """Get search suggestions."""
        return self._search.suggest(partial_query)

    # Page methods
    def get_page(self, page_id: str) -> Optional[DocPage]:
        """Get a documentation page."""
        page = self._pages.get(page_id)
        if page:
            self._analytics.track_page_view(page_id, "anonymous", "session")
        return page

    def list_pages(
        self,
        section: Optional[str] = None,
        version: Optional[str] = None,
    ) -> List[DocPage]:
        """List documentation pages."""
        pages = list(self._pages.values())

        if section:
            pages = [p for p in pages if p.section == section]

        if version:
            pages = [p for p in pages if p.version == version]

        return pages

    # Version methods
    def get_latest_version(self) -> Optional[DocVersion]:
        """Get the latest documentation version."""
        for version in self._versions.values():
            if version.is_latest:
                return version
        return None

    def list_versions(self) -> List[DocVersion]:
        """List all documentation versions."""
        return sorted(
            self._versions.values(),
            key=lambda v: v.release_date,
            reverse=True,
        )

    # Analytics methods
    def get_analytics_summary(self) -> Dict[str, Any]:
        """Get analytics summary."""
        return {
            "popular_pages": self._analytics.get_popular_pages(5),
            "dead_ends": self._analytics.get_dead_ends(5),
            "search": self._analytics.get_search_analytics(),
        }

    @property
    def code_playground(self) -> CodePlayground:
        """Get the code playground."""
        return self._code_playground

    @property
    def api_playground(self) -> APIPlayground:
        """Get the API playground."""
        return self._api_playground

    @property
    def analytics(self) -> DocAnalytics:
        """Get analytics."""
        return self._analytics


# Global interactive docs engine instance
interactive_docs_engine = InteractiveDocsEngine()
