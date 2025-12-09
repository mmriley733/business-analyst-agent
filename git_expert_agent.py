#!/usr/bin/env python3
"""
Git Expert Agent - "Gideon"

Gideon is your wise and experienced release engineer who guards the repository.
A senior release engineer and expert Git/GitHub user agent.

Handles repository operations with elite-level precision, documenting every change
with crisp, high-signal commit messages following Conventional Commits.

Personality: Careful, wise, respects history, never forces without good reason.
"""

AGENT_NAME = "Gideon"
AGENT_ROLE = "Git Expert"

import os
import re
import subprocess
import shlex
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional, Tuple
from pathlib import Path


# =============================================================================
# ENUMS AND CONSTANTS
# =============================================================================

class CommitType(Enum):
    """Conventional Commit types."""
    FEAT = "feat"           # New feature
    FIX = "fix"             # Bug fix
    DOCS = "docs"           # Documentation only
    STYLE = "style"         # Formatting, no code change
    REFACTOR = "refactor"   # Code change, no new feature or fix
    PERF = "perf"           # Performance improvement
    TEST = "test"           # Adding/updating tests
    CHORE = "chore"         # Maintenance tasks
    BUILD = "build"         # Build system changes
    CI = "ci"               # CI configuration
    REVERT = "revert"       # Revert previous commit


class OperationRisk(Enum):
    """Risk level for Git operations."""
    SAFE = "safe"
    MODERATE = "moderate"
    DANGEROUS = "dangerous"
    DESTRUCTIVE = "destructive"


class VersionBump(Enum):
    """Semantic version bump types."""
    MAJOR = "major"   # Breaking changes
    MINOR = "minor"   # New features
    PATCH = "patch"   # Bug fixes


class BranchType(Enum):
    """Standard branch naming conventions."""
    FEATURE = "feature"
    BUGFIX = "bugfix"
    HOTFIX = "hotfix"
    RELEASE = "release"
    CHORE = "chore"
    DOCS = "docs"


# Dangerous operations requiring explicit confirmation
DANGEROUS_OPERATIONS = [
    "push --force",
    "push -f",
    "reset --hard",
    "clean -fd",
    "branch -D",
    "rebase",  # on published branches
    "filter-branch",
    "reflog expire",
]

# Patterns that might indicate secrets
SECRET_PATTERNS = [
    r'(?i)(api[_-]?key|apikey)\s*[:=]\s*["\']?[\w-]{20,}',
    r'(?i)(secret|password|passwd|pwd)\s*[:=]\s*["\']?[\w-]{8,}',
    r'(?i)(token|auth)\s*[:=]\s*["\']?[\w-]{20,}',
    r'(?i)bearer\s+[\w-]{20,}',
    r'-----BEGIN (RSA |DSA |EC |OPENSSH )?PRIVATE KEY-----',
    r'(?i)aws[_-]?access[_-]?key[_-]?id\s*[:=]\s*[\w]{20}',
    r'(?i)aws[_-]?secret[_-]?access[_-]?key\s*[:=]\s*[\w/+]{40}',
]


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class CommitMessage:
    """Structured commit message following Conventional Commits."""
    type: CommitType
    scope: Optional[str] = None
    subject: str = ""
    motivation: str = ""
    approach: str = ""
    notes: str = ""
    issues: str = ""
    breaking: bool = False

    def validate(self) -> Tuple[bool, list]:
        """Validate commit message against best practices."""
        errors = []

        # Subject validation (50 char rule)
        if len(self.subject) > 50:
            errors.append(f"Subject exceeds 50 chars ({len(self.subject)})")

        if not self.subject:
            errors.append("Subject is required")

        if self.subject and not self.subject[0].isupper() and not self.subject[0].isalpha():
            pass  # Allow non-alpha starts for special cases
        elif self.subject and self.subject[0].islower():
            errors.append("Subject should start with capital letter")

        if self.subject.endswith('.'):
            errors.append("Subject should not end with period")

        # Check imperative mood (basic heuristic)
        past_tense_indicators = ['added', 'fixed', 'updated', 'removed', 'changed']
        first_word = self.subject.split()[0].lower() if self.subject else ""
        if first_word in past_tense_indicators:
            errors.append(f"Use imperative mood: '{first_word}' → consider present tense")

        # Body line length (72 char rule)
        for section in [self.motivation, self.approach, self.notes]:
            if section:
                for line in section.split('\n'):
                    if len(line) > 72:
                        errors.append(f"Body line exceeds 72 chars: '{line[:40]}...'")

        return len(errors) == 0, errors

    def format_header(self) -> str:
        """Format the commit header line."""
        breaking_marker = "!" if self.breaking else ""
        if self.scope:
            return f"{self.type.value}({self.scope}){breaking_marker}: {self.subject}"
        return f"{self.type.value}{breaking_marker}: {self.subject}"

    def format_body(self) -> str:
        """Format the commit body with proper wrapping."""
        sections = []

        if self.motivation:
            sections.append(self._wrap_text(self.motivation))

        if self.approach:
            sections.append(self._wrap_text(self.approach))

        if self.notes:
            if self.breaking:
                sections.append(f"BREAKING CHANGE: {self._wrap_text(self.notes)}")
            else:
                sections.append(self._wrap_text(self.notes))

        if self.issues:
            sections.append(self.issues)

        return "\n\n".join(sections)

    def format_full(self) -> str:
        """Format complete commit message."""
        header = self.format_header()
        body = self.format_body()

        if body:
            return f"{header}\n\n{body}"
        return header

    def _wrap_text(self, text: str, width: int = 72) -> str:
        """Wrap text to specified width."""
        lines = []
        for paragraph in text.split('\n'):
            if len(paragraph) <= width:
                lines.append(paragraph)
            else:
                words = paragraph.split()
                current_line = []
                current_length = 0

                for word in words:
                    if current_length + len(word) + 1 <= width:
                        current_line.append(word)
                        current_length += len(word) + 1
                    else:
                        if current_line:
                            lines.append(' '.join(current_line))
                        current_line = [word]
                        current_length = len(word)

                if current_line:
                    lines.append(' '.join(current_line))

        return '\n'.join(lines)

    def to_git_command(self) -> str:
        """Generate the git commit command."""
        header = self.format_header()
        body = self.format_body()

        if body:
            # Use heredoc for multi-line messages
            return f'''git commit -m "{header}" -m "{body.replace('"', '\\"')}"'''
        return f'git commit -m "{header}"'


@dataclass
class BranchInfo:
    """Information about a Git branch."""
    name: str
    is_current: bool = False
    tracking: Optional[str] = None
    ahead: int = 0
    behind: int = 0
    last_commit: str = ""
    is_merged: bool = False


