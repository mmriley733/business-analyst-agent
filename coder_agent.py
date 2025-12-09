#!/usr/bin/env python3
"""
Coder Agent - "Dev"

Dev is your disciplined, test-driven developer who writes quality code.
Follows strict TDD practices: writes tests first, then code to satisfy them.
Integrates with the roadmap to claim and complete work streams.

Personality: Methodical, quality-focused, believes in "red-green-refactor",
celebrates passing tests, never commits broken code.

Workflow:
1. Check roadmap for assigned or next unclaimed work stream
2. Claim the work stream and mark it in progress
3. For each phase:
   a. Write tests first (red)
   b. Write code to pass tests (green)
   c. Refactor if needed
4. Run all tests before committing
5. Commit with descriptive message
6. Write dev log entry
7. Update roadmap and mark complete
"""

AGENT_NAME = "Dev"
AGENT_ROLE = "Coder"

import os
import re
import subprocess
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Any


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class WorkStatus(Enum):
    """Status of work items."""
    NOT_STARTED = "⚪ Not Started"
    IN_PROGRESS = "🟡 In Progress"
    COMPLETE = "🟢 Complete"
    BLOCKED = "🔴 Blocked"


class TestStatus(Enum):
    """Status of test execution."""
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    SKIPPED = "skipped"


class TDDPhase(Enum):
    """TDD cycle phases."""
    RED = "red"       # Write failing test
    GREEN = "green"   # Write code to pass
    REFACTOR = "refactor"  # Clean up


# Supported test frameworks
TEST_FRAMEWORKS = {
    "pytest": {
        "command": "pytest",
        "args": ["-v", "--tb=short"],
        "pattern": "test_*.py",
    },
    "unittest": {
        "command": "python",
        "args": ["-m", "unittest", "discover"],
        "pattern": "test_*.py",
    },
    "jest": {
        "command": "npm",
        "args": ["test", "--"],
        "pattern": "*.test.js",
    },
    "go": {
        "command": "go",
        "args": ["test", "-v"],
        "pattern": "*_test.go",
    },
}

# Default paths
DEFAULT_ROADMAP_PATH = "plans/roadmap.md"
DEFAULT_DEV_LOG_PATH = "logs/dev_log.md"
DEFAULT_TEST_DIR = "tests"


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class WorkStream:
    """A work stream from the roadmap."""
    id: str
    title: str
    status: WorkStatus
    owner: str = ""
    tasks: List[str] = field(default_factory=list)
    depends_on: List[str] = field(default_factory=list)
    effort: str = "M"
    done_when: str = ""
    batch: int = 0
    phase: str = ""

    def is_claimable(self, completed: set) -> bool:
        """Check if work stream can be claimed."""
        if self.status != WorkStatus.NOT_STARTED:
            return False
        return all(dep in completed for dep in self.depends_on)


