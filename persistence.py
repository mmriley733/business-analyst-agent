#!/usr/bin/env python3
"""
Database Persistence - Phase 7.1

SQLite/PostgreSQL persistence layer for the AI Agent Suite.

Features:
- Task queue persistence
- Workflow definition storage
- Execution history and results
- Agent metrics tracking

Usage:
    from persistence import Database, PersistentTaskQueue, PersistentWorkflowEngine

    db = Database("sqlite:///agents.db")
    db.initialize_schema()

    queue = PersistentTaskQueue(db)
    engine = PersistentWorkflowEngine(runner, db)
"""

import sqlite3
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from dataclasses import asdict

from task_queue import Task, TaskQueue, TaskPriority, TaskStatus
from workflow_engine import (
    Workflow, WorkflowStep, WorkflowEngine,
    WorkflowExecution, StepExecution, WorkflowStatus, StepStatus
)
from agent_runner import AgentRunner


# =============================================================================
# DATABASE CONNECTION
# =============================================================================

class Database:
    """Database connection manager."""

    def __init__(self, connection_string: str):
        """
        Initialize database connection.

        Args:
            connection_string: SQLite connection string (sqlite:///path or sqlite:///:memory:)
        """
        self._connection_string = connection_string
        self._conn: Optional[sqlite3.Connection] = None

        # Parse connection string
        if connection_string.startswith("sqlite:///"):
            db_path = connection_string[10:]
            self._conn = sqlite3.connect(db_path, check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
        else:
            raise ValueError(f"Unsupported connection string: {connection_string}")

    def is_connected(self) -> bool:
        """Check if database is connected."""
        return self._conn is not None

    def close(self) -> None:
        """Close database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute SQL statement."""
        return self._conn.execute(sql, params)

    def query(self, sql: str, params: tuple = ()) -> List[sqlite3.Row]:
        """Execute SQL query and return results."""
        cursor = self._conn.execute(sql, params)
        return cursor.fetchall()

    def executemany(self, sql: str, params_list: List[tuple]) -> sqlite3.Cursor:
        """Execute SQL statement with multiple parameter sets."""
        return self._conn.executemany(sql, params_list)

    def commit(self) -> None:
        """Commit transaction."""
        self._conn.commit()

    def get_tables(self) -> List[str]:
        """Get list of tables in database."""
        cursor = self.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )
        return [row[0] for row in cursor.fetchall()]

    def initialize_schema(self) -> None:
        """Create database schema."""
        # Tasks table
        self.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                status TEXT NOT NULL,
                priority TEXT NOT NULL,
                required_capabilities TEXT,
                payload TEXT,
                depends_on TEXT,
                assigned_to TEXT,
                created_at TEXT,
                completed_at TEXT,
                attempts INTEGER DEFAULT 0,
                max_retries INTEGER DEFAULT 3,
                error TEXT
            )
        """)

        # Workflows table
        self.execute("""
            CREATE TABLE IF NOT EXISTS workflows (
                name TEXT PRIMARY KEY,
                description TEXT,
                steps TEXT NOT NULL,
                metadata TEXT,
                created_at TEXT
            )
        """)

        # Executions table
        self.execute("""
            CREATE TABLE IF NOT EXISTS executions (
                execution_id TEXT PRIMARY KEY,
                workflow_name TEXT NOT NULL,
                status TEXT NOT NULL,
                context TEXT,
                step_executions TEXT,
                started_at TEXT,
                completed_at TEXT
            )
        """)

        # Agents metrics table
        self.execute("""
            CREATE TABLE IF NOT EXISTS agents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_id TEXT NOT NULL,
                task_id TEXT,
                success INTEGER,
                duration REAL,
                recorded_at TEXT
            )
        """)

        # API keys table (for auth)
        self.execute("""
            CREATE TABLE IF NOT EXISTS api_keys (
                key TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                owner TEXT NOT NULL,
                created_at TEXT,
                expires_at TEXT,
                revoked INTEGER DEFAULT 0
            )
        """)

        # Roles table (for auth)
        self.execute("""
            CREATE TABLE IF NOT EXISTS roles (
                name TEXT PRIMARY KEY,
                permissions TEXT NOT NULL,
                description TEXT
            )
        """)

        # Key-role assignments (for auth)
        self.execute("""
            CREATE TABLE IF NOT EXISTS key_roles (
                key TEXT NOT NULL,
                role TEXT NOT NULL,
                PRIMARY KEY (key, role)
            )
        """)

        self.commit()


# =============================================================================
# TASK REPOSITORY
# =============================================================================

class TaskRepository:
    """Repository for task persistence."""

    def __init__(self, db: Database):
        self.db = db

    def save(self, task: Task) -> None:
        """Save or update a task."""
        self.db.execute("""
            INSERT OR REPLACE INTO tasks
            (task_id, name, status, priority, required_capabilities, payload,
             depends_on, assigned_to, created_at, completed_at, attempts, max_retries, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            task.task_id,
            task.name,
            task.status.value,
            int(task.priority),  # IntEnum - store as int
            json.dumps(task.required_capabilities),
            json.dumps(task.payload) if task.payload else None,
            json.dumps(task.depends_on) if task.depends_on else None,
            task.assigned_to,
            task.created_at.isoformat() if task.created_at else None,
            task.completed_at.isoformat() if task.completed_at else None,
            task.attempts,
            task.max_retries,
            task.error
        ))
        self.db.commit()

    def get(self, task_id: str) -> Optional[Task]:
        """Get task by ID."""
        cursor = self.db.execute(
            "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
        )
        row = cursor.fetchone()

        if not row:
            return None

        return self._row_to_task(row)

    def delete(self, task_id: str) -> None:
        """Delete task."""
        self.db.execute("DELETE FROM tasks WHERE task_id = ?", (task_id,))
        self.db.commit()

    def list_all(self) -> List[Task]:
        """List all tasks."""
        cursor = self.db.execute("SELECT * FROM tasks")
        return [self._row_to_task(row) for row in cursor.fetchall()]

    def list_by_status(self, status: TaskStatus) -> List[Task]:
        """List tasks by status."""
        cursor = self.db.execute(
            "SELECT * FROM tasks WHERE status = ?", (status.value,)
        )
        return [self._row_to_task(row) for row in cursor.fetchall()]

    def _row_to_task(self, row: sqlite3.Row) -> Task:
        """Convert database row to Task object."""
        task = Task(
            task_id=row["task_id"],
            name=row["name"],
            required_capabilities=json.loads(row["required_capabilities"] or "[]"),
            priority=TaskPriority(int(row["priority"])),  # IntEnum from int
            payload=json.loads(row["payload"]) if row["payload"] else {},
            depends_on=json.loads(row["depends_on"]) if row["depends_on"] else []
        )
        task.status = TaskStatus(row["status"])
        task.assigned_to = row["assigned_to"]
        task.attempts = row["attempts"] or 0
        task.max_retries = row["max_retries"] or 3
        task.error = row["error"]

        if row["created_at"]:
            task.created_at = datetime.fromisoformat(row["created_at"])
        if row["completed_at"]:
            task.completed_at = datetime.fromisoformat(row["completed_at"])

        return task


