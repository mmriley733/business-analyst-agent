"""
Tests for Monitoring & Observability (Phase 7.4)

TDD RED Phase: Writing tests before implementation.
These tests define the expected behavior of the observability system.
"""

import pytest
import time
import json
from datetime import datetime
from io import StringIO


# =============================================================================
# TEST: Structured Logging
# =============================================================================

class TestStructuredLogging:
    """Tests for structured logging with correlation IDs."""

    def test_create_logger(self):
        """Should create structured logger."""
        from observability import StructuredLogger

        logger = StructuredLogger(name="test")

        assert logger is not None

    def test_log_with_correlation_id(self):
        """Should include correlation ID in logs."""
        from observability import StructuredLogger

        output = StringIO()
        logger = StructuredLogger(name="test", stream=output)

        logger.info("Test message", correlation_id="req-123")

        log_output = output.getvalue()
        assert "req-123" in log_output

    def test_log_structured_data(self):
        """Should log structured data as JSON."""
        from observability import StructuredLogger

        output = StringIO()
        logger = StructuredLogger(name="test", stream=output, format="json")

        logger.info("Test", data={"key": "value"})

        log_output = output.getvalue()
        parsed = json.loads(log_output.strip())
        assert parsed["data"]["key"] == "value"

    def test_log_levels(self):
        """Should support multiple log levels."""
        from observability import StructuredLogger

        output = StringIO()
        logger = StructuredLogger(name="test", stream=output, level="DEBUG")

        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")

        log_output = output.getvalue()
        assert "DEBUG" in log_output
        assert "INFO" in log_output
        assert "WARNING" in log_output
        assert "ERROR" in log_output

    def test_log_context_propagation(self):
        """Should propagate context across log calls."""
        from observability import StructuredLogger

        output = StringIO()
        logger = StructuredLogger(name="test", stream=output, format="json")

        with logger.context(request_id="req-456", user="alice"):
            logger.info("First message")
            logger.info("Second message")

        log_output = output.getvalue()
        lines = [json.loads(line) for line in log_output.strip().split("\n")]
        assert all(l["request_id"] == "req-456" for l in lines)
        assert all(l["user"] == "alice" for l in lines)


# =============================================================================
# TEST: Metrics Export (Prometheus)
# =============================================================================

class TestMetricsExport:
    """Tests for Prometheus metrics export."""

    def test_create_metrics_registry(self):
        """Should create metrics registry."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()

        assert registry is not None

    def test_counter_metric(self):
        """Should support counter metrics."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()
        counter = registry.counter("requests_total", "Total requests")

        counter.inc()
        counter.inc()
        counter.inc(5)

        assert counter.value() == 7

    def test_gauge_metric(self):
        """Should support gauge metrics."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()
        gauge = registry.gauge("active_tasks", "Active tasks")

        gauge.set(5)
        gauge.inc()
        gauge.dec()
        gauge.dec()

        assert gauge.value() == 4

    def test_histogram_metric(self):
        """Should support histogram metrics."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()
        histogram = registry.histogram("request_duration", "Request duration")

        histogram.observe(0.1)
        histogram.observe(0.2)
        histogram.observe(0.5)

        stats = histogram.stats()
        assert stats["count"] == 3
        assert stats["sum"] == pytest.approx(0.8)

    def test_metric_labels(self):
        """Should support metric labels."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()
        counter = registry.counter("requests_total", "Total requests", labels=["method", "status"])

        counter.labels(method="GET", status="200").inc()
        counter.labels(method="POST", status="201").inc()
        counter.labels(method="GET", status="200").inc()

        assert counter.labels(method="GET", status="200").value() == 2
        assert counter.labels(method="POST", status="201").value() == 1

    def test_prometheus_format_export(self):
        """Should export metrics in Prometheus format."""
        from observability import MetricsRegistry

        registry = MetricsRegistry()
        counter = registry.counter("http_requests_total", "Total HTTP requests")
        counter.inc(10)

        output = registry.export_prometheus()

        assert "# HELP http_requests_total Total HTTP requests" in output
        assert "# TYPE http_requests_total counter" in output
        assert "http_requests_total 10" in output


# =============================================================================
# TEST: Distributed Tracing
# =============================================================================

class TestDistributedTracing:
    """Tests for distributed tracing support."""

    def test_create_tracer(self):
        """Should create tracer."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")

        assert tracer is not None

    def test_create_span(self):
        """Should create trace span."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        span = tracer.start_span("test-operation")

        assert span is not None
        assert span.operation_name == "test-operation"

    def test_span_has_trace_id(self):
        """Span should have trace ID."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        span = tracer.start_span("test-op")

        assert span.trace_id is not None
        assert len(span.trace_id) > 0

    def test_span_has_span_id(self):
        """Span should have unique span ID."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        span1 = tracer.start_span("op1")
        span2 = tracer.start_span("op2")

        assert span1.span_id != span2.span_id

    def test_child_span_inherits_trace_id(self):
        """Child span should inherit parent's trace ID."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        parent = tracer.start_span("parent")
        child = tracer.start_span("child", parent=parent)

        assert child.trace_id == parent.trace_id
        assert child.parent_id == parent.span_id

    def test_span_timing(self):
        """Should track span duration."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")

        with tracer.span("timed-op") as span:
            time.sleep(0.1)

        assert span.duration >= 0.1

    def test_span_tags(self):
        """Should support span tags."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        span = tracer.start_span("tagged-op")
        span.set_tag("http.method", "GET")
        span.set_tag("http.status_code", 200)

        assert span.tags["http.method"] == "GET"
        assert span.tags["http.status_code"] == 200

    def test_span_logs(self):
        """Should support span logs/events."""
        from observability import Tracer

        tracer = Tracer(service_name="test-service")
        span = tracer.start_span("logged-op")
        span.log("Starting operation")
        span.log("Operation completed", level="info")

        assert len(span.logs) == 2