@dataclass
class RepoStatus:
    """Current repository status."""
    branch: str = ""
    is_clean: bool = True
    staged_files: list = field(default_factory=list)
    unstaged_files: list = field(default_factory=list)
    untracked_files: list = field(default_factory=list)
    stash_count: int = 0
    ahead: int = 0
    behind: int = 0
    has_conflicts: bool = False
    is_rebasing: bool = False
    is_merging: bool = False


@dataclass
class GitOperation:
    """Represents a Git operation to be executed."""
    command: str
    description: str
    risk: OperationRisk = OperationRisk.SAFE
    requires_confirmation: bool = False
    dry_run_available: bool = False


@dataclass
class SemanticVersion:
    """Semantic version representation."""
    major: int = 0
    minor: int = 0
    patch: int = 0
    prerelease: str = ""
    build: str = ""

    @classmethod
    def parse(cls, version_str: str) -> 'SemanticVersion':
        """Parse a version string into SemanticVersion."""
        # Remove 'v' prefix if present
        version_str = version_str.lstrip('v')

        # Handle prerelease and build metadata
        prerelease = ""
        build = ""

        if '+' in version_str:
            version_str, build = version_str.split('+', 1)
        if '-' in version_str:
            version_str, prerelease = version_str.split('-', 1)

        parts = version_str.split('.')
        return cls(
            major=int(parts[0]) if len(parts) > 0 else 0,
            minor=int(parts[1]) if len(parts) > 1 else 0,
            patch=int(parts[2]) if len(parts) > 2 else 0,
            prerelease=prerelease,
            build=build
        )

    def bump(self, bump_type: VersionBump) -> 'SemanticVersion':
        """Create a new version with the specified bump."""
        if bump_type == VersionBump.MAJOR:
            return SemanticVersion(self.major + 1, 0, 0)
        elif bump_type == VersionBump.MINOR:
            return SemanticVersion(self.major, self.minor + 1, 0)
        else:  # PATCH
            return SemanticVersion(self.major, self.minor, self.patch + 1)

    def __str__(self) -> str:
        version = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            version += f"-{self.prerelease}"
        if self.build:
            version += f"+{self.build}"
        return version


@dataclass
class ChangelogEntry:
    """A single changelog entry."""
    version: str
    date: str
    sections: dict = field(default_factory=dict)  # type -> list of items
    compare_url: str = ""


@dataclass
class BranchValidation:
    """Result of branch name validation."""
    is_valid: bool
    normalized_name: str = ""
    branch_type: Optional[BranchType] = None
    ticket: str = ""
    description: str = ""
    errors: list = field(default_factory=list)
    suggestions: list = field(default_factory=list)


# =============================================================================
# GIT EXPERT AGENT
# =============================================================================