# =============================================================================
# WORKFLOW REPOSITORY
# =============================================================================

class WorkflowRepository:
    """Repository for workflow persistence."""

    def __init__(self, db: Database):
        self.db = db

    def save(self, workflow: Workflow) -> None:
        """Save or update a workflow."""
        steps_data = [
            {
                "name": s.name,
                "agent": s.agent,
                "task": s.task,
                "required_capabilities": s.required_capabilities,
                "depends_on": s.depends_on,
                "timeout": s.timeout
            }
            for s in workflow.steps
        ]

        self.db.execute("""
            INSERT OR REPLACE INTO workflows
            (name, description, steps, metadata, created_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            workflow.name,
            workflow.description,
            json.dumps(steps_data),
            json.dumps(workflow.metadata),
            datetime.now().isoformat()
        ))
        self.db.commit()

    def get(self, name: str) -> Optional[Workflow]:
        """Get workflow by name."""
        cursor = self.db.execute(
            "SELECT * FROM workflows WHERE name = ?", (name,)
        )
        row = cursor.fetchone()

        if not row:
            return None

        return self._row_to_workflow(row)

    def delete(self, name: str) -> None:
        """Delete workflow."""
        self.db.execute("DELETE FROM workflows WHERE name = ?", (name,))
        self.db.commit()

    def list_all(self) -> List[Workflow]:
        """List all workflows."""
        cursor = self.db.execute("SELECT * FROM workflows")
        return [self._row_to_workflow(row) for row in cursor.fetchall()]

    def _row_to_workflow(self, row: sqlite3.Row) -> Workflow:
        """Convert database row to Workflow object."""
        steps_data = json.loads(row["steps"])
        steps = [
            WorkflowStep(
                name=s["name"],
                agent=s["agent"],
                task=s["task"],
                required_capabilities=s.get("required_capabilities", []),
                depends_on=s.get("depends_on", []),
                timeout=s.get("timeout", 300.0)
            )
            for s in steps_data
        ]

        return Workflow(
            name=row["name"],
            description=row["description"] or "",
            steps=steps,
            metadata=json.loads(row["metadata"]) if row["metadata"] else {}
        )


# =============================================================================
# EXECUTION REPOSITORY
# =============================================================================

class ExecutionRepository:
    """Repository for execution persistence."""

    def __init__(self, db: Database):
        self.db = db

    def save(self, execution: WorkflowExecution) -> None:
        """Save or update an execution."""
        step_data = {}
        for name, step in execution.step_executions.items():
            step_data[name] = {
                "step_name": step.step_name,
                "status": step.status.value,
                "started_at": step.started_at.isoformat() if step.started_at else None,
                "completed_at": step.completed_at.isoformat() if step.completed_at else None,
                "result": step.result,
                "error": step.error
            }

        self.db.execute("""
            INSERT OR REPLACE INTO executions
            (execution_id, workflow_name, status, context, step_executions,
             started_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            execution.execution_id,
            execution.workflow_name,
            execution.status.value,
            json.dumps(execution.context),
            json.dumps(step_data),
            execution.started_at.isoformat() if execution.started_at else None,
            execution.completed_at.isoformat() if execution.completed_at else None
        ))
        self.db.commit()

    def get(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get execution by ID."""
        cursor = self.db.execute(
            "SELECT * FROM executions WHERE execution_id = ?", (execution_id,)
        )
        row = cursor.fetchone()

        if not row:
            return None

        return self._row_to_execution(row)

    def delete(self, execution_id: str) -> None:
        """Delete execution."""
        self.db.execute("DELETE FROM executions WHERE execution_id = ?", (execution_id,))
        self.db.commit()

    def list_all(self) -> List[WorkflowExecution]:
        """List all executions."""
        cursor = self.db.execute("SELECT * FROM executions")
        return [self._row_to_execution(row) for row in cursor.fetchall()]

    def list_by_workflow(self, workflow_name: str) -> List[WorkflowExecution]:
        """List executions for a workflow."""
        cursor = self.db.execute(
            "SELECT * FROM executions WHERE workflow_name = ?", (workflow_name,)
        )
        return [self._row_to_execution(row) for row in cursor.fetchall()]

    def _row_to_execution(self, row: sqlite3.Row) -> WorkflowExecution:
        """Convert database row to WorkflowExecution object."""
        execution = WorkflowExecution(
            execution_id=row["execution_id"],
            workflow_name=row["workflow_name"],
            status=WorkflowStatus(row["status"]),
            context=json.loads(row["context"]) if row["context"] else {}
        )

        if row["started_at"]:
            execution.started_at = datetime.fromisoformat(row["started_at"])
        if row["completed_at"]:
            execution.completed_at = datetime.fromisoformat(row["completed_at"])

        step_data = json.loads(row["step_executions"]) if row["step_executions"] else {}
        for name, data in step_data.items():
            step = StepExecution(
                step_name=data["step_name"],
                status=StepStatus(data["status"]),
                result=data.get("result"),
                error=data.get("error")
            )
            if data.get("started_at"):
                step.started_at = datetime.fromisoformat(data["started_at"])
            if data.get("completed_at"):
                step.completed_at = datetime.fromisoformat(data["completed_at"])
            execution.step_executions[name] = step

        return execution


# =============================================================================
# AGENT METRICS REPOSITORY
# =============================================================================

class AgentMetricsRepository:
    """Repository for agent metrics."""

    def __init__(self, db: Database):
        self.db = db

    def record_execution(
        self,
        agent_id: str,
        task_id: str,
        success: bool,
        duration: float
    ) -> None:
        """Record an agent execution."""
        self.db.execute("""
            INSERT INTO agents (agent_id, task_id, success, duration, recorded_at)
            VALUES (?, ?, ?, ?, ?)
        """, (
            agent_id,
            task_id,
            1 if success else 0,
            duration,
            datetime.now().isoformat()
        ))
        self.db.commit()

    def get_metrics(self, agent_id: str) -> Dict[str, Any]:
        """Get metrics for an agent."""
        cursor = self.db.execute("""
            SELECT
                COUNT(*) as total,
                SUM(success) as successful,
                AVG(duration) as avg_duration
            FROM agents WHERE agent_id = ?
        """, (agent_id,))

        row = cursor.fetchone()

        total = row["total"] or 0
        successful = row["successful"] or 0
        avg_duration = row["avg_duration"] or 0.0

        return {
            "total_executions": total,
            "successful": successful,
            "failed": total - successful,
            "success_rate": (successful / total * 100) if total > 0 else 0,
            "avg_duration": avg_duration
        }


# =============================================================================
# PERSISTENT TASK QUEUE
# =============================================================================

class PersistentTaskQueue(TaskQueue):
    """Task queue with database persistence."""

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.repo = TaskRepository(db)

        # Load existing tasks
        self._load_tasks()

    def _load_tasks(self) -> None:
        """Load tasks from database."""
        tasks = self.repo.list_by_status(TaskStatus.PENDING)
        for task in tasks:
            super().enqueue(task)

    def enqueue(self, task: Task) -> None:
        """Add task to queue and persist."""
        super().enqueue(task)
        self.repo.save(task)

    def dequeue(self) -> Optional[Task]:
        """Remove and return next task."""
        task = super().dequeue()
        if task:
            self.repo.save(task)
        return task

    def complete(self, task_id: str, result: Optional[Dict] = None) -> None:
        """Mark task as completed."""
        super().complete(task_id, result)
        task = self.get(task_id)
        if task:
            self.repo.save(task)

    def fail(self, task_id: str, error: str) -> None:
        """Mark task as failed."""
        super().fail(task_id, error)
        task = self.get(task_id)
        if task:
            self.repo.save(task)


# =============================================================================
# PERSISTENT WORKFLOW ENGINE
# =============================================================================

class PersistentWorkflowEngine(WorkflowEngine):
    """Workflow engine with database persistence."""

    def __init__(self, runner: AgentRunner, db: Database):
        super().__init__(runner)
        self.db = db
        self.workflow_repo = WorkflowRepository(db)
        self.execution_repo = ExecutionRepository(db)

        # Load existing workflows
        self._load_workflows()

    def _load_workflows(self) -> None:
        """Load workflows from database."""
        workflows = self.workflow_repo.list_all()
        for workflow in workflows:
            self.workflows[workflow.name] = workflow

    def register_workflow(self, workflow: Workflow) -> None:
        """Register and persist workflow."""
        super().register_workflow(workflow)
        self.workflow_repo.save(workflow)

    def start(
        self,
        workflow_name: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Start workflow and persist execution."""
        exec_id = super().start(workflow_name, context)

        # Persist execution
        execution = self.get_execution_status(exec_id)
        if execution:
            self.execution_repo.save(execution)

        return exec_id

    def _execute_step(self, execution_id: str, step) -> None:
        """Execute step and persist."""
        super()._execute_step(execution_id, step)

        # Persist updated execution
        execution = self.get_execution_status(execution_id)
        if execution:
            self.execution_repo.save(execution)

    def _check_completion(self, execution_id: str) -> None:
        """Check completion and persist."""
        super()._check_completion(execution_id)

        # Persist updated execution
        execution = self.get_execution_status(execution_id)
        if execution:
            self.execution_repo.save(execution)


# =============================================================================
# CLI
# =============================================================================

def main():
    """CLI for database operations."""
    import argparse

    parser = argparse.ArgumentParser(description="Database Persistence")
    parser.add_argument("--init", help="Initialize database at path")
    parser.add_argument("--stats", help="Show database stats for path")

    args = parser.parse_args()

    if args.init:
        db = Database(f"sqlite:///{args.init}")
        db.initialize_schema()
        print(f"Initialized database: {args.init}")
        print(f"Tables: {', '.join(db.get_tables())}")
        db.close()

    elif args.stats:
        db = Database(f"sqlite:///{args.stats}")
        tables = db.get_tables()
        print(f"\nDatabase: {args.stats}")
        print("-" * 40)
        for table in tables:
            cursor = db.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  {table}: {count} rows")
        db.close()


if __name__ == "__main__":
    main()