@dataclass
class TestResult:
    """Result of a test run."""
    framework: str
    total: int
    passed: int
    failed: int
    errors: int
    skipped: int
    duration: float
    output: str
    status: TestStatus
    failed_tests: List[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return self.failed == 0 and self.errors == 0


@dataclass
class DevLogEntry:
    """A development log entry."""
    timestamp: str
    work_stream: str
    phase: str
    summary: str
    tests_written: List[str] = field(default_factory=list)
    code_written: List[str] = field(default_factory=list)
    commits: List[str] = field(default_factory=list)
    notes: str = ""

    def to_markdown(self) -> str:
        """Format as markdown."""
        lines = [
            f"## {self.timestamp} - {self.work_stream}",
            f"**Phase:** {self.phase}",
            "",
            f"### Summary",
            self.summary,
            "",
        ]

        if self.tests_written:
            lines.append("### Tests Written")
            for test in self.tests_written:
                lines.append(f"- `{test}`")
            lines.append("")

        if self.code_written:
            lines.append("### Code Written")
            for code in self.code_written:
                lines.append(f"- `{code}`")
            lines.append("")

        if self.commits:
            lines.append("### Commits")
            for commit in self.commits:
                lines.append(f"- {commit}")
            lines.append("")

        if self.notes:
            lines.append("### Notes")
            lines.append(self.notes)
            lines.append("")

        lines.append("---")
        return "\n".join(lines)


@dataclass
class TDDCycle:
    """Tracks a TDD cycle."""
    feature: str
    test_file: str
    code_file: str
    phase: TDDPhase = TDDPhase.RED
    test_written: bool = False
    test_passing: bool = False
    code_written: bool = False
    refactored: bool = False

    def advance(self) -> Optional[TDDPhase]:
        """Advance to next phase if ready."""
        if self.phase == TDDPhase.RED and self.test_written:
            self.phase = TDDPhase.GREEN
            return TDDPhase.GREEN
        elif self.phase == TDDPhase.GREEN and self.test_passing:
            self.phase = TDDPhase.REFACTOR
            return TDDPhase.REFACTOR
        elif self.phase == TDDPhase.REFACTOR and self.refactored:
            return None  # Cycle complete
        return self.phase


# =============================================================================
# ROADMAP PARSER
# =============================================================================

class RoadmapParser:
    """Parse and update roadmap.md files."""

    def __init__(self, roadmap_path: str = DEFAULT_ROADMAP_PATH):
        self.roadmap_path = Path(roadmap_path)
        self.content = ""
        self.work_streams: List[WorkStream] = []

    def load(self) -> bool:
        """Load roadmap from file."""
        if not self.roadmap_path.exists():
            return False
        self.content = self.roadmap_path.read_text()
        self._parse()
        return True

    def _parse(self) -> None:
        """Parse roadmap content into work streams."""
        self.work_streams = []

        # Find all phases in the roadmap
        # Pattern: ### Phase X.X: Title
        phase_pattern = r'### Phase (\d+\.\d+): (.+?)(?=\n)'
        status_pattern = r'\*\*Status:\*\* (⚪ Not Started|🟡 In Progress|🟢 Complete|🔴 Blocked)'
        owner_pattern = r'\*\*Owner:\*\* (.+?)(?=\n)'
        depends_pattern = r'\*\*Depends On:\*\* (.+?)(?=\n)'
        tasks_pattern = r'- \[([ x])\] (.+?)(?=\n)'
        effort_pattern = r'\*\*Effort:\*\* ([SML])'
        done_when_pattern = r'\*\*Done When:\*\* (.+?)(?=\n)'

        # Find batch sections
        batch_pattern = r'## Batch (\d+)'
        batches = list(re.finditer(batch_pattern, self.content))

        for phase_match in re.finditer(phase_pattern, self.content):
            phase_id = phase_match.group(1)
            title = phase_match.group(2).strip()

            # Get section for this phase
            start = phase_match.end()
            next_phase = re.search(r'### Phase', self.content[start:])
            end = start + next_phase.start() if next_phase else len(self.content)
            section = self.content[start:end]

            # Parse status
            status_match = re.search(status_pattern, section)
            status = WorkStatus.NOT_STARTED
            if status_match:
                status_text = status_match.group(1)
                for ws in WorkStatus:
                    if ws.value == status_text:
                        status = ws
                        break

            # Parse owner
            owner_match = re.search(owner_pattern, section)
            owner = owner_match.group(1).strip() if owner_match else ""

            # Parse dependencies
            depends_match = re.search(depends_pattern, section)
            depends = []
            if depends_match:
                depends = [d.strip() for d in depends_match.group(1).split(',')]

            # Parse tasks
            tasks = []
            for task_match in re.finditer(tasks_pattern, section):
                tasks.append(task_match.group(2).strip())

            # Parse effort
            effort_match = re.search(effort_pattern, section)
            effort = effort_match.group(1) if effort_match else "M"

            # Parse done when
            done_match = re.search(done_when_pattern, section)
            done_when = done_match.group(1).strip() if done_match else ""

            # Determine batch
            batch_num = 0
            for i, batch in enumerate(batches):
                if batch.start() < phase_match.start():
                    batch_num = int(batch.group(1))

            work_stream = WorkStream(
                id=phase_id,
                title=title,
                status=status,
                owner=owner,
                tasks=tasks,
                depends_on=depends,
                effort=effort,
                done_when=done_when,
                batch=batch_num,
                phase=f"Phase {phase_id}",
            )
            self.work_streams.append(work_stream)

    def get_completed_ids(self) -> set:
        """Get IDs of completed work streams."""
        return {ws.id for ws in self.work_streams if ws.status == WorkStatus.COMPLETE}

    def find_assigned(self, agent_name: str) -> Optional[WorkStream]:
        """Find work stream assigned to agent."""
        for ws in self.work_streams:
            if agent_name.lower() in ws.owner.lower() and ws.status == WorkStatus.IN_PROGRESS:
                return ws
        return None

    def find_next_claimable(self) -> Optional[WorkStream]:
        """Find next unclaimed work stream."""
        completed = self.get_completed_ids()
        for ws in self.work_streams:
            if ws.is_claimable(completed):
                return ws
        return None

    def claim_work_stream(self, work_stream_id: str, agent_name: str) -> bool:
        """Claim a work stream and update roadmap."""
        # Update status in content
        pattern = rf'(### Phase {re.escape(work_stream_id)}:.+?\n-\s*\*\*Status:\*\*\s*)⚪ Not Started'
        replacement = rf'\g<1>🟡 In Progress'
        new_content, count = re.subn(pattern, replacement, self.content, flags=re.DOTALL)

        if count == 0:
            return False

        # Add owner if not present
        owner_pattern = rf'(### Phase {re.escape(work_stream_id)}:.+?\n-\s*\*\*Status:\*\*[^\n]*)'
        owner_replacement = rf'\g<1>\n- **Owner:** {agent_name}'

        # Check if owner line already exists
        if f"Phase {work_stream_id}" in new_content:
            section_match = re.search(rf'### Phase {re.escape(work_stream_id)}:.+?(?=### Phase|\Z)', new_content, re.DOTALL)
            if section_match and "**Owner:**" not in section_match.group(0):
                new_content = re.sub(owner_pattern, owner_replacement, new_content)

        self.content = new_content
        self._save()
        self._parse()
        return True

    def complete_work_stream(self, work_stream_id: str) -> bool:
        """Mark a work stream as complete."""
        # Update status
        pattern = rf'(### Phase {re.escape(work_stream_id)}:.+?\n-\s*\*\*Status:\*\*\s*)🟡 In Progress'
        replacement = rf'\g<1>🟢 Complete'
        new_content, count = re.subn(pattern, replacement, self.content, flags=re.DOTALL)

        if count == 0:
            return False

        # Add completion date
        today = datetime.now().strftime("%Y-%m-%d")
        date_pattern = rf'(### Phase {re.escape(work_stream_id)}:.+?-\s*\*\*Effort:\*\*\s*[SML])'
        date_replacement = rf'\g<1>\n- **Completed:** {today}'

        section_match = re.search(rf'### Phase {re.escape(work_stream_id)}:.+?(?=### Phase|\Z)', new_content, re.DOTALL)
        if section_match and "**Completed:**" not in section_match.group(0):
            new_content = re.sub(date_pattern, date_replacement, new_content, flags=re.DOTALL)

        # Mark all tasks as complete
        section_start = new_content.find(f"### Phase {work_stream_id}:")
        if section_start != -1:
            section_end = new_content.find("### Phase", section_start + 1)
            if section_end == -1:
                section_end = len(new_content)
            section = new_content[section_start:section_end]
            updated_section = section.replace("- [ ]", "- [x]")
            new_content = new_content[:section_start] + updated_section + new_content[section_end:]

        self.content = new_content
        self._save()
        self._parse()
        return True

    def _save(self) -> None:
        """Save roadmap to file."""
        self.roadmap_path.parent.mkdir(parents=True, exist_ok=True)
        self.roadmap_path.write_text(self.content)


# =============================================================================
# TEST RUNNER
# =============================================================================

class TestRunner:
    """Run tests and collect results."""

    def __init__(self, framework: str = "pytest", test_dir: str = DEFAULT_TEST_DIR):
        self.framework = framework
        self.test_dir = Path(test_dir)
        self.config = TEST_FRAMEWORKS.get(framework, TEST_FRAMEWORKS["pytest"])

    def run(self, test_file: Optional[str] = None, verbose: bool = True) -> TestResult:
        """Run tests and return results."""
        cmd = [self.config["command"]] + self.config["args"]

        if test_file:
            cmd.append(test_file)
        elif self.test_dir.exists():
            cmd.append(str(self.test_dir))

        try:
            start_time = datetime.now()
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            duration = (datetime.now() - start_time).total_seconds()

            # Parse output
            output = result.stdout + result.stderr
            passed, failed, errors, skipped = self._parse_results(output)
            total = passed + failed + errors + skipped

            # Get failed test names
            failed_tests = self._extract_failed_tests(output)

            status = TestStatus.PASSED if failed == 0 and errors == 0 else TestStatus.FAILED

            return TestResult(
                framework=self.framework,
                total=total,
                passed=passed,
                failed=failed,
                errors=errors,
                skipped=skipped,
                duration=duration,
                output=output,
                status=status,
                failed_tests=failed_tests,
            )
        except subprocess.TimeoutExpired:
            return TestResult(
                framework=self.framework,
                total=0, passed=0, failed=0, errors=1, skipped=0,
                duration=300,
                output="Test execution timed out",
                status=TestStatus.ERROR,
            )
        except FileNotFoundError:
            return TestResult(
                framework=self.framework,
                total=0, passed=0, failed=0, errors=1, skipped=0,
                duration=0,
                output=f"Test framework '{self.framework}' not found",
                status=TestStatus.ERROR,
            )

    def _parse_results(self, output: str) -> Tuple[int, int, int, int]:
        """Parse test output for results."""
        passed = failed = errors = skipped = 0

        if self.framework == "pytest":
            # Pattern: "5 passed, 2 failed, 1 error, 3 skipped"
            match = re.search(r'(\d+) passed', output)
            if match:
                passed = int(match.group(1))
            match = re.search(r'(\d+) failed', output)
            if match:
                failed = int(match.group(1))
            match = re.search(r'(\d+) error', output)
            if match:
                errors = int(match.group(1))
            match = re.search(r'(\d+) skipped', output)
            if match:
                skipped = int(match.group(1))

        elif self.framework == "unittest":
            # Pattern: "Ran 10 tests in 0.5s" and "OK" or "FAILED (failures=2, errors=1)"
            match = re.search(r'Ran (\d+) test', output)
            if match:
                total = int(match.group(1))
                if "OK" in output:
                    passed = total
                else:
                    fail_match = re.search(r'failures=(\d+)', output)
                    err_match = re.search(r'errors=(\d+)', output)
                    if fail_match:
                        failed = int(fail_match.group(1))
                    if err_match:
                        errors = int(err_match.group(1))
                    passed = total - failed - errors

        return passed, failed, errors, skipped

    def _extract_failed_tests(self, output: str) -> List[str]:
        """Extract names of failed tests."""
        failed_tests = []

        if self.framework == "pytest":
            # Pattern: "FAILED test_file.py::test_name"
            for match in re.finditer(r'FAILED\s+(\S+::\S+)', output):
                failed_tests.append(match.group(1))

        return failed_tests


# =============================================================================
# DEV LOG
# =============================================================================

class DevLog:
    """Manage development log entries."""

    def __init__(self, log_path: str = DEFAULT_DEV_LOG_PATH):
        self.log_path = Path(log_path)
        self.entries: List[DevLogEntry] = []

    def load(self) -> bool:
        """Load existing log."""
        if not self.log_path.exists():
            return False
        # For now, we just append - could parse existing entries later
        return True

    def add_entry(self, entry: DevLogEntry) -> None:
        """Add a new log entry."""
        self.entries.append(entry)
        self._save(entry)

    def _save(self, entry: DevLogEntry) -> None:
        """Append entry to log file."""
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

        # Create header if file doesn't exist
        if not self.log_path.exists():
            header = "# Development Log\n\n> Automatic log of development activities by Dev (Coder Agent)\n\n---\n\n"
            self.log_path.write_text(header)

        # Append entry
        with open(self.log_path, "a") as f:
            f.write("\n" + entry.to_markdown() + "\n")


# =============================================================================
# GIT INTEGRATION
# =============================================================================

class GitIntegration:
    """Git operations for the coder agent."""

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path)

    def run_git(self, *args) -> Tuple[bool, str]:
        """Run a git command."""
        try:
            result = subprocess.run(
                ["git"] + list(args),
                capture_output=True,
                text=True,
                cwd=self.repo_path,
            )
            return result.returncode == 0, result.stdout + result.stderr
        except Exception as e:
            return False, str(e)

    def get_status(self) -> Tuple[List[str], List[str], List[str]]:
        """Get staged, modified, and untracked files."""
        staged = []
        modified = []
        untracked = []

        success, output = self.run_git("status", "--porcelain")
        if success:
            for line in output.strip().split("\n"):
                if not line:
                    continue
                status = line[:2]
                filename = line[3:].strip()

                if status[0] in "MADRC":
                    staged.append(filename)
                if status[1] in "MD":
                    modified.append(filename)
                if status == "??":
                    untracked.append(filename)

        return staged, modified, untracked

    def stage_files(self, files: List[str]) -> bool:
        """Stage specific files."""
        if not files:
            return True
        success, _ = self.run_git("add", *files)
        return success

    def commit(self, message: str, files: Optional[List[str]] = None) -> Tuple[bool, str]:
        """Commit with message, optionally staging specific files first."""
        if files:
            if not self.stage_files(files):
                return False, "Failed to stage files"

        # Use a temp file for commit message to handle multiline
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(message)
            msg_file = f.name

        try:
            success, output = self.run_git("commit", "-F", msg_file)
            return success, output
        finally:
            os.unlink(msg_file)

    def get_last_commit_hash(self) -> str:
        """Get the hash of the last commit."""
        success, output = self.run_git("rev-parse", "--short", "HEAD")
        return output.strip() if success else ""