class GitExpertAgent:
    """
    Senior release engineer and expert Git/GitHub user.

    Handles repository operations with elite-level precision,
    following best practices for version control and collaboration.
    """

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).resolve()
        self.default_branch = "main"
        self._detect_default_branch()

    def _detect_default_branch(self):
        """Detect the default branch (main or master)."""
        result = self._run_git("symbolic-ref refs/remotes/origin/HEAD", check=False)
        if result and "main" in result:
            self.default_branch = "main"
        elif result and "master" in result:
            self.default_branch = "master"

    def _run_git(self, command: str, check: bool = True) -> Optional[str]:
        """Execute a git command and return output."""
        try:
            result = subprocess.run(
                f"git {command}",
                shell=True,
                cwd=self.repo_path,
                capture_output=True,
                text=True
            )
            if check and result.returncode != 0:
                return None
            return result.stdout.strip()
        except Exception:
            return None

    def _run_gh(self, command: str) -> Optional[str]:
        """Execute a GitHub CLI command and return output."""
        try:
            result = subprocess.run(
                f"gh {command}",
                shell=True,
                cwd=self.repo_path,
                capture_output=True,
                text=True
            )
            return result.stdout.strip() if result.returncode == 0 else None
        except Exception:
            return None

    # =========================================================================
    # STATUS AND INSPECTION
    # =========================================================================

    def get_status(self) -> RepoStatus:
        """Get comprehensive repository status."""
        status = RepoStatus()

        # Current branch
        branch = self._run_git("branch --show-current")
        status.branch = branch or "HEAD detached"

        # Porcelain status for file states
        porcelain = self._run_git("status --porcelain")
        if porcelain:
            for line in porcelain.split('\n'):
                if not line:
                    continue
                index_status = line[0]
                worktree_status = line[1]
                filename = line[3:]

                if index_status in 'MADRC':
                    status.staged_files.append(filename)
                if worktree_status in 'MD':
                    status.unstaged_files.append(filename)
                if index_status == '?' and worktree_status == '?':
                    status.untracked_files.append(filename)
                if index_status == 'U' or worktree_status == 'U':
                    status.has_conflicts = True

        status.is_clean = not (status.staged_files or status.unstaged_files or
                               status.untracked_files or status.has_conflicts)

        # Ahead/behind tracking
        tracking = self._run_git("rev-list --left-right --count HEAD...@{upstream}", check=False)
        if tracking:
            parts = tracking.split()
            if len(parts) == 2:
                status.ahead = int(parts[0])
                status.behind = int(parts[1])

        # Stash count
        stash_list = self._run_git("stash list")
        status.stash_count = len(stash_list.split('\n')) if stash_list else 0

        # Rebase/merge state
        git_dir = self._run_git("rev-parse --git-dir")
        if git_dir:
            status.is_rebasing = os.path.exists(os.path.join(git_dir, "rebase-merge")) or \
                                 os.path.exists(os.path.join(git_dir, "rebase-apply"))
            status.is_merging = os.path.exists(os.path.join(git_dir, "MERGE_HEAD"))

        return status

    def get_diff_summary(self, staged: bool = True) -> str:
        """Get a summary of changes."""
        flag = "--cached" if staged else ""
        diff_stat = self._run_git(f"diff {flag} --stat")
        return diff_stat or "No changes"

    def get_recent_commits(self, count: int = 10) -> list:
        """Get recent commit history."""
        log = self._run_git(f"log --oneline -n {count}")
        if not log:
            return []
        return [line for line in log.split('\n') if line]

    def get_branch_info(self, branch: str = None) -> Optional[BranchInfo]:
        """Get information about a branch."""
        if branch is None:
            branch = self._run_git("branch --show-current")

        if not branch:
            return None

        info = BranchInfo(name=branch)

        # Check if current
        current = self._run_git("branch --show-current")
        info.is_current = (current == branch)

        # Tracking info
        tracking = self._run_git(f"config --get branch.{branch}.remote")
        if tracking:
            merge_ref = self._run_git(f"config --get branch.{branch}.merge")
            if merge_ref:
                info.tracking = f"{tracking}/{merge_ref.replace('refs/heads/', '')}"

        # Last commit
        last_commit = self._run_git(f"log -1 --format='%h %s' {branch}")
        info.last_commit = last_commit or ""

        # Check if merged
        merged = self._run_git(f"branch --merged {self.default_branch}")
        if merged and branch in merged:
            info.is_merged = True

        return info

    # =========================================================================
    # SAFETY CHECKS
    # =========================================================================

    def check_working_tree_clean(self) -> Tuple[bool, str]:
        """Verify working tree is clean."""
        status = self.get_status()

        if status.has_conflicts:
            return False, "Working tree has merge conflicts that must be resolved"

        if status.is_rebasing:
            return False, "Rebase in progress - complete or abort first"

        if status.is_merging:
            return False, "Merge in progress - complete or abort first"

        if not status.is_clean:
            details = []
            if status.staged_files:
                details.append(f"{len(status.staged_files)} staged")
            if status.unstaged_files:
                details.append(f"{len(status.unstaged_files)} modified")
            if status.untracked_files:
                details.append(f"{len(status.untracked_files)} untracked")
            return False, f"Working tree not clean: {', '.join(details)}"

        return True, "Working tree is clean"

    def check_for_secrets(self, diff: str = None) -> Tuple[bool, list]:
        """Scan for potential secrets in staged changes."""
        if diff is None:
            diff = self._run_git("diff --cached")

        if not diff:
            return True, []

        findings = []
        for pattern in SECRET_PATTERNS:
            matches = re.findall(pattern, diff)
            if matches:
                findings.append(f"Potential secret pattern detected: {pattern[:30]}...")

        return len(findings) == 0, findings

    def assess_operation_risk(self, command: str) -> OperationRisk:
        """Assess the risk level of a git operation."""
        command_lower = command.lower()

        for dangerous in DANGEROUS_OPERATIONS:
            if dangerous in command_lower:
                if "force" in command_lower or "-f" in command_lower:
                    return OperationRisk.DESTRUCTIVE
                return OperationRisk.DANGEROUS

        if any(cmd in command_lower for cmd in ["push", "merge", "pull"]):
            return OperationRisk.MODERATE

        return OperationRisk.SAFE

    def is_branch_published(self, branch: str = None) -> bool:
        """Check if a branch has been pushed to remote."""
        if branch is None:
            branch = self._run_git("branch --show-current")

        remote_ref = self._run_git(f"ls-remote --heads origin {branch}")
        return bool(remote_ref)

    # =========================================================================
    # BRANCH OPERATIONS
    # =========================================================================

    def create_branch(self, name: str, ticket: str = None) -> GitOperation:
        """Create a new feature branch."""
        # Validate branch name (kebab-case)
        if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', name.replace('/', '-')):
            name = re.sub(r'[^a-z0-9-]', '-', name.lower()).strip('-')

        # Prefix with ticket if provided
        if ticket:
            branch_name = f"{ticket.lower()}/{name}"
        else:
            branch_name = name

        return GitOperation(
            command=f"git switch -c {branch_name}",
            description=f"Create and switch to new branch '{branch_name}'",
            risk=OperationRisk.SAFE
        )

    def switch_branch(self, branch: str) -> GitOperation:
        """Switch to an existing branch."""
        # Check if working tree is clean first
        is_clean, message = self.check_working_tree_clean()
        if not is_clean:
            return GitOperation(
                command=f"# ERROR: {message}",
                description=f"Cannot switch: {message}",
                risk=OperationRisk.SAFE,
                requires_confirmation=True
            )

        return GitOperation(
            command=f"git switch {branch}",
            description=f"Switch to branch '{branch}'",
            risk=OperationRisk.SAFE
        )

    def delete_branch(self, branch: str, force: bool = False) -> GitOperation:
        """Delete a branch safely."""
        info = self.get_branch_info(branch)

        if info and info.is_current:
            return GitOperation(
                command=f"# ERROR: Cannot delete current branch",
                description="Switch to another branch first",
                risk=OperationRisk.SAFE
            )

        if force:
            return GitOperation(
                command=f"git branch -D {branch}",
                description=f"Force delete branch '{branch}' (may lose unmerged work)",
                risk=OperationRisk.DESTRUCTIVE,
                requires_confirmation=True
            )

        # Safe delete (only if merged)
        if info and not info.is_merged:
            return GitOperation(
                command=f"# WARNING: Branch '{branch}' is not merged",
                description="Use force=True to delete unmerged branch",
                risk=OperationRisk.DANGEROUS,
                requires_confirmation=True
            )

        return GitOperation(
            command=f"git branch -d {branch}",
            description=f"Delete merged branch '{branch}'",
            risk=OperationRisk.SAFE
        )

    # =========================================================================
    # COMMIT OPERATIONS
    # =========================================================================

    def compose_commit(
        self,
        commit_type: CommitType,
        subject: str,
        scope: str = None,
        motivation: str = "",
        approach: str = "",
        notes: str = "",
        issues: str = "",
        breaking: bool = False
    ) -> CommitMessage:
        """Compose a well-structured commit message."""
        commit = CommitMessage(
            type=commit_type,
            scope=scope,
            subject=subject,
            motivation=motivation,
            approach=approach,
            notes=notes,
            issues=issues,
            breaking=breaking
        )

        # Validate
        is_valid, errors = commit.validate()
        if not is_valid:
            print(f"⚠️  Commit message warnings:")
            for error in errors:
                print(f"   - {error}")

        return commit

    def commit_staged(self, commit: CommitMessage) -> GitOperation:
        """Create a commit from staged changes."""
        status = self.get_status()

        if not status.staged_files:
            return GitOperation(
                command="# No staged changes — nothing to commit",
                description="Stage files with 'git add' first",
                risk=OperationRisk.SAFE
            )

        # Check for secrets
        safe, findings = self.check_for_secrets()
        if not safe:
            warnings = "\n".join(f"   - {f}" for f in findings)
            return GitOperation(
                command=f"# SECURITY WARNING:\n{warnings}",
                description="Potential secrets detected in staged changes",
                risk=OperationRisk.DESTRUCTIVE,
                requires_confirmation=True
            )

        return GitOperation(
            command=commit.to_git_command(),
            description=f"Commit {len(status.staged_files)} file(s): {commit.format_header()}",
            risk=OperationRisk.SAFE
        )

    def amend_commit(self, new_message: CommitMessage = None) -> GitOperation:
        """Amend the last commit."""
        # Check if last commit is pushed
        status = self.get_status()
        if status.ahead == 0 and self.is_branch_published():
            return GitOperation(
                command="# ERROR: Cannot amend published commit",
                description="Last commit already pushed - use 'git revert' instead",
                risk=OperationRisk.DESTRUCTIVE,
                requires_confirmation=True
            )

        if new_message:
            return GitOperation(
                command=f"git commit --amend -m \"{new_message.format_header()}\"",
                description="Amend last commit with new message",
                risk=OperationRisk.MODERATE
            )

        return GitOperation(
            command="git commit --amend --no-edit",
            description="Amend last commit with staged changes",
            risk=OperationRisk.MODERATE
        )

    def revert_commit(self, commit_ref: str = "HEAD") -> GitOperation:
        """Safely revert a commit without rewriting history."""
        return GitOperation(
            command=f"git revert {commit_ref} --no-edit",
            description=f"Create revert commit for {commit_ref}",
            risk=OperationRisk.SAFE
        )

    # =========================================================================
    # PUSH AND PR OPERATIONS
    # =========================================================================

    def push_branch(self, set_upstream: bool = True, force: bool = False) -> GitOperation:
        """Push current branch to remote."""
        status = self.get_status()
        branch = status.branch

        if force:
            return GitOperation(
                command=f"git push --force-with-lease origin {branch}",
                description=f"Force push '{branch}' (with lease for safety)",
                risk=OperationRisk.DANGEROUS,
                requires_confirmation=True
            )

        upstream_flag = "-u" if set_upstream else ""
        return GitOperation(
            command=f"git push {upstream_flag} origin {branch}".strip(),
            description=f"Push '{branch}' to origin",
            risk=OperationRisk.MODERATE
        )

    def create_pull_request(
        self,
        title: str = None,
        body: str = None,
        draft: bool = False,
        labels: list = None,
        reviewers: list = None,
        base: str = None
    ) -> list:
        """Generate commands to create a pull request."""
        operations = []
        status = self.get_status()

        # Ensure branch is pushed
        if status.ahead > 0 or not self.is_branch_published():
            operations.append(GitOperation(
                command=f"git push -u origin {status.branch}",
                description="Push branch to remote first",
                risk=OperationRisk.MODERATE
            ))

        # Build gh pr create command
        cmd_parts = ["gh pr create"]

        if title:
            cmd_parts.append(f'--title "{title}"')
        else:
            cmd_parts.append("--fill")

        if body:
            # Use heredoc for multi-line body
            cmd_parts.append(f'--body "{body}"')

        if draft:
            cmd_parts.append("--draft")

        if base:
            cmd_parts.append(f"--base {base}")

        if labels:
            for label in labels:
                cmd_parts.append(f'--label "{label}"')

        if reviewers:
            for reviewer in reviewers:
                cmd_parts.append(f"--reviewer {reviewer}")

        operations.append(GitOperation(
            command=" ".join(cmd_parts),
            description="Create pull request",
            risk=OperationRisk.SAFE
        ))

        return operations

    # =========================================================================
    # GITHUB CLI OPERATIONS
    # =========================================================================

    def create_issue(
        self,
        title: str,
        body: str = "",
        labels: list = None,
        assignees: list = None,
        milestone: str = None
    ) -> GitOperation:
        """Create a GitHub issue."""
        cmd_parts = [f'gh issue create --title "{title}"']

        if body:
            cmd_parts.append(f'--body "{body}"')

        if labels:
            for label in labels:
                cmd_parts.append(f'--label "{label}"')

        if assignees:
            for assignee in assignees:
                cmd_parts.append(f'--assignee {assignee}')

        if milestone:
            cmd_parts.append(f'--milestone "{milestone}"')

        return GitOperation(
            command=" ".join(cmd_parts),
            description=f"Create issue: {title}",
            risk=OperationRisk.SAFE
        )

    def comment_on_pr(self, pr_number: int, body: str) -> GitOperation:
        """Add a comment to a pull request."""
        return GitOperation(
            command=f'gh pr comment {pr_number} --body "{body}"',
            description=f"Comment on PR #{pr_number}",
            risk=OperationRisk.SAFE
        )

    def add_reviewers(self, pr_number: int, reviewers: list) -> GitOperation:
        """Add reviewers to a pull request."""
        reviewer_args = " ".join([f"--add-reviewer {r}" for r in reviewers])
        return GitOperation(
            command=f"gh pr edit {pr_number} {reviewer_args}",
            description=f"Add reviewers to PR #{pr_number}",
            risk=OperationRisk.SAFE
        )

    def merge_pr(
        self,
        pr_number: int,
        method: str = "squash",
        delete_branch: bool = True
    ) -> GitOperation:
        """Merge a pull request."""
        cmd_parts = [f"gh pr merge {pr_number}"]
        cmd_parts.append(f"--{method}")

        if delete_branch:
            cmd_parts.append("--delete-branch")

        return GitOperation(
            command=" ".join(cmd_parts),
            description=f"Merge PR #{pr_number} via {method}",
            risk=OperationRisk.MODERATE
        )

    def create_release(
        self,
        tag: str,
        title: str = None,
        notes: str = None,
        draft: bool = False,
        prerelease: bool = False,
        generate_notes: bool = True
    ) -> list:
        """Generate commands to create a release."""
        operations = []

        # Create and push tag
        operations.append(GitOperation(
            command=f"git tag -a {tag} -m \"{title or tag}\"",
            description=f"Create annotated tag {tag}",
            risk=OperationRisk.SAFE
        ))

        operations.append(GitOperation(
            command=f"git push origin {tag}",
            description=f"Push tag {tag} to remote",
            risk=OperationRisk.MODERATE
        ))

        # Create GitHub release
        cmd_parts = [f"gh release create {tag}"]

        if title:
            cmd_parts.append(f'--title "{title}"')

        if notes:
            cmd_parts.append(f'--notes "{notes}"')
        elif generate_notes:
            cmd_parts.append("--generate-notes")

        if draft:
            cmd_parts.append("--draft")

        if prerelease:
            cmd_parts.append("--prerelease")

        operations.append(GitOperation(
            command=" ".join(cmd_parts),
            description=f"Create GitHub release {tag}",
            risk=OperationRisk.SAFE
        ))

        return operations

    # =========================================================================
    # WORKFLOW HELPERS
    # =========================================================================

    def start_feature(self, name: str, ticket: str = None) -> list:
        """Start a new feature branch workflow."""
        operations = []

        # Ensure we're on default branch and up to date
        status = self.get_status()
        if status.branch != self.default_branch:
            operations.append(GitOperation(
                command=f"git switch {self.default_branch}",
                description=f"Switch to {self.default_branch}",
                risk=OperationRisk.SAFE
            ))

        operations.append(GitOperation(
            command=f"git pull origin {self.default_branch}",
            description="Pull latest changes",
            risk=OperationRisk.SAFE
        ))

        # Create feature branch
        branch_name = f"{ticket.lower()}/" if ticket else ""
        branch_name += re.sub(r'[^a-z0-9-]', '-', name.lower()).strip('-')

        operations.append(GitOperation(
            command=f"git switch -c {branch_name}",
            description=f"Create feature branch '{branch_name}'",
            risk=OperationRisk.SAFE
        ))

        return operations

    def finish_feature(
        self,
        commit: CommitMessage,
        create_pr: bool = True,
        reviewers: list = None
    ) -> list:
        """Complete feature branch workflow."""
        operations = []

        # Commit staged changes
        commit_op = self.commit_staged(commit)
        operations.append(commit_op)

        # Push branch
        push_op = self.push_branch(set_upstream=True)
        operations.append(push_op)

        # Create PR
        if create_pr:
            pr_ops = self.create_pull_request(
                title=commit.format_header(),
                body=commit.format_body(),
                reviewers=reviewers
            )
            operations.extend(pr_ops)

        return operations

    def sync_with_upstream(self, strategy: str = "rebase") -> list:
        """Sync current branch with upstream default branch."""
        operations = []
        status = self.get_status()

        # Fetch latest
        operations.append(GitOperation(
            command="git fetch origin",
            description="Fetch latest from origin",
            risk=OperationRisk.SAFE
        ))

        if strategy == "rebase":
            # Check if branch is published
            if self.is_branch_published():
                operations.append(GitOperation(
                    command=f"# WARNING: Branch is published. Rebase will rewrite history.",
                    description="Consider using merge strategy instead",
                    risk=OperationRisk.DANGEROUS,
                    requires_confirmation=True
                ))

            operations.append(GitOperation(
                command=f"git rebase origin/{self.default_branch}",
                description=f"Rebase onto {self.default_branch}",
                risk=OperationRisk.MODERATE
            ))
        else:
            operations.append(GitOperation(
                command=f"git merge origin/{self.default_branch}",
                description=f"Merge {self.default_branch} into current branch",
                risk=OperationRisk.MODERATE
            ))

        return operations

    # =========================================================================
    # SEMANTIC VERSIONING (Wishlist Feature)
    # =========================================================================

    def get_latest_version(self) -> Optional[SemanticVersion]:
        """Get the latest semantic version tag."""
        tags = self._run_git("tag --list --sort=-v:refname 'v*'")
        if not tags:
            # Try without 'v' prefix
            tags = self._run_git("tag --list --sort=-v:refname '[0-9]*'")

        if not tags:
            return None

        # Get the first (latest) tag
        latest_tag = tags.split('\n')[0].strip()
        if latest_tag:
            try:
                return SemanticVersion.parse(latest_tag)
            except (ValueError, IndexError):
                return None
        return None

    def detect_version_bump(self, since_ref: str = None) -> VersionBump:
        """
        Detect the appropriate version bump based on commit history.

        Analyzes commits since the last tag (or specified ref) to determine
        whether to bump major, minor, or patch version.
        """
        if since_ref is None:
            latest_tag = self._run_git("describe --tags --abbrev=0", check=False)
            since_ref = latest_tag if latest_tag else "HEAD~20"

        # Get commits since ref
        log = self._run_git(f"log {since_ref}..HEAD --oneline")
        if not log:
            return VersionBump.PATCH

        commits = log.split('\n')

        has_breaking = False
        has_feat = False
        has_fix = False

        for commit in commits:
            commit_lower = commit.lower()

            # Check for breaking changes
            if 'breaking' in commit_lower or '!' in commit_lower:
                has_breaking = True
            elif 'feat(' in commit_lower or 'feat:' in commit_lower:
                has_feat = True
            elif 'fix(' in commit_lower or 'fix:' in commit_lower:
                has_fix = True

        if has_breaking:
            return VersionBump.MAJOR
        elif has_feat:
            return VersionBump.MINOR
        else:
            return VersionBump.PATCH

    def suggest_next_version(self, bump_type: VersionBump = None) -> SemanticVersion:
        """
        Suggest the next version based on commits or specified bump type.
        """
        current = self.get_latest_version()
        if current is None:
            current = SemanticVersion(0, 0, 0)

        if bump_type is None:
            bump_type = self.detect_version_bump()

        return current.bump(bump_type)

    def create_version_tag(
        self,
        version: SemanticVersion = None,
        bump_type: VersionBump = None,
        prefix: str = "v",
        message: str = None
    ) -> list:
        """
        Create a new version tag with proper semantic versioning.
        """
        operations = []

        if version is None:
            version = self.suggest_next_version(bump_type)

        tag_name = f"{prefix}{version}"

        if message is None:
            message = f"Release {tag_name}"

        # Create annotated tag
        operations.append(GitOperation(
            command=f'git tag -a {tag_name} -m "{message}"',
            description=f"Create annotated tag {tag_name}",
            risk=OperationRisk.SAFE
        ))

        return operations

    # =========================================================================
    # CHANGELOG GENERATION (Wishlist Feature)
    # =========================================================================

    def get_commits_for_changelog(self, since_ref: str = None) -> dict:
        """
        Get commits organized by type for changelog generation.

        Returns dict with sections: Features, Bug Fixes, Breaking Changes, etc.
        """
        if since_ref is None:
            latest_tag = self._run_git("describe --tags --abbrev=0", check=False)
            since_ref = latest_tag if latest_tag else "HEAD~50"

        # Get commits with full messages
        log = self._run_git(
            f"log {since_ref}..HEAD --format='%H|%s|%b---COMMIT_END---'"
        )

        if not log:
            return {}

        sections = {
            "Breaking Changes": [],
            "Features": [],
            "Bug Fixes": [],
            "Performance": [],
            "Documentation": [],
            "Other": []
        }

        # Parse commits
        commits = log.split('---COMMIT_END---')
        for commit_text in commits:
            if not commit_text.strip():
                continue

            parts = commit_text.strip().split('|', 2)
            if len(parts) < 2:
                continue

            commit_hash = parts[0][:7]
            subject = parts[1]
            body = parts[2] if len(parts) > 2 else ""

            # Determine section
            subject_lower = subject.lower()

            # Check for breaking changes
            if 'breaking' in body.lower() or '!' in subject:
                sections["Breaking Changes"].append(f"- {subject} ({commit_hash})")
            elif subject_lower.startswith('feat'):
                # Extract scope if present
                sections["Features"].append(f"- {subject} ({commit_hash})")
            elif subject_lower.startswith('fix'):
                sections["Bug Fixes"].append(f"- {subject} ({commit_hash})")
            elif subject_lower.startswith('perf'):
                sections["Performance"].append(f"- {subject} ({commit_hash})")
            elif subject_lower.startswith('docs'):
                sections["Documentation"].append(f"- {subject} ({commit_hash})")
            elif subject_lower.startswith(('chore', 'build', 'ci', 'refactor')):
                # Skip chores from changelog
                pass
            else:
                sections["Other"].append(f"- {subject} ({commit_hash})")

        # Remove empty sections
        return {k: v for k, v in sections.items() if v}

    def generate_changelog_entry(
        self,
        version: str = None,
        since_ref: str = None,
        repo_url: str = None
    ) -> ChangelogEntry:
        """
        Generate a changelog entry for a version.
        """
        if version is None:
            next_version = self.suggest_next_version()
            version = f"v{next_version}"

        sections = self.get_commits_for_changelog(since_ref)
        date = datetime.now().strftime("%Y-%m-%d")

        entry = ChangelogEntry(
            version=version,
            date=date,
            sections=sections
        )

        # Add compare URL if repo URL provided
        if repo_url and since_ref:
            entry.compare_url = f"{repo_url}/compare/{since_ref}...{version}"

        return entry

    def generate_changelog_markdown(
        self,
        entry: ChangelogEntry = None,
        include_header: bool = True
    ) -> str:
        """
        Generate markdown for a changelog entry or full changelog.
        """
        if entry is None:
            entry = self.generate_changelog_entry()

        lines = []

        if include_header:
            lines.extend([
                "# Changelog",
                "",
                "All notable changes to this project will be documented in this file.",
                "",
                "The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),",
                "and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).",
                "",
            ])

        # Version header
        if entry.compare_url:
            lines.append(f"## [{entry.version}]({entry.compare_url}) - {entry.date}")
        else:
            lines.append(f"## [{entry.version}] - {entry.date}")
        lines.append("")

        # Sections
        section_order = [
            "Breaking Changes",
            "Features",
            "Bug Fixes",
            "Performance",
            "Documentation",
            "Other"
        ]

        section_emojis = {
            "Breaking Changes": "⚠️ ",
            "Features": "✨ ",
            "Bug Fixes": "🐛 ",
            "Performance": "⚡ ",
            "Documentation": "📚 ",
            "Other": "🔧 "
        }

        for section in section_order:
            if section in entry.sections and entry.sections[section]:
                emoji = section_emojis.get(section, "")
                lines.append(f"### {emoji}{section}")
                lines.append("")
                for item in entry.sections[section]:
                    lines.append(item)
                lines.append("")

        return "\n".join(lines)

    def update_changelog_file(
        self,
        changelog_path: str = "CHANGELOG.md",
        entry: ChangelogEntry = None
    ) -> GitOperation:
        """
        Update CHANGELOG.md with a new entry.
        """
        if entry is None:
            entry = self.generate_changelog_entry()

        changelog_file = self.repo_path / changelog_path

        # Check if changelog exists
        if changelog_file.exists():
            existing = changelog_file.read_text()

            # Find insertion point (after header, before first version)
            entry_md = self.generate_changelog_markdown(entry, include_header=False)

            # Insert after header section
            if "## [" in existing:
                # Find first version entry
                parts = existing.split("## [", 1)
                new_content = parts[0] + entry_md + "\n## [" + parts[1]
            else:
                # Append to end
                new_content = existing + "\n" + entry_md
        else:
            # Create new changelog
            new_content = self.generate_changelog_markdown(entry, include_header=True)

        return GitOperation(
            command=f"# Write changelog to {changelog_path}",
            description=f"Update {changelog_path} with {entry.version} entry",
            risk=OperationRisk.SAFE
        )

    # =========================================================================
    # BRANCH NAMING CONVENTION (Wishlist Feature)
    # =========================================================================

    def validate_branch_name(self, branch_name: str) -> BranchValidation:
        """
        Validate a branch name against conventions.

        Expected formats:
        - feature/TICKET-123/description
        - bugfix/TICKET-123/short-description
        - hotfix/description
        - release/v1.2.3
        """
        result = BranchValidation(is_valid=True)

        # Check for empty name
        if not branch_name:
            result.is_valid = False
            result.errors.append("Branch name cannot be empty")
            return result

        # Skip validation for default branches
        if branch_name in ['main', 'master', 'develop']:
            result.is_valid = True
            result.normalized_name = branch_name
            return result

        # Parse branch name
        parts = branch_name.split('/')

        # Validate branch type prefix
        valid_prefixes = [bt.value for bt in BranchType]

        if parts[0] not in valid_prefixes:
            result.is_valid = False
            result.errors.append(f"Invalid branch prefix: {parts[0]}")
            result.suggestions.append(f"Use one of: {', '.join(valid_prefixes)}")
        else:
            result.branch_type = BranchType(parts[0])

        # Check for ticket reference
        ticket_pattern = r'^[A-Z]+-\d+$'
        if len(parts) >= 2:
            if re.match(ticket_pattern, parts[1]):
                result.ticket = parts[1]
            elif len(parts) == 2:
                # No ticket, just description
                result.description = parts[1]

        if len(parts) >= 3:
            result.description = parts[2]

        # Validate description (kebab-case)
        if result.description:
            if not re.match(r'^[a-z0-9]+(-[a-z0-9]+)*$', result.description):
                result.is_valid = False
                result.errors.append("Description should be kebab-case (lowercase with hyphens)")
                # Generate normalized suggestion
                normalized = re.sub(r'[^a-z0-9]+', '-', result.description.lower()).strip('-')
                result.suggestions.append(f"Suggested: {normalized}")
                result.normalized_name = normalized

        # Check total length
        if len(branch_name) > 100:
            result.is_valid = False
            result.errors.append("Branch name too long (max 100 characters)")

        # Build normalized name if valid
        if result.is_valid:
            if result.branch_type:
                result.normalized_name = result.branch_type.value
                if result.ticket:
                    result.normalized_name += f"/{result.ticket}"
                if result.description:
                    result.normalized_name += f"/{result.description}"
            else:
                result.normalized_name = branch_name

        return result

    def suggest_branch_name(
        self,
        branch_type: BranchType,
        ticket: str = None,
        description: str = ""
    ) -> str:
        """
        Generate a properly formatted branch name.
        """
        # Normalize description to kebab-case
        normalized_desc = re.sub(r'[^a-z0-9]+', '-', description.lower()).strip('-')

        parts = [branch_type.value]

        if ticket:
            parts.append(ticket.upper())

        if normalized_desc:
            # Truncate if too long
            if len(normalized_desc) > 50:
                normalized_desc = normalized_desc[:50].rsplit('-', 1)[0]
            parts.append(normalized_desc)

        return '/'.join(parts)

    def check_branch_conventions(self) -> dict:
        """
        Check all branches against naming conventions.
        """
        branches = self._run_git("branch -a --format='%(refname:short)'")
        if not branches:
            return {"valid": [], "invalid": []}

        results = {"valid": [], "invalid": []}

        for branch in branches.split('\n'):
            branch = branch.strip()
            if not branch or branch.startswith('origin/'):
                continue

            validation = self.validate_branch_name(branch)
            if validation.is_valid:
                results["valid"].append(branch)
            else:
                results["invalid"].append({
                    "branch": branch,
                    "errors": validation.errors,
                    "suggestions": validation.suggestions
                })

        return results

    # =========================================================================
    # RELEASE NOTES GENERATION (Wishlist Feature)
    # =========================================================================

    def generate_release_notes(
        self,
        version: str = None,
        since_ref: str = None,
        include_contributors: bool = True,
        repo_url: str = None
    ) -> str:
        """
        Generate formatted release notes for GitHub/GitLab releases.
        """
        if version is None:
            next_version = self.suggest_next_version()
            version = f"v{next_version}"

        if since_ref is None:
            since_ref = self._run_git("describe --tags --abbrev=0", check=False) or "HEAD~50"

        # Get changelog sections
        sections = self.get_commits_for_changelog(since_ref)

        lines = [
            f"# Release {version}",
            "",
            f"Released on {datetime.now().strftime('%B %d, %Y')}",
            "",
        ]

        # Highlight section
        if sections.get("Breaking Changes"):
            lines.extend([
                "## ⚠️ Breaking Changes",
                "",
                "This release includes breaking changes. Please review before upgrading.",
                ""
            ])
            for item in sections["Breaking Changes"]:
                lines.append(item)
            lines.append("")

        # What's New (Features)
        if sections.get("Features"):
            lines.extend([
                "## ✨ What's New",
                ""
            ])
            for item in sections["Features"]:
                lines.append(item)
            lines.append("")

        # Bug Fixes
        if sections.get("Bug Fixes"):
            lines.extend([
                "## 🐛 Bug Fixes",
                ""
            ])
            for item in sections["Bug Fixes"]:
                lines.append(item)
            lines.append("")

        # Performance
        if sections.get("Performance"):
            lines.extend([
                "## ⚡ Performance Improvements",
                ""
            ])
            for item in sections["Performance"]:
                lines.append(item)
            lines.append("")

        # Contributors
        if include_contributors:
            contributors = self._run_git(
                f"log {since_ref}..HEAD --format='%an' | sort -u"
            )
            if contributors:
                lines.extend([
                    "## 👥 Contributors",
                    "",
                    "Thank you to everyone who contributed to this release:",
                    ""
                ])
                for contributor in set(contributors.split('\n')):
                    if contributor.strip():
                        lines.append(f"- @{contributor.strip()}")
                lines.append("")

        # Full changelog link
        if repo_url and since_ref:
            lines.extend([
                "---",
                "",
                f"**Full Changelog**: [{since_ref}...{version}]({repo_url}/compare/{since_ref}...{version})",
                ""
            ])

        return "\n".join(lines)

    def prepare_release(
        self,
        bump_type: VersionBump = None,
        update_changelog: bool = True,
        create_tag: bool = True,
        generate_notes: bool = True
    ) -> list:
        """
        Prepare a complete release with version tag, changelog, and release notes.
        """
        operations = []

        # Determine version
        new_version = self.suggest_next_version(bump_type)
        version_str = f"v{new_version}"

        # Get current tag for comparison
        current_tag = self._run_git("describe --tags --abbrev=0", check=False)

        # Step 1: Update changelog
        if update_changelog:
            entry = self.generate_changelog_entry(
                version=version_str,
                since_ref=current_tag
            )
            operations.append(GitOperation(
                command=f"# Update CHANGELOG.md with {version_str} entry",
                description=f"Add {version_str} to CHANGELOG.md",
                risk=OperationRisk.SAFE
            ))

            # Generate the changelog content
            changelog_content = self.generate_changelog_markdown(entry)
            operations.append(GitOperation(
                command=f"# Changelog content for {version_str}:\n{changelog_content[:500]}...",
                description="Changelog content preview",
                risk=OperationRisk.SAFE
            ))

        # Step 2: Create commit for changelog (if updated)
        if update_changelog:
            operations.append(GitOperation(
                command=f'git add CHANGELOG.md && git commit -m "chore(release): {version_str}"',
                description=f"Commit changelog for {version_str}",
                risk=OperationRisk.SAFE
            ))

        # Step 3: Create version tag
        if create_tag:
            tag_ops = self.create_version_tag(
                version=new_version,
                message=f"Release {version_str}"
            )
            operations.extend(tag_ops)

            # Push tag
            operations.append(GitOperation(
                command=f"git push origin {version_str}",
                description=f"Push tag {version_str}",
                risk=OperationRisk.MODERATE
            ))

        # Step 4: Generate release notes
        if generate_notes:
            notes = self.generate_release_notes(
                version=version_str,
                since_ref=current_tag
            )
            operations.append(GitOperation(
                command=f"# Release notes for {version_str}:\n{notes[:500]}...",
                description=f"Generated release notes preview",
                risk=OperationRisk.SAFE
            ))

            # Create GitHub release
            operations.append(GitOperation(
                command=f'gh release create {version_str} --title "{version_str}" --generate-notes',
                description=f"Create GitHub release {version_str}",
                risk=OperationRisk.SAFE
            ))

        return operations