# =============================================================================
# TEST: Alerting
# =============================================================================

class TestAlerting:
    """Tests for alerting on failed workflows."""

    def test_create_alerter(self):
        """Should create alerter."""
        from observability import Alerter

        alerter = Alerter()

        assert alerter is not None

    def test_register_alert_rule(self):
        """Should register alert rules."""
        from observability import Alerter, AlertRule

        alerter = Alerter()
        rule = AlertRule(
            name="high-failure-rate",
            condition=lambda metrics: metrics.get("failure_rate", 0) > 0.5,
            severity="critical"
        )

        alerter.register_rule(rule)

        assert "high-failure-rate" in alerter.list_rules()

    def test_evaluate_alert_rules(self):
        """Should evaluate alert rules against metrics."""
        from observability import Alerter, AlertRule

        alerter = Alerter()
        alerter.register_rule(AlertRule(
            name="high-failure-rate",
            condition=lambda m: m.get("failure_rate", 0) > 0.5,
            severity="critical"
        ))

        metrics = {"failure_rate": 0.8}
        alerts = alerter.evaluate(metrics)

        assert len(alerts) == 1
        assert alerts[0].rule_name == "high-failure-rate"

    def test_alert_handler(self):
        """Should call alert handler when triggered."""
        from observability import Alerter, AlertRule

        alerts_received = []

        def handler(alert):
            alerts_received.append(alert)

        alerter = Alerter()
        alerter.on_alert(handler)
        alerter.register_rule(AlertRule(
            name="test-rule",
            condition=lambda m: True,
            severity="warning"
        ))

        alerter.evaluate({"any": "value"})

        assert len(alerts_received) == 1

    def test_workflow_failure_alert(self):
        """Should alert on workflow failures."""
        from observability import WorkflowMonitor, Alerter, AlertRule

        alerter = Alerter()
        alerter.register_rule(AlertRule(
            name="workflow-failed",
            condition=lambda m: m.get("workflow_failures", 0) > 0,
            severity="critical"
        ))

        monitor = WorkflowMonitor(alerter=alerter)
        monitor.record_failure("test-workflow", "Step failed")

        alerts = alerter.evaluate(monitor.get_metrics())
        assert len(alerts) >= 1


# =============================================================================
# TEST: Integration with Existing Components
# =============================================================================

class TestObservabilityIntegration:
    """Tests for observability integration."""

    def test_instrument_task_queue(self):
        """Should instrument task queue with metrics."""
        from observability import MetricsRegistry, instrument_task_queue
        from task_queue import TaskQueue, Task

        registry = MetricsRegistry()
        queue = TaskQueue()
        instrumented = instrument_task_queue(queue, registry)

        instrumented.enqueue(Task(task_id="t1", name="Test", required_capabilities=[]))
        instrumented.enqueue(Task(task_id="t2", name="Test", required_capabilities=[]))
        instrumented.dequeue()

        output = registry.export_prometheus()
        assert "tasks_enqueued_total" in output
        assert "tasks_dequeued_total" in output

    def test_instrument_workflow_engine(self):
        """Should instrument workflow engine with tracing."""
        from observability import Tracer, instrument_workflow_engine
        from workflow_engine import WorkflowEngine, Workflow, WorkflowStep
        from agent_runner import AgentRunner
        from agent_registry import AgentRegistry
        from task_queue import TaskQueue

        tracer = Tracer(service_name="agent-suite")
        registry = AgentRegistry()
        runner = AgentRunner(registry, TaskQueue())
        engine = WorkflowEngine(runner)

        instrumented = instrument_workflow_engine(engine, tracer)

        # Register handler and workflow
        runner.register_handler("test-agent", lambda t, c: {"result": "ok"})
        instrumented.register_workflow(Workflow(
            name="traced-wf",
            steps=[WorkflowStep(name="step1", agent="test-agent", task="Test")]
        ))

        exec_id = instrumented.start("traced-wf")

        # Should have created spans
        spans = tracer.get_spans()
        assert len(spans) > 0

    def test_observability_fastapi_middleware(self):
        """Should provide FastAPI middleware for observability."""
        from observability import create_observability_middleware, MetricsRegistry, Tracer
        from fastapi import FastAPI
        from fastapi.testclient import TestClient

        registry = MetricsRegistry()
        tracer = Tracer(service_name="api")

        app = FastAPI()
        app = create_observability_middleware(app, registry, tracer)

        @app.get("/test")
        def test_endpoint():
            return {"status": "ok"}

        client = TestClient(app)
        client.get("/test")
        client.get("/test")

        output = registry.export_prometheus()
        assert "http_requests_total" in output