# =============================================================================
# CODER AGENT
# =============================================================================

class CoderAgent:
    """
    The main coder agent that follows TDD practices.

    Workflow:
    1. Check roadmap for assigned/next work stream
    2. Claim work stream, mark in progress
    3. For each task:
       a. Write test (RED)
       b. Write code (GREEN)
       c. Refactor
    4. Run all tests
    5. Commit changes
    6. Write dev log
    7. Update roadmap, mark complete
    """

    def __init__(
        self,
        roadmap_path: str = DEFAULT_ROADMAP_PATH,
        dev_log_path: str = DEFAULT_DEV_LOG_PATH,
        test_dir: str = DEFAULT_TEST_DIR,
        test_framework: str = "pytest",
    ):
        self.roadmap = RoadmapParser(roadmap_path)
        self.dev_log = DevLog(dev_log_path)
        self.test_runner = TestRunner(test_framework, test_dir)
        self.git = GitIntegration()

        self.current_work_stream: Optional[WorkStream] = None
        self.tdd_cycles: List[TDDCycle] = []
        self.files_modified: List[str] = []
        self.tests_written: List[str] = []
        self.code_written: List[str] = []

    def find_work(self) -> Optional[WorkStream]:
        """Find assigned or next available work stream."""
        self.roadmap.load()

        # First check if already assigned
        assigned = self.roadmap.find_assigned(AGENT_NAME)
        if assigned:
            print(f"📋 Found assigned work stream: Phase {assigned.id}: {assigned.title}")
            return assigned

        # Find next claimable
        next_work = self.roadmap.find_next_claimable()
        if next_work:
            print(f"🔍 Found next claimable work stream: Phase {next_work.id}: {next_work.title}")
            return next_work

        print("✅ No work streams available - all complete or blocked!")
        return None

    def claim_work(self, work_stream: WorkStream) -> bool:
        """Claim a work stream and mark it in progress."""
        if work_stream.status == WorkStatus.IN_PROGRESS:
            print(f"📝 Work stream already in progress: Phase {work_stream.id}")
            self.current_work_stream = work_stream
            return True

        if self.roadmap.claim_work_stream(work_stream.id, AGENT_NAME):
            print(f"✅ Claimed work stream: Phase {work_stream.id}: {work_stream.title}")
            self.current_work_stream = work_stream
            return True

        print(f"❌ Failed to claim work stream: Phase {work_stream.id}")
        return False

    def start_tdd_cycle(self, feature: str, test_file: str, code_file: str) -> TDDCycle:
        """Start a new TDD cycle for a feature."""
        cycle = TDDCycle(
            feature=feature,
            test_file=test_file,
            code_file=code_file,
            phase=TDDPhase.RED,
        )
        self.tdd_cycles.append(cycle)
        print(f"\n🔴 Starting TDD cycle for: {feature}")
        print(f"   Test file: {test_file}")
        print(f"   Code file: {code_file}")
        return cycle

    def write_test(self, cycle: TDDCycle, test_code: str) -> bool:
        """Write test code (RED phase)."""
        if cycle.phase != TDDPhase.RED:
            print(f"⚠️  Not in RED phase, currently in {cycle.phase.value}")
            return False

        test_path = Path(cycle.test_file)
        test_path.parent.mkdir(parents=True, exist_ok=True)

        # Append to existing file or create new
        mode = "a" if test_path.exists() else "w"
        with open(test_path, mode) as f:
            if mode == "w":
                # Add imports for new test file
                f.write("import pytest\n\n")
            f.write(test_code + "\n\n")

        cycle.test_written = True
        self.tests_written.append(cycle.test_file)
        self.files_modified.append(cycle.test_file)

        print(f"📝 Wrote test to {cycle.test_file}")
        return True

    def run_tests(self, cycle: Optional[TDDCycle] = None) -> TestResult:
        """Run tests, optionally for a specific cycle."""
        test_file = cycle.test_file if cycle else None
        print(f"\n🧪 Running tests{f' for {test_file}' if test_file else ''}...")

        result = self.test_runner.run(test_file)

        # Display results
        if result.success:
            print(f"✅ All tests passed! ({result.passed} passed in {result.duration:.2f}s)")
        else:
            print(f"❌ Tests failed: {result.passed} passed, {result.failed} failed, {result.errors} errors")
            if result.failed_tests:
                print("   Failed tests:")
                for test in result.failed_tests:
                    print(f"   - {test}")

        return result

    def write_code(self, cycle: TDDCycle, code: str) -> bool:
        """Write implementation code (GREEN phase)."""
        if cycle.phase != TDDPhase.GREEN:
            print(f"⚠️  Not in GREEN phase, currently in {cycle.phase.value}")
            return False

        code_path = Path(cycle.code_file)
        code_path.parent.mkdir(parents=True, exist_ok=True)

        # Append to existing file or create new
        mode = "a" if code_path.exists() else "w"
        with open(code_path, mode) as f:
            f.write(code + "\n\n")

        cycle.code_written = True
        self.code_written.append(cycle.code_file)
        self.files_modified.append(cycle.code_file)

        print(f"📝 Wrote code to {cycle.code_file}")
        return True

    def verify_tests_pass(self, cycle: TDDCycle) -> bool:
        """Verify tests pass after writing code."""
        result = self.run_tests(cycle)

        if result.success:
            cycle.test_passing = True
            cycle.advance()  # Move to REFACTOR phase
            print(f"🟢 Tests passing! Moved to {cycle.phase.value} phase")
            return True

        print("❌ Tests still failing - continue writing code")
        return False

    def refactor(self, cycle: TDDCycle) -> bool:
        """Mark refactoring complete."""
        if cycle.phase != TDDPhase.REFACTOR:
            print(f"⚠️  Not in REFACTOR phase, currently in {cycle.phase.value}")
            return False

        cycle.refactored = True
        cycle.advance()
        print("🔄 Refactoring complete")
        return True

    def run_all_tests(self) -> TestResult:
        """Run all tests before committing."""
        print("\n" + "=" * 50)
        print("🧪 RUNNING ALL TESTS BEFORE COMMIT")
        print("=" * 50)

        result = self.test_runner.run()

        if result.success:
            print("\n✅ ALL TESTS PASSED - Safe to commit")
        else:
            print("\n❌ TESTS FAILING - DO NOT COMMIT")
            print("Fix all failing tests before proceeding!")

        return result

    def commit_changes(self, message: str) -> Tuple[bool, str]:
        """Commit all changes for the work stream."""
        # Deduplicate files
        files = list(set(self.files_modified))

        if not files:
            print("⚠️  No files to commit")
            return False, "No files to commit"

        # Run tests first
        result = self.run_all_tests()
        if not result.success:
            print("❌ Cannot commit - tests are failing!")
            return False, "Tests failing"

        # Format commit message
        full_message = f"""feat({self.current_work_stream.id if self.current_work_stream else 'dev'}): {message}

TDD Implementation:
- Tests written: {len(self.tests_written)}
- Code files: {len(self.code_written)}

Files changed:
{chr(10).join(f'- {f}' for f in files)}

🤖 Generated with TDD by {AGENT_NAME} (Coder Agent)
"""

        print(f"\n📦 Committing {len(files)} files...")
        success, output = self.git.commit(full_message, files)

        if success:
            commit_hash = self.git.get_last_commit_hash()
            print(f"✅ Committed successfully: {commit_hash}")
            return True, commit_hash
        else:
            print(f"❌ Commit failed: {output}")
            return False, output

    def write_dev_log(self, summary: str, notes: str = "") -> None:
        """Write a dev log entry for the completed work."""
        entry = DevLogEntry(
            timestamp=datetime.now().strftime("%Y-%m-%d %H:%M"),
            work_stream=f"Phase {self.current_work_stream.id}: {self.current_work_stream.title}" if self.current_work_stream else "Unknown",
            phase="Complete",
            summary=summary,
            tests_written=list(set(self.tests_written)),
            code_written=list(set(self.code_written)),
            commits=[self.git.get_last_commit_hash()],
            notes=notes,
        )

        self.dev_log.add_entry(entry)
        print(f"📓 Dev log entry written to {self.dev_log.log_path}")

    def complete_work(self) -> bool:
        """Mark work stream as complete in roadmap."""
        if not self.current_work_stream:
            print("⚠️  No current work stream to complete")
            return False

        if self.roadmap.complete_work_stream(self.current_work_stream.id):
            print(f"✅ Marked Phase {self.current_work_stream.id} as complete in roadmap")
            return True

        print(f"❌ Failed to update roadmap for Phase {self.current_work_stream.id}")
        return False

    def reset(self) -> None:
        """Reset agent state for new work stream."""
        self.current_work_stream = None
        self.tdd_cycles = []
        self.files_modified = []
        self.tests_written = []
        self.code_written = []

    # =========================================================================
    # HIGH-LEVEL WORKFLOW
    # =========================================================================

    def execute_workflow(self, dry_run: bool = False) -> bool:
        """
        Execute the full TDD workflow:
        1. Find work
        2. Claim it
        3. (TDD cycles done interactively)
        4. Run all tests
        5. Commit
        6. Dev log
        7. Update roadmap
        """
        print("\n" + "=" * 60)
        print(f"🤖 {AGENT_NAME} - Coder Agent - TDD Workflow")
        print("=" * 60)

        # Step 1: Find work
        work = self.find_work()
        if not work:
            return True  # No work is success

        # Step 2: Claim it
        if not dry_run:
            if not self.claim_work(work):
                return False
        else:
            print(f"[DRY RUN] Would claim: Phase {work.id}")
            self.current_work_stream = work

        print(f"\n📋 Work Stream: Phase {work.id}: {work.title}")
        print(f"   Tasks: {len(work.tasks)}")
        for i, task in enumerate(work.tasks, 1):
            print(f"   {i}. {task}")

        print("\n💡 TDD workflow ready. Use the following methods:")
        print("   1. agent.start_tdd_cycle(feature, test_file, code_file)")
        print("   2. agent.write_test(cycle, test_code)")
        print("   3. agent.run_tests(cycle)  # Verify test fails (RED)")
        print("   4. cycle.advance()  # Move to GREEN phase")
        print("   5. agent.write_code(cycle, code)")
        print("   6. agent.verify_tests_pass(cycle)  # Verify test passes (GREEN)")
        print("   7. agent.refactor(cycle)  # Optional cleanup")
        print("   8. Repeat for each feature...")
        print("   9. agent.finalize()  # Commit, log, complete")

        return True

    def finalize(self, summary: str, notes: str = "") -> bool:
        """Finalize work: run tests, commit, log, update roadmap."""
        print("\n" + "=" * 60)
        print("📦 FINALIZING WORK")
        print("=" * 60)

        # Step 1: Run all tests
        result = self.run_all_tests()
        if not result.success:
            print("\n❌ Cannot finalize - fix failing tests first!")
            return False

        # Step 2: Commit
        success, commit_result = self.commit_changes(summary)
        if not success:
            print(f"\n❌ Commit failed: {commit_result}")
            return False

        # Step 3: Dev log
        self.write_dev_log(summary, notes)

        # Step 4: Update roadmap
        self.complete_work()

        print("\n" + "=" * 60)
        print("✅ WORK COMPLETE!")
        print("=" * 60)

        return True