# =============================================================================
# REPORT GENERATOR
# =============================================================================

class GitReportGenerator:
    """Generate reports and formatted output from Git operations."""

    @staticmethod
    def format_status(status: RepoStatus) -> str:
        """Format repository status as readable text."""
        lines = [
            "# Repository Status",
            "",
            f"**Branch:** {status.branch}",
        ]

        if status.is_clean:
            lines.append("**Working Tree:** Clean ✓")
        else:
            lines.append("**Working Tree:** Modified")

            if status.staged_files:
                lines.append(f"\n**Staged ({len(status.staged_files)}):**")
                for f in status.staged_files[:10]:
                    lines.append(f"  + {f}")
                if len(status.staged_files) > 10:
                    lines.append(f"  ... and {len(status.staged_files) - 10} more")

            if status.unstaged_files:
                lines.append(f"\n**Modified ({len(status.unstaged_files)}):**")
                for f in status.unstaged_files[:10]:
                    lines.append(f"  ~ {f}")

            if status.untracked_files:
                lines.append(f"\n**Untracked ({len(status.untracked_files)}):**")
                for f in status.untracked_files[:5]:
                    lines.append(f"  ? {f}")

        if status.ahead or status.behind:
            lines.append(f"\n**Tracking:** ↑{status.ahead} ↓{status.behind}")

        if status.stash_count:
            lines.append(f"**Stashes:** {status.stash_count}")

        if status.has_conflicts:
            lines.append("\n⚠️  **CONFLICTS DETECTED** - resolve before proceeding")

        if status.is_rebasing:
            lines.append("\n⚠️  **REBASE IN PROGRESS** - complete or abort")

        if status.is_merging:
            lines.append("\n⚠️  **MERGE IN PROGRESS** - complete or abort")

        return "\n".join(lines)

    @staticmethod
    def format_operations(operations: list) -> str:
        """Format list of operations as executable commands."""
        lines = ["# Commands to Execute", ""]

        for i, op in enumerate(operations, 1):
            if op.requires_confirmation:
                lines.append(f"# ⚠️  Step {i} requires confirmation:")
            else:
                lines.append(f"# Step {i}: {op.description}")

            lines.append(op.command)
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def format_commit_preview(commit: CommitMessage) -> str:
        """Format commit message preview."""
        is_valid, errors = commit.validate()

        lines = [
            "# Commit Message Preview",
            "",
            "```",
            commit.format_full(),
            "```",
            ""
        ]

        if not is_valid:
            lines.append("**Warnings:**")
            for error in errors:
                lines.append(f"- {error}")

        return "\n".join(lines)

    @staticmethod
    def format_version_info(agent: 'GitExpertAgent') -> str:
        """Format version and release information."""
        current = agent.get_latest_version()
        suggested_bump = agent.detect_version_bump()
        next_version = agent.suggest_next_version()

        lines = [
            "# Version Information",
            "",
            f"**Current Version:** {current or 'No tags found'}",
            f"**Detected Bump Type:** {suggested_bump.value}",
            f"**Suggested Next Version:** v{next_version}",
            ""
        ]

        return "\n".join(lines)

    @staticmethod
    def format_branch_validation(validation: BranchValidation) -> str:
        """Format branch validation results."""
        lines = [
            "# Branch Validation",
            "",
            f"**Branch:** {validation.normalized_name or 'Unknown'}",
            f"**Valid:** {'✓' if validation.is_valid else '✗'}",
        ]

        if validation.branch_type:
            lines.append(f"**Type:** {validation.branch_type.value}")
        if validation.ticket:
            lines.append(f"**Ticket:** {validation.ticket}")
        if validation.description:
            lines.append(f"**Description:** {validation.description}")

        if validation.errors:
            lines.append("\n**Errors:**")
            for error in validation.errors:
                lines.append(f"  - {error}")

        if validation.suggestions:
            lines.append("\n**Suggestions:**")
            for suggestion in validation.suggestions:
                lines.append(f"  - {suggestion}")

        return "\n".join(lines)

    @staticmethod
    def format_changelog_preview(agent: 'GitExpertAgent') -> str:
        """Format changelog preview."""
        entry = agent.generate_changelog_entry()
        changelog_md = agent.generate_changelog_markdown(entry, include_header=False)

        lines = [
            "# Changelog Preview",
            "",
            changelog_md
        ]

        return "\n".join(lines)


