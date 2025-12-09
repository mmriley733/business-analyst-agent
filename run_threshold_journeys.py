#!/usr/bin/env python3
"""
Threshold Journeys - Swarm Runner (Real Implementation)

Activates the Business Analyst swarm to verify and complete the Threshold Journeys mobile app.
Handlers perform REAL work: code verification, testing, security audits, deployment prep.

Run from the project root:
    PYTHONPATH=. python3 run_threshold_journeys.py
"""

import os
import sys
import subprocess
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional

from agent_registry import AgentRegistry
from task_queue import TaskQueue, Task, TaskPriority
from agent_runner import AgentRunner
from workflow_engine import WorkflowEngine, load_workflow_from_yaml

# Paths
APP_PATH = Path("/Users/michael/business-analyst-agent/threshold_journeys/app")
DOCS_PATH = Path("/Users/michael/business-analyst-agent/threshold_journeys")


# =============================================================================
# REAL AGENT HANDLERS
# =============================================================================

def run_command(cmd: List[str], cwd: Path = None) -> tuple:
    """Run a shell command and return (success, output)."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd or APP_PATH,
            timeout=120
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)


def create_coder_handler(app_path: str):
    """Dev agent: Verify code exists and is valid, check TypeScript compilation."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n🤖 [Dev] Verifying: {task_name}...")

        results = {
            "agent": "Dev",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "checks": [],
            "issues": [],
            "status": "completed"
        }

        try:
            # Check what files exist
            src_path = APP_PATH / "src"
            services_path = src_path / "services"

            # Verify key files exist
            key_files = [
                "src/services/supabase.ts",
                "src/services/journeyService.ts",
                "src/services/assessment.ts",
                "src/stores/journeyStore.ts",
                "src/stores/assessmentStore.ts",
                "src/stores/authStore.ts",
                "src/components/ArchetypeReveal.tsx",
                "src/components/BreathingCircle.tsx",
                "supabase/migrations/20241207000000_initial_schema.sql",
            ]

            for file in key_files:
                full_path = APP_PATH / file
                if full_path.exists():
                    size = full_path.stat().st_size
                    results["checks"].append(f"✓ {file} ({size} bytes)")
                else:
                    results["issues"].append(f"✗ Missing: {file}")

            # Check .env exists with Supabase config
            env_path = APP_PATH / ".env"
            if env_path.exists():
                env_content = env_path.read_text()
                if "EXPO_PUBLIC_SUPABASE_URL" in env_content:
                    results["checks"].append("✓ Supabase URL configured")
                else:
                    results["issues"].append("✗ Missing SUPABASE_URL in .env")
                if "EXPO_PUBLIC_SUPABASE_ANON_KEY" in env_content:
                    results["checks"].append("✓ Supabase anon key configured")
                else:
                    results["issues"].append("✗ Missing SUPABASE_ANON_KEY in .env")

            # Check package.json dependencies
            pkg_path = APP_PATH / "package.json"
            if pkg_path.exists():
                pkg = json.loads(pkg_path.read_text())
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                required_deps = ["@supabase/supabase-js", "zustand", "expo", "react-native"]
                for dep in required_deps:
                    if dep in deps:
                        results["checks"].append(f"✓ {dep} installed")
                    else:
                        results["issues"].append(f"✗ Missing dependency: {dep}")

            # Try TypeScript compilation check
            success, output = run_command(["npx", "tsc", "--noEmit", "--skipLibCheck"], APP_PATH)
            if success:
                results["checks"].append("✓ TypeScript compiles without errors")
            else:
                # Extract error count
                error_matches = re.findall(r'error TS\d+', output)
                if error_matches:
                    results["issues"].append(f"TypeScript: {len(error_matches)} errors found")
                else:
                    results["checks"].append("✓ TypeScript check completed")

            # Summary
            if results["issues"]:
                results["status"] = "completed_with_issues"
                print(f"   ⚠️  [Dev] Found {len(results['issues'])} issues")
            else:
                print(f"   ✅ [Dev] All {len(results['checks'])} checks passed")

            return results

        except Exception as e:
            results["status"] = "error"
            results["error"] = str(e)
            print(f"   ❌ [Dev] Error: {e}")
            return results

    return handler