# =============================================================================
# CLI
# =============================================================================

def demo():
    """Demonstrate the coder agent workflow."""
    print("\n" + "=" * 60)
    print(f"🤖 {AGENT_NAME} - Coder Agent Demo")
    print("=" * 60)

    agent = CoderAgent()

    # Show workflow
    print("\n## TDD Workflow Overview")
    print("""
1. FIND WORK
   - Check roadmap for assigned work
   - Or claim next available work stream

2. CLAIM & START
   - Mark work stream as "In Progress"
   - Set owner to Dev (Coder Agent)

3. TDD CYCLES (for each feature/task)

   🔴 RED PHASE:
   - Write a failing test first
   - Test should define expected behavior
   - Run test to confirm it fails

   🟢 GREEN PHASE:
   - Write minimal code to pass the test
   - Focus on making test pass, not perfection
   - Run test to confirm it passes

   🔄 REFACTOR PHASE:
   - Clean up code while tests still pass
   - Remove duplication
   - Improve naming and structure

4. VALIDATE
   - Run ALL tests before committing
   - Fix any failures
   - Ensure no regressions

5. COMMIT
   - Stage only the files we worked on
   - Write descriptive commit message
   - Include TDD stats

6. LOG & COMPLETE
   - Write dev log entry
   - Update roadmap (mark complete)
   - Ready for next work stream
""")

    # Show test runner
    print("\n## Test Runner Demo")
    runner = TestRunner()
    print(f"Framework: {runner.framework}")
    print(f"Command: {runner.config['command']} {' '.join(runner.config['args'])}")

    # Show roadmap parser
    print("\n## Roadmap Integration")
    if agent.roadmap.load():
        print(f"Loaded roadmap from: {agent.roadmap.roadmap_path}")
        print(f"Work streams found: {len(agent.roadmap.work_streams)}")

        completed = agent.roadmap.get_completed_ids()
        in_progress = [ws for ws in agent.roadmap.work_streams if ws.status == WorkStatus.IN_PROGRESS]
        available = [ws for ws in agent.roadmap.work_streams if ws.is_claimable(completed)]

        print(f"  - Completed: {len(completed)}")
        print(f"  - In Progress: {len(in_progress)}")
        print(f"  - Available: {len(available)}")

        if available:
            print(f"\nNext available work stream:")
            ws = available[0]
            print(f"  Phase {ws.id}: {ws.title}")
            print(f"  Tasks: {len(ws.tasks)}")
    else:
        print("No roadmap found - create plans/roadmap.md to get started")

    print("\n## Usage Example")
    print("""
```python
from coder_agent import CoderAgent

# Initialize
agent = CoderAgent()

# Start workflow
agent.execute_workflow()

# TDD cycle for a feature
cycle = agent.start_tdd_cycle(
    feature="User authentication",
    test_file="tests/test_auth.py",
    code_file="src/auth.py"
)

# RED: Write failing test
agent.write_test(cycle, '''
def test_authenticate_valid_user():
    auth = Authenticator()
    result = auth.authenticate("user@test.com", "password123")
    assert result.success == True
    assert result.user_id is not None
''')

# Verify test fails
agent.run_tests(cycle)
cycle.advance()  # Move to GREEN

# GREEN: Write code to pass
agent.write_code(cycle, '''
class Authenticator:
    def authenticate(self, email: str, password: str):
        # Minimal implementation to pass test
        return AuthResult(success=True, user_id="123")
''')

# Verify test passes
agent.verify_tests_pass(cycle)

# REFACTOR: Clean up
agent.refactor(cycle)

# Finalize when all tasks done
agent.finalize(
    summary="Implement user authentication with TDD",
    notes="Added basic auth, needs password hashing in future"
)
```
""")