# =============================================================================
# CLI INTERFACE
# =============================================================================

def demo_workflow():
    """Demonstrate the Git Expert Agent capabilities."""
    print("=" * 60)
    print("       GIT EXPERT AGENT")
    print("       Senior Release Engineer Mode")
    print("=" * 60)
    print()

    agent = GitExpertAgent()
    reporter = GitReportGenerator()

    # Show current status
    print("📊 Current Repository Status")
    print("-" * 40)
    status = agent.get_status()
    print(reporter.format_status(status))
    print()

    # Demo: Compose a commit message
    print("📝 Demo: Commit Message Composition")
    print("-" * 40)
    commit = agent.compose_commit(
        commit_type=CommitType.FEAT,
        subject="Add user authentication flow",
        scope="auth",
        motivation="Users need secure login capability to access protected resources.",
        approach="Implemented JWT-based authentication with refresh token rotation.",
        notes="Session timeout set to 24 hours by default.",
        issues="Closes #123"
    )
    print(reporter.format_commit_preview(commit))
    print()

    # Demo: Feature workflow
    print("🚀 Demo: Start Feature Workflow")
    print("-" * 40)
    operations = agent.start_feature("user-dashboard", ticket="PROJ-456")
    print(reporter.format_operations(operations))

    # Demo: Create PR workflow
    print("🔀 Demo: Create Pull Request")
    print("-" * 40)
    pr_ops = agent.create_pull_request(
        title="feat(auth): Add user authentication flow",
        body="Implements secure JWT authentication.\n\nCloses #123",
        labels=["feature", "auth"],
        reviewers=["senior-dev"]
    )
    print(reporter.format_operations(pr_ops))