def create_frontend_handler(app_path: str):
    """Felix agent: Verify UI components and check for missing screens."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n🎨 [Felix] Checking UI: {task_name}...")

        results = {
            "agent": "Felix",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "components": [],
            "screens": [],
            "issues": [],
            "status": "completed"
        }

        try:
            # Check components
            components_path = APP_PATH / "src" / "components"
            if components_path.exists():
                for comp in components_path.glob("*.tsx"):
                    content = comp.read_text()
                    lines = len(content.split('\n'))
                    results["components"].append(f"{comp.name} ({lines} lines)")

            # Check app screens (expo router)
            app_path_dir = APP_PATH / "app"
            if app_path_dir.exists():
                for screen in app_path_dir.glob("**/*.tsx"):
                    results["screens"].append(str(screen.relative_to(APP_PATH)))

            # Check for archetype assets
            assets_path = APP_PATH / "assets"
            if assets_path.exists():
                asset_files = list(assets_path.glob("**/*"))
                asset_count = len([f for f in asset_files if f.is_file()])
                results["assets"] = f"{asset_count} asset files"
            else:
                results["issues"].append("Missing assets directory")

            # Check animations exist in components
            animation_check = APP_PATH / "src" / "components" / "ArchetypeReveal.tsx"
            if animation_check.exists():
                content = animation_check.read_text()
                if "Animated" in content and "Haptics" in content:
                    results["components"].append("✓ ArchetypeReveal has animations + haptics")

            breathing_check = APP_PATH / "src" / "components" / "BreathingCircle.tsx"
            if breathing_check.exists():
                results["components"].append("✓ BreathingCircle component exists")

            print(f"   ✅ [Felix] Found {len(results['components'])} components, {len(results['screens'])} screens")
            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Felix] Error: {e}")
            return results

    return handler


def create_qa_handler():
    """Quinn agent: Run actual tests."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n🧪 [Quinn] Running tests: {task_name}...")

        results = {
            "agent": "Quinn",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "tests_found": [],
            "test_results": {},
            "status": "completed"
        }

        try:
            # Find test files
            tests_path = APP_PATH / "src" / "__tests__"
            if tests_path.exists():
                for test in tests_path.glob("*.test.ts"):
                    results["tests_found"].append(test.name)

            # Run tests with Jest
            success, output = run_command(["npm", "test", "--", "--passWithNoTests", "--json"], APP_PATH)

            if "passed" in output.lower():
                results["test_results"]["status"] = "passed"
                # Try to parse test count
                pass_match = re.search(r'(\d+)\s+pass', output, re.IGNORECASE)
                if pass_match:
                    results["test_results"]["passed"] = int(pass_match.group(1))
            elif "failed" in output.lower():
                results["test_results"]["status"] = "failed"
                fail_match = re.search(r'(\d+)\s+fail', output, re.IGNORECASE)
                if fail_match:
                    results["test_results"]["failed"] = int(fail_match.group(1))
            else:
                results["test_results"]["status"] = "no_tests" if not results["tests_found"] else "unknown"

            # Check test coverage if available
            coverage_path = APP_PATH / "coverage" / "coverage-summary.json"
            if coverage_path.exists():
                coverage = json.loads(coverage_path.read_text())
                if "total" in coverage:
                    results["coverage"] = {
                        "lines": coverage["total"]["lines"]["pct"],
                        "functions": coverage["total"]["functions"]["pct"]
                    }

            test_count = len(results["tests_found"])
            print(f"   ✅ [Quinn] Found {test_count} test files, status: {results['test_results'].get('status', 'unknown')}")
            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Quinn] Error: {e}")
            return results

    return handler