def main():
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description=f"{AGENT_NAME} - Coder Agent with TDD practices"
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Show demo and usage examples"
    )
    parser.add_argument(
        "--find-work",
        action="store_true",
        help="Find next available work stream"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current work status"
    )
    parser.add_argument(
        "--run-tests",
        action="store_true",
        help="Run all tests"
    )
    parser.add_argument(
        "--roadmap",
        default=DEFAULT_ROADMAP_PATH,
        help="Path to roadmap file"
    )
    parser.add_argument(
        "--test-framework",
        default="pytest",
        choices=list(TEST_FRAMEWORKS.keys()),
        help="Test framework to use"
    )

    args = parser.parse_args()

    if args.demo:
        demo()
    elif args.find_work:
        agent = CoderAgent(roadmap_path=args.roadmap, test_framework=args.test_framework)
        work = agent.find_work()
        if work:
            print(f"\nReady to start: Phase {work.id}: {work.title}")
    elif args.status:
        agent = CoderAgent(roadmap_path=args.roadmap, test_framework=args.test_framework)
        agent.roadmap.load()

        print(f"\n📊 Work Status")
        print("=" * 40)

        for ws in agent.roadmap.work_streams:
            status_icon = ws.status.value.split()[0]
            print(f"{status_icon} Phase {ws.id}: {ws.title}")
            if ws.owner:
                print(f"   Owner: {ws.owner}")
    elif args.run_tests:
        agent = CoderAgent(test_framework=args.test_framework)
        result = agent.run_all_tests()
        exit(0 if result.success else 1)
    else:
        demo()


if __name__ == "__main__":
    main()