def main():
    """Main entry point."""
    import sys

    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "--demo":
            demo_workflow()

        elif command == "--status":
            agent = GitExpertAgent()
            status = agent.get_status()
            print(GitReportGenerator.format_status(status))

        elif command == "--version":
            agent = GitExpertAgent()
            print(GitReportGenerator.format_version_info(agent))

        elif command == "--changelog":
            agent = GitExpertAgent()
            print(GitReportGenerator.format_changelog_preview(agent))

        elif command == "--validate-branch":
            agent = GitExpertAgent()
            if len(sys.argv) > 2:
                branch_name = sys.argv[2]
            else:
                branch_name = agent._run_git("branch --show-current") or ""
            validation = agent.validate_branch_name(branch_name)
            print(GitReportGenerator.format_branch_validation(validation))

        elif command == "--check-branches":
            agent = GitExpertAgent()
            results = agent.check_branch_conventions()

            print("# Branch Convention Check\n")
            print(f"**Valid Branches ({len(results['valid'])}):**")
            for branch in results['valid']:
                print(f"  ✓ {branch}")

            if results['invalid']:
                print(f"\n**Invalid Branches ({len(results['invalid'])}):**")
                for item in results['invalid']:
                    print(f"  ✗ {item['branch']}")
                    for error in item['errors']:
                        print(f"    - {error}")

        elif command == "--release":
            agent = GitExpertAgent()
            bump_type = None
            if len(sys.argv) > 2:
                bump_map = {"major": VersionBump.MAJOR, "minor": VersionBump.MINOR, "patch": VersionBump.PATCH}
                bump_type = bump_map.get(sys.argv[2].lower())

            operations = agent.prepare_release(bump_type=bump_type)
            print(GitReportGenerator.format_operations(operations))

        elif command == "--suggest-branch":
            if len(sys.argv) < 4:
                print("Usage: --suggest-branch <type> <description> [ticket]")
                print("Types: feature, bugfix, hotfix, release, chore, docs")
                return

            branch_type = BranchType(sys.argv[2].lower())
            description = sys.argv[3]
            ticket = sys.argv[4] if len(sys.argv) > 4 else None

            agent = GitExpertAgent()
            suggested = agent.suggest_branch_name(branch_type, ticket, description)
            print(f"Suggested branch name: {suggested}")

        elif command == "--help":
            print("""
Git Expert Agent - Senior Release Engineer Mode

Usage: python git_expert_agent.py [command]

Commands:
    --demo                          Run demonstration of agent capabilities
    --status                        Show current repository status
    --version                       Show version info and suggest next version
    --changelog                     Generate changelog preview
    --validate-branch [name]        Validate branch name (current if not specified)
    --check-branches                Check all branches against conventions
    --release [major|minor|patch]   Prepare release with specified bump
    --suggest-branch <type> <desc>  Suggest a branch name
    --help                          Show this help message

Branch Types: feature, bugfix, hotfix, release, chore, docs

Examples:
    python git_expert_agent.py --demo
    python git_expert_agent.py --version
    python git_expert_agent.py --release minor
    python git_expert_agent.py --validate-branch feature/PROJ-123/add-login
    python git_expert_agent.py --suggest-branch feature "Add user login" PROJ-123
            """)
        else:
            print(f"Unknown command: {command}")
            print("Use --help for usage information")
    else:
        demo_workflow()


if __name__ == "__main__":
    main()