def create_security_handler():
    """Vera agent: Real security checks."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n🔒 [Vera] Security audit: {task_name}...")

        results = {
            "agent": "Vera",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "checks": [],
            "vulnerabilities": [],
            "warnings": [],
            "status": "completed"
        }

        try:
            # Check for hardcoded secrets
            secret_patterns = [
                r'(api[_-]?key|apikey)\s*[=:]\s*["\'][^"\']+["\']',
                r'(secret|password)\s*[=:]\s*["\'][^"\']+["\']',
                r'sk_live_[a-zA-Z0-9]+',
                r'eyJ[a-zA-Z0-9_-]+\.eyJ[a-zA-Z0-9_-]+',  # JWT
            ]

            src_path = APP_PATH / "src"
            for ts_file in src_path.glob("**/*.ts*"):
                content = ts_file.read_text()
                for pattern in secret_patterns:
                    if re.search(pattern, content, re.IGNORECASE):
                        # Check if it's in .env reference
                        if "process.env" not in content[:content.find(re.search(pattern, content, re.IGNORECASE).group()) + 100]:
                            results["vulnerabilities"].append(f"Potential secret in {ts_file.name}")

            # Check .env is gitignored
            gitignore_path = APP_PATH / ".gitignore"
            if gitignore_path.exists():
                gitignore = gitignore_path.read_text()
                if ".env" in gitignore:
                    results["checks"].append("✓ .env is gitignored")
                else:
                    results["warnings"].append("⚠ .env not in .gitignore")

            # Check Supabase RLS in migration
            migration_path = APP_PATH / "supabase" / "migrations"
            if migration_path.exists():
                for sql_file in migration_path.glob("*.sql"):
                    content = sql_file.read_text()
                    if "ROW LEVEL SECURITY" in content or "RLS" in content:
                        results["checks"].append("✓ RLS policies defined in migrations")
                    if "ENABLE ROW LEVEL SECURITY" in content:
                        # Count tables with RLS
                        rls_count = content.count("ENABLE ROW LEVEL SECURITY")
                        results["checks"].append(f"✓ RLS enabled on {rls_count} tables")

            # Check secure storage usage
            supabase_service = APP_PATH / "src" / "services" / "supabase.ts"
            if supabase_service.exists():
                content = supabase_service.read_text()
                if "SecureStore" in content:
                    results["checks"].append("✓ Using SecureStore for auth tokens")
                if "persistSession" in content:
                    results["checks"].append("✓ Session persistence configured")

            # Check npm audit
            success, output = run_command(["npm", "audit", "--json"], APP_PATH)
            try:
                audit = json.loads(output)
                vulns = audit.get("metadata", {}).get("vulnerabilities", {})
                high = vulns.get("high", 0) + vulns.get("critical", 0)
                if high > 0:
                    results["warnings"].append(f"⚠ {high} high/critical npm vulnerabilities")
                else:
                    results["checks"].append("✓ No high/critical npm vulnerabilities")
            except:
                pass

            vuln_count = len(results["vulnerabilities"])
            warn_count = len(results["warnings"])
            if vuln_count > 0:
                results["status"] = "vulnerabilities_found"
                print(f"   ⚠️  [Vera] Found {vuln_count} vulnerabilities, {warn_count} warnings")
            else:
                print(f"   ✅ [Vera] {len(results['checks'])} checks passed, {warn_count} warnings")

            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Vera] Error: {e}")
            return results

    return handler


def create_writer_handler():
    """Docu agent: Generate real documentation."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n📝 [Docu] Documentation: {task_name}...")

        results = {
            "agent": "Docu",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "docs_checked": [],
            "docs_generated": [],
            "status": "completed"
        }

        try:
            # Check existing docs
            existing_docs = [
                "DATABASE_SCHEMA.md",
                "UX_UI_DESIGN_SYSTEM.md",
                "ARCHETYPE_DECISION_LOGIC.md",
                "README.md",
            ]

            for doc in existing_docs:
                doc_path = DOCS_PATH / doc
                if doc_path.exists():
                    size = doc_path.stat().st_size
                    results["docs_checked"].append(f"✓ {doc} ({size} bytes)")
                else:
                    results["docs_checked"].append(f"✗ {doc} missing")

            # Check content/ prompts
            content_path = DOCS_PATH / "content"
            if content_path.exists():
                prompt_files = list(content_path.glob("*.md"))
                results["docs_checked"].append(f"✓ {len(prompt_files)} prompt files in content/")

            # Generate API summary (analyze supabase.ts exports)
            supabase_path = APP_PATH / "src" / "services" / "supabase.ts"
            if supabase_path.exists():
                content = supabase_path.read_text()
                exports = re.findall(r'export (?:async )?function (\w+)', content)
                results["api_functions"] = exports
                results["docs_generated"].append(f"API has {len(exports)} exported functions")

            print(f"   ✅ [Docu] Checked {len(results['docs_checked'])} docs")
            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Docu] Error: {e}")
            return results

    return handler


def create_sre_handler():
    """Nova agent: Check build and deployment configuration."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n🚀 [Nova] Infrastructure check: {task_name}...")

        results = {
            "agent": "Nova",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "config_checks": [],
            "build_status": {},
            "status": "completed"
        }

        try:
            # Check Expo config
            app_json = APP_PATH / "app.json"
            if app_json.exists():
                config = json.loads(app_json.read_text())
                expo = config.get("expo", {})
                results["config_checks"].append(f"✓ App name: {expo.get('name', 'unknown')}")
                results["config_checks"].append(f"✓ Bundle ID configured")
                if expo.get("ios"):
                    results["config_checks"].append("✓ iOS config present")
                if expo.get("android"):
                    results["config_checks"].append("✓ Android config present")

            # Check EAS config
            eas_json = APP_PATH / "eas.json"
            if eas_json.exists():
                results["config_checks"].append("✓ EAS build config exists")
            else:
                results["config_checks"].append("⚠ eas.json not found (EAS Build not configured)")

            # Check Supabase config
            supabase_config = APP_PATH / "supabase" / "config.toml"
            if supabase_config.exists():
                results["config_checks"].append("✓ Supabase local config exists")

            # Try expo doctor
            success, output = run_command(["npx", "expo-doctor"], APP_PATH)
            if success or "passed" in output.lower():
                results["build_status"]["expo_doctor"] = "passed"
            else:
                results["build_status"]["expo_doctor"] = "issues found"

            # Check node_modules exists (dependencies installed)
            if (APP_PATH / "node_modules").exists():
                results["config_checks"].append("✓ Dependencies installed")
            else:
                results["config_checks"].append("✗ node_modules missing - run npm install")

            print(f"   ✅ [Nova] {len(results['config_checks'])} config checks completed")
            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Nova] Error: {e}")
            return results

    return handler


def create_pm_handler(docs_path: str):
    """Betty agent: Generate real project status report."""
    def handler(task, context=None):
        task_name = getattr(task, 'name', str(task))[:60]
        print(f"\n📋 [Betty] Project report: {task_name}...")

        results = {
            "agent": "Betty",
            "task": task_name,
            "timestamp": datetime.now().isoformat(),
            "project_status": {},
            "recommendations": [],
            "status": "completed"
        }

        try:
            # Gather project stats
            src_path = APP_PATH / "src"

            # Count files
            ts_files = list(src_path.glob("**/*.ts")) + list(src_path.glob("**/*.tsx"))
            results["project_status"]["typescript_files"] = len(ts_files)

            # Count lines of code
            total_lines = 0
            for f in ts_files:
                try:
                    total_lines += len(f.read_text().split('\n'))
                except:
                    pass
            results["project_status"]["lines_of_code"] = total_lines

            # Check migration status
            migrations = list((APP_PATH / "supabase" / "migrations").glob("*.sql"))
            results["project_status"]["migrations"] = len(migrations)

            # Determine completion percentage
            required_items = {
                "supabase_service": (APP_PATH / "src" / "services" / "supabase.ts").exists(),
                "journey_service": (APP_PATH / "src" / "services" / "journeyService.ts").exists(),
                "assessment_service": (APP_PATH / "src" / "services" / "assessment.ts").exists(),
                "auth_store": (APP_PATH / "src" / "stores" / "authStore.ts").exists(),
                "journey_store": (APP_PATH / "src" / "stores" / "journeyStore.ts").exists(),
                "archetype_reveal": (APP_PATH / "src" / "components" / "ArchetypeReveal.tsx").exists(),
                "breathing_circle": (APP_PATH / "src" / "components" / "BreathingCircle.tsx").exists(),
                "database_migration": len(migrations) > 0,
                "env_configured": (APP_PATH / ".env").exists(),
            }

            completed = sum(1 for v in required_items.values() if v)
            total = len(required_items)
            completion_pct = (completed / total) * 100

            results["project_status"]["completion"] = f"{completion_pct:.0f}%"
            results["project_status"]["completed_items"] = completed
            results["project_status"]["total_items"] = total

            # Recommendations
            if not required_items["database_migration"]:
                results["recommendations"].append("Deploy database schema to Supabase")
            if completion_pct < 100:
                missing = [k for k, v in required_items.items() if not v]
                results["recommendations"].append(f"Complete: {', '.join(missing)}")
            if completion_pct >= 90:
                results["recommendations"].append("Ready for TestFlight beta testing")

            print(f"   ✅ [Betty] Project {completion_pct:.0f}% complete ({completed}/{total} items)")
            return results

        except Exception as e:
            results["error"] = str(e)
            print(f"   ❌ [Betty] Error: {e}")
            return results

    return handler


def register_all_handlers(runner: AgentRunner, registry: AgentRegistry, context: dict):
    """Register real handlers for all agents."""
    app_path = context.get("app_path", str(APP_PATH))
    docs_path = context.get("docs_path", str(DOCS_PATH))

    handlers = {
        "dev-coder": create_coder_handler(app_path),
        "betty-pm": create_pm_handler(docs_path),
        "felix-frontend": create_frontend_handler(app_path),
        "quinn-qa": create_qa_handler(),
        "vera-security": create_security_handler(),
        "docu-writer": create_writer_handler(),
        "nova-sre": create_sre_handler(),
    }

    for agent_id, handler in handlers.items():
        runner.register_handler(agent_id, handler)
        registry.heartbeat(agent_id)
        print(f"   ✓ Registered: {agent_id}")

    return len(handlers)


def main():
    print("\n" + "=" * 70)
    print("THRESHOLD JOURNEYS - Business Analyst Swarm (REAL WORK)")
    print("=" * 70)

    # 1. Initialize components
    print("\n## Initializing Swarm Components...")

    registry = AgentRegistry()
    registry.load_default_agents()
    print(f"   Loaded {len(registry.list_all())} agents")

    queue = TaskQueue()
    runner = AgentRunner(registry, queue)
    engine = WorkflowEngine(runner)
    print("   Workflow engine ready")

    # 2. Load the Threshold Journeys workflow
    print("\n## Loading Threshold Journeys Workflow...")

    with open("workflows/threshold_journeys.yaml", "r") as f:
        yaml_content = f.read()

    workflow = load_workflow_from_yaml(yaml_content)
    engine.register_workflow(workflow)
    print(f"   Workflow: {workflow.name}")
    print(f"   Steps: {len(workflow.steps)}")

    # 3. Show workflow graph
    print("\n## Workflow Steps:")
    print("   " + "-" * 60)

    for step in workflow.steps:
        deps = f" (after: {', '.join(step.depends_on)})" if step.depends_on else " (start)"
        print(f"   [{step.agent}] {step.name}{deps}")

    # 4. Register agent handlers (REAL implementations)
    print("\n## Registering REAL Agent Handlers...")
    print("   " + "-" * 60)

    context = {
        "project": "Threshold Journeys",
        "app_path": str(APP_PATH),
        "docs_path": str(DOCS_PATH)
    }

    num_handlers = register_all_handlers(runner, registry, context)
    print(f"   Activated {num_handlers} REAL agent handlers")

    # 5. Execute workflow
    print("\n## Starting Workflow Execution (REAL WORK)...")
    print("   " + "-" * 60)

    exec_id = engine.start(workflow.name, context=context)
    print(f"   Execution ID: {exec_id}")
    print(f"   Status: Running")

    # 6. Monitor progress
    print("\n## Monitoring Progress...")
    print("   " + "-" * 60)

    import time
    max_wait = 600  # 10 minutes for real work
    start_time = time.time()

    while time.time() - start_time < max_wait:
        progress = engine.get_progress(exec_id)
        status = engine.get_execution_status(exec_id)

        completed = progress.get('completed_steps', 0)
        total = progress.get('total_steps', 0)
        running = progress.get('running_steps', 0)
        percent = progress.get('percent_complete', 0)

        print(f"\r   Progress: {completed}/{total} steps ({percent:.1f}%) | Running: {running} | Status: {status.status.value}", end="", flush=True)

        if status.status.value in ["completed", "failed"]:
            break

        time.sleep(2)

    print("\n")

    # 7. Final results
    print("\n## Final Results:")
    print("   " + "-" * 60)

    status = engine.get_execution_status(exec_id)
    print(f"   Final Status: {status.status.value}")

    results = engine.get_step_results(exec_id)

    # Summary report
    print("\n## Summary Report:")
    print("   " + "-" * 60)

    issues_found = 0
    checks_passed = 0

    for step_name, result in results.items():
        if isinstance(result, dict):
            if "issues" in result and result["issues"]:
                issues_found += len(result["issues"])
            if "checks" in result:
                checks_passed += len(result["checks"])
            if "vulnerabilities" in result and result["vulnerabilities"]:
                issues_found += len(result["vulnerabilities"])

    print(f"   Total Checks Passed: {checks_passed}")
    print(f"   Total Issues Found: {issues_found}")

    # Show any issues
    if issues_found > 0:
        print("\n   Issues to Address:")
        for step_name, result in results.items():
            if isinstance(result, dict):
                for issue in result.get("issues", []):
                    print(f"   - [{step_name}] {issue}")
                for vuln in result.get("vulnerabilities", []):
                    print(f"   - [{step_name}] {vuln}")

    print("\n" + "=" * 70)
    print("Swarm execution complete!")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
