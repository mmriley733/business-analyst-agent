"""
Visual Regression Testing System
Owner: Quinn (QA Agent)

Automated screenshot comparison and visual diff detection for UI changes.
"""

import base64
import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


class DiffAlgorithm(Enum):
    """Visual diff algorithms."""
    PIXEL = "pixel"           # Exact pixel comparison
    PERCEPTUAL = "perceptual" # Human-perception based
    STRUCTURAL = "structural" # Layout/structure based


class ComparisonResult(Enum):
    """Result of visual comparison."""
    MATCH = "match"
    MISMATCH = "mismatch"
    NEW_BASELINE = "new_baseline"
    MISSING_BASELINE = "missing_baseline"


class ApprovalStatus(Enum):
    """Approval status for visual changes."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass
class Viewport:
    """Screen viewport configuration."""
    name: str
    width: int
    height: int
    device_scale_factor: float = 1.0
    is_mobile: bool = False
    has_touch: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "device_scale_factor": self.device_scale_factor,
            "is_mobile": self.is_mobile,
        }


# Common viewport presets
VIEWPORTS = {
    "desktop": Viewport("desktop", 1920, 1080),
    "laptop": Viewport("laptop", 1366, 768),
    "tablet": Viewport("tablet", 768, 1024, is_mobile=True, has_touch=True),
    "tablet_landscape": Viewport("tablet_landscape", 1024, 768, is_mobile=True, has_touch=True),
    "mobile": Viewport("mobile", 375, 812, device_scale_factor=3.0, is_mobile=True, has_touch=True),
    "mobile_small": Viewport("mobile_small", 320, 568, device_scale_factor=2.0, is_mobile=True, has_touch=True),
}


@dataclass
class Screenshot:
    """Captured screenshot data."""
    id: str
    name: str
    url: str
    viewport: Viewport
    image_data: bytes
    timestamp: datetime = field(default_factory=datetime.now)
    selector: Optional[str] = None  # CSS selector if element screenshot
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def hash(self) -> str:
        """Generate hash of image data."""
        return hashlib.sha256(self.image_data).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "viewport": self.viewport.to_dict(),
            "hash": self.hash,
            "timestamp": self.timestamp.isoformat(),
            "selector": self.selector,
        }


@dataclass
class DiffRegion:
    """A region where visual differences were detected."""
    x: int
    y: int
    width: int
    height: int
    diff_percentage: float
    severity: str = "medium"  # low, medium, high

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bounds": {"x": self.x, "y": self.y, "width": self.width, "height": self.height},
            "diff_percentage": f"{self.diff_percentage:.2f}%",
            "severity": self.severity,
        }


@dataclass
class VisualDiff:
    """Result of comparing two screenshots."""
    baseline: Screenshot
    current: Screenshot
    result: ComparisonResult
    diff_percentage: float = 0.0
    diff_regions: List[DiffRegion] = field(default_factory=list)
    diff_image_data: Optional[bytes] = None
    algorithm: DiffAlgorithm = DiffAlgorithm.PIXEL
    threshold: float = 0.1
    analysis_time_ms: float = 0.0

    @property
    def is_passing(self) -> bool:
        """Check if diff passes threshold."""
        return self.diff_percentage <= self.threshold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "baseline_id": self.baseline.id,
            "current_id": self.current.id,
            "result": self.result.value,
            "diff_percentage": f"{self.diff_percentage:.2f}%",
            "passing": self.is_passing,
            "threshold": f"{self.threshold:.2f}%",
            "regions": [r.to_dict() for r in self.diff_regions],
            "algorithm": self.algorithm.value,
            "analysis_time_ms": self.analysis_time_ms,
        }


@dataclass
class VisualTestCase:
    """A visual regression test case."""
    id: str
    name: str
    url: str
    viewports: List[Viewport] = field(default_factory=lambda: [VIEWPORTS["desktop"]])
    selectors: List[str] = field(default_factory=list)  # Empty = full page
    wait_for: Optional[str] = None  # CSS selector to wait for
    wait_timeout_ms: int = 5000
    hide_selectors: List[str] = field(default_factory=list)  # Elements to hide
    threshold: float = 0.1
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "viewports": [v.to_dict() for v in self.viewports],
            "threshold": self.threshold,
            "tags": self.tags,
        }


@dataclass
class VisualTestResult:
    """Result of running a visual test."""
    test_case: VisualTestCase
    diffs: List[VisualDiff]
    status: str = "pending"  # pending, passed, failed, error
    error_message: Optional[str] = None
    run_time_ms: float = 0.0
    approval_status: ApprovalStatus = ApprovalStatus.PENDING
    approver: Optional[str] = None
    approval_notes: str = ""

    @property
    def is_passing(self) -> bool:
        """Check if all diffs pass."""
        return all(d.is_passing for d in self.diffs)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_case": self.test_case.to_dict(),
            "status": self.status,
            "passing": self.is_passing,
            "diffs": [d.to_dict() for d in self.diffs],
            "run_time_ms": self.run_time_ms,
            "approval_status": self.approval_status.value,
        }


class PixelDiffEngine:
    """
    Pixel-by-pixel comparison engine.
    """

    def __init__(self, threshold: float = 0.1):
        self._threshold = threshold

    def compare(
        self,
        baseline_data: bytes,
        current_data: bytes,
        ignore_regions: Optional[List[Tuple[int, int, int, int]]] = None,
    ) -> Tuple[float, List[DiffRegion], bytes]:
        """
        Compare two images pixel by pixel.

        Returns:
            Tuple of (diff_percentage, diff_regions, diff_image_data)
        """
        # In a real implementation, this would use PIL/Pillow or similar
        # For now, we'll simulate the comparison

        baseline_hash = hashlib.sha256(baseline_data).hexdigest()
        current_hash = hashlib.sha256(current_data).hexdigest()

        if baseline_hash == current_hash:
            return 0.0, [], baseline_data

        # Simulate finding differences
        # In reality, we'd iterate through pixels
        simulated_diff = abs(hash(baseline_hash) - hash(current_hash)) % 100 / 10.0

        diff_regions = []
        if simulated_diff > 0:
            diff_regions.append(DiffRegion(
                x=100, y=100,
                width=50, height=50,
                diff_percentage=simulated_diff,
                severity="medium" if simulated_diff < 5 else "high",
            ))

        return simulated_diff, diff_regions, current_data


class PerceptualDiffEngine:
    """
    Perceptual diff engine using structural similarity.
    More forgiving of anti-aliasing and minor rendering differences.
    """

    def __init__(self, threshold: float = 0.5):
        self._threshold = threshold

    def compare(
        self,
        baseline_data: bytes,
        current_data: bytes,
    ) -> Tuple[float, List[DiffRegion], bytes]:
        """
        Compare images using perceptual similarity.

        Uses SSIM (Structural Similarity Index) concept.
        """
        baseline_hash = hashlib.sha256(baseline_data).hexdigest()
        current_hash = hashlib.sha256(current_data).hexdigest()

        if baseline_hash == current_hash:
            return 0.0, [], baseline_data

        # Simulate perceptual comparison
        # Real implementation would use skimage.metrics.structural_similarity
        simulated_diff = abs(hash(baseline_hash) - hash(current_hash)) % 50 / 10.0

        diff_regions = []
        if simulated_diff > self._threshold:
            diff_regions.append(DiffRegion(
                x=0, y=0,
                width=100, height=100,
                diff_percentage=simulated_diff,
                severity="low" if simulated_diff < 2 else "medium",
            ))

        return simulated_diff, diff_regions, current_data


class BaselineManager:
    """
    Manages baseline screenshots for comparison.
    """

    def __init__(self, baseline_dir: str = "./visual_baselines"):
        self._baseline_dir = Path(baseline_dir)
        self._baseline_dir.mkdir(parents=True, exist_ok=True)
        self._metadata_file = self._baseline_dir / "metadata.json"
        self._metadata: Dict[str, Any] = self._load_metadata()

    def _load_metadata(self) -> Dict[str, Any]:
        """Load baseline metadata."""
        if self._metadata_file.exists():
            with open(self._metadata_file, "r") as f:
                return json.load(f)
        return {"baselines": {}, "created_at": datetime.now().isoformat()}

    def _save_metadata(self):
        """Save baseline metadata."""
        with open(self._metadata_file, "w") as f:
            json.dump(self._metadata, f, indent=2)

    def get_baseline_key(
        self,
        test_id: str,
        viewport: Viewport,
        selector: Optional[str] = None,
    ) -> str:
        """Generate unique key for a baseline."""
        parts = [test_id, viewport.name]
        if selector:
            parts.append(hashlib.md5(selector.encode()).hexdigest()[:8])
        return "_".join(parts)

    def has_baseline(
        self,
        test_id: str,
        viewport: Viewport,
        selector: Optional[str] = None,
    ) -> bool:
        """Check if baseline exists."""
        key = self.get_baseline_key(test_id, viewport, selector)
        return key in self._metadata["baselines"]

    def get_baseline(
        self,
        test_id: str,
        viewport: Viewport,
        selector: Optional[str] = None,
    ) -> Optional[Screenshot]:
        """Retrieve a baseline screenshot."""
        key = self.get_baseline_key(test_id, viewport, selector)

        if key not in self._metadata["baselines"]:
            return None

        meta = self._metadata["baselines"][key]
        image_path = self._baseline_dir / f"{key}.png"

        if not image_path.exists():
            return None

        with open(image_path, "rb") as f:
            image_data = f.read()

        return Screenshot(
            id=key,
            name=meta["name"],
            url=meta["url"],
            viewport=Viewport(**meta["viewport"]),
            image_data=image_data,
            timestamp=datetime.fromisoformat(meta["timestamp"]),
            selector=meta.get("selector"),
        )

    def save_baseline(self, screenshot: Screenshot) -> str:
        """Save a new baseline."""
        key = self.get_baseline_key(
            screenshot.name,
            screenshot.viewport,
            screenshot.selector,
        )

        # Save image
        image_path = self._baseline_dir / f"{key}.png"
        with open(image_path, "wb") as f:
            f.write(screenshot.image_data)

        # Update metadata
        self._metadata["baselines"][key] = {
            "name": screenshot.name,
            "url": screenshot.url,
            "viewport": screenshot.viewport.to_dict(),
            "hash": screenshot.hash,
            "timestamp": screenshot.timestamp.isoformat(),
            "selector": screenshot.selector,
        }
        self._save_metadata()

        return key

    def update_baseline(self, screenshot: Screenshot) -> str:
        """Update an existing baseline."""
        return self.save_baseline(screenshot)

    def delete_baseline(
        self,
        test_id: str,
        viewport: Viewport,
        selector: Optional[str] = None,
    ) -> bool:
        """Delete a baseline."""
        key = self.get_baseline_key(test_id, viewport, selector)

        if key not in self._metadata["baselines"]:
            return False

        # Remove image
        image_path = self._baseline_dir / f"{key}.png"
        if image_path.exists():
            image_path.unlink()

        # Remove metadata
        del self._metadata["baselines"][key]
        self._save_metadata()

        return True

    def list_baselines(self) -> List[Dict[str, Any]]:
        """List all baselines."""
        return [
            {"key": k, **v}
            for k, v in self._metadata["baselines"].items()
        ]


class ScreenshotCapture:
    """
    Captures screenshots using headless browser.
    """

    def __init__(self):
        self._browser = None  # Would be Playwright/Puppeteer browser instance

    async def capture(
        self,
        url: str,
        viewport: Viewport,
        test_name: str,
        selector: Optional[str] = None,
        wait_for: Optional[str] = None,
        wait_timeout_ms: int = 5000,
        hide_selectors: Optional[List[str]] = None,
    ) -> Screenshot:
        """
        Capture a screenshot.

        In real implementation, this would use Playwright or Puppeteer.
        """
        # Simulate screenshot capture
        screenshot_id = hashlib.md5(
            f"{url}:{viewport.name}:{selector or 'full'}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        # Simulated image data (in reality would be actual screenshot bytes)
        simulated_image = self._generate_simulated_image(url, viewport)

        return Screenshot(
            id=screenshot_id,
            name=test_name,
            url=url,
            viewport=viewport,
            image_data=simulated_image,
            selector=selector,
            metadata={
                "wait_for": wait_for,
                "hidden_elements": hide_selectors or [],
            },
        )

    def _generate_simulated_image(self, url: str, viewport: Viewport) -> bytes:
        """Generate simulated image data for testing."""
        # In reality, this would be actual screenshot bytes
        content = f"Screenshot of {url} at {viewport.width}x{viewport.height}"
        return content.encode()

    async def capture_element(
        self,
        url: str,
        selector: str,
        viewport: Viewport,
        test_name: str,
    ) -> Screenshot:
        """Capture screenshot of a specific element."""
        return await self.capture(
            url=url,
            viewport=viewport,
            test_name=test_name,
            selector=selector,
        )

    async def capture_full_page(
        self,
        url: str,
        viewport: Viewport,
        test_name: str,
    ) -> Screenshot:
        """Capture full page screenshot with scroll."""
        return await self.capture(
            url=url,
            viewport=viewport,
            test_name=test_name,
        )


class VisualDiffReport:
    """
    Generates visual diff reports.
    """

    def __init__(self, output_dir: str = "./visual_reports"):
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)

    def generate_report(
        self,
        results: List[VisualTestResult],
        report_name: str = "visual_regression_report",
    ) -> str:
        """Generate HTML report of visual test results."""
        total_tests = len(results)
        passed = sum(1 for r in results if r.is_passing)
        failed = total_tests - passed

        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Visual Regression Report</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 20px; }}
        .summary {{ background: #f5f5f5; padding: 20px; border-radius: 8px; margin-bottom: 20px; }}
        .passed {{ color: #22c55e; }}
        .failed {{ color: #ef4444; }}
        .test-card {{ border: 1px solid #e5e5e5; border-radius: 8px; padding: 16px; margin-bottom: 16px; }}
        .test-card.failing {{ border-color: #ef4444; }}
        .diff-image {{ max-width: 100%; border: 1px solid #ccc; }}
        .region {{ background: rgba(239, 68, 68, 0.1); padding: 8px; margin: 4px 0; border-radius: 4px; }}
        .approval-pending {{ background: #fef3c7; padding: 8px; border-radius: 4px; }}
    </style>
</head>
<body>
    <h1>Visual Regression Report</h1>
    <p>Generated: {datetime.now().isoformat()}</p>

    <div class="summary">
        <h2>Summary</h2>
        <p>Total Tests: {total_tests}</p>
        <p class="passed">Passed: {passed}</p>
        <p class="failed">Failed: {failed}</p>
        <p>Pass Rate: {(passed/total_tests*100) if total_tests > 0 else 0:.1f}%</p>
    </div>

    <h2>Test Results</h2>
"""

        for result in results:
            status_class = "" if result.is_passing else "failing"
            status_text = "PASSED" if result.is_passing else "FAILED"
            status_color = "passed" if result.is_passing else "failed"

            html += f"""
    <div class="test-card {status_class}">
        <h3>{result.test_case.name}</h3>
        <p>URL: {result.test_case.url}</p>
        <p>Status: <span class="{status_color}">{status_text}</span></p>
        <p>Run Time: {result.run_time_ms:.0f}ms</p>
"""

            if result.approval_status == ApprovalStatus.PENDING and not result.is_passing:
                html += """
        <div class="approval-pending">
            <strong>Approval Required</strong>
            <p>This visual change needs review and approval.</p>
        </div>
"""

            for diff in result.diffs:
                html += f"""
        <div class="diff-details">
            <h4>Viewport: {diff.baseline.viewport.name}</h4>
            <p>Diff: {diff.diff_percentage:.2f}% (threshold: {diff.threshold:.2f}%)</p>
            <p>Algorithm: {diff.algorithm.value}</p>
"""

                for region in diff.diff_regions:
                    html += f"""
            <div class="region">
                Region at ({region.x}, {region.y}) - {region.width}x{region.height}
                - Severity: {region.severity}
            </div>
"""

                html += "        </div>\n"

            html += "    </div>\n"

        html += """
</body>
</html>
"""

        report_path = self._output_dir / f"{report_name}.html"
        with open(report_path, "w") as f:
            f.write(html)

        return str(report_path)

    def generate_json_report(
        self,
        results: List[VisualTestResult],
        report_name: str = "visual_regression_report",
    ) -> str:
        """Generate JSON report."""
        report_data = {
            "generated_at": datetime.now().isoformat(),
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.is_passing),
                "failed": sum(1 for r in results if not r.is_passing),
            },
            "results": [r.to_dict() for r in results],
        }

        report_path = self._output_dir / f"{report_name}.json"
        with open(report_path, "w") as f:
            json.dump(report_data, f, indent=2)

        return str(report_path)


class ApprovalWorkflow:
    """
    Manages approval workflow for visual changes.
    """

    def __init__(self, storage_path: str = "./visual_approvals"):
        self._storage_path = Path(storage_path)
        self._storage_path.mkdir(parents=True, exist_ok=True)
        self._pending_file = self._storage_path / "pending_approvals.json"
        self._pending: Dict[str, Any] = self._load_pending()

    def _load_pending(self) -> Dict[str, Any]:
        """Load pending approvals."""
        if self._pending_file.exists():
            with open(self._pending_file, "r") as f:
                return json.load(f)
        return {"pending": {}}

    def _save_pending(self):
        """Save pending approvals."""
        with open(self._pending_file, "w") as f:
            json.dump(self._pending, f, indent=2)

    def request_approval(
        self,
        result: VisualTestResult,
        requester: str,
    ) -> str:
        """Request approval for a visual change."""
        approval_id = hashlib.md5(
            f"{result.test_case.id}:{datetime.now().isoformat()}".encode()
        ).hexdigest()[:12]

        self._pending["pending"][approval_id] = {
            "test_case_id": result.test_case.id,
            "test_case_name": result.test_case.name,
            "requester": requester,
            "requested_at": datetime.now().isoformat(),
            "diffs": [d.to_dict() for d in result.diffs],
            "status": "pending",
        }
        self._save_pending()

        return approval_id

    def approve(
        self,
        approval_id: str,
        approver: str,
        notes: str = "",
    ) -> bool:
        """Approve a visual change."""
        if approval_id not in self._pending["pending"]:
            return False

        self._pending["pending"][approval_id]["status"] = "approved"
        self._pending["pending"][approval_id]["approver"] = approver
        self._pending["pending"][approval_id]["approved_at"] = datetime.now().isoformat()
        self._pending["pending"][approval_id]["notes"] = notes
        self._save_pending()

        return True

    def reject(
        self,
        approval_id: str,
        rejector: str,
        reason: str,
    ) -> bool:
        """Reject a visual change."""
        if approval_id not in self._pending["pending"]:
            return False

        self._pending["pending"][approval_id]["status"] = "rejected"
        self._pending["pending"][approval_id]["rejector"] = rejector
        self._pending["pending"][approval_id]["rejected_at"] = datetime.now().isoformat()
        self._pending["pending"][approval_id]["reason"] = reason
        self._save_pending()

        return True

    def get_pending(self) -> List[Dict[str, Any]]:
        """Get all pending approvals."""
        return [
            {"id": k, **v}
            for k, v in self._pending["pending"].items()
            if v["status"] == "pending"
        ]


class VisualRegressionTester:
    """
    Main visual regression testing engine.
    """

    def __init__(
        self,
        baseline_dir: str = "./visual_baselines",
        report_dir: str = "./visual_reports",
    ):
        self._capture = ScreenshotCapture()
        self._baseline_manager = BaselineManager(baseline_dir)
        self._pixel_diff = PixelDiffEngine()
        self._perceptual_diff = PerceptualDiffEngine()
        self._report_generator = VisualDiffReport(report_dir)
        self._approval_workflow = ApprovalWorkflow()

        self._test_cases: Dict[str, VisualTestCase] = {}
        self._results: List[VisualTestResult] = []

    def register_test(self, test_case: VisualTestCase) -> str:
        """Register a visual test case."""
        self._test_cases[test_case.id] = test_case
        return test_case.id

    def create_test(
        self,
        name: str,
        url: str,
        viewports: Optional[List[str]] = None,
        threshold: float = 0.1,
        **kwargs,
    ) -> VisualTestCase:
        """Create and register a visual test case."""
        test_id = hashlib.md5(f"{name}:{url}".encode()).hexdigest()[:12]

        viewport_list = []
        if viewports:
            for vp_name in viewports:
                if vp_name in VIEWPORTS:
                    viewport_list.append(VIEWPORTS[vp_name])
        else:
            viewport_list = [VIEWPORTS["desktop"]]

        test_case = VisualTestCase(
            id=test_id,
            name=name,
            url=url,
            viewports=viewport_list,
            threshold=threshold,
            **kwargs,
        )

        self.register_test(test_case)
        return test_case

    async def run_test(
        self,
        test_case: VisualTestCase,
        algorithm: DiffAlgorithm = DiffAlgorithm.PIXEL,
        update_baseline: bool = False,
    ) -> VisualTestResult:
        """Run a visual regression test."""
        start_time = datetime.now()
        diffs = []

        try:
            for viewport in test_case.viewports:
                # Capture current screenshot
                if test_case.selectors:
                    for selector in test_case.selectors:
                        current = await self._capture.capture(
                            url=test_case.url,
                            viewport=viewport,
                            test_name=test_case.name,
                            selector=selector,
                            wait_for=test_case.wait_for,
                            wait_timeout_ms=test_case.wait_timeout_ms,
                            hide_selectors=test_case.hide_selectors,
                        )
                        diff = self._compare_screenshot(
                            test_case, current, algorithm, update_baseline
                        )
                        diffs.append(diff)
                else:
                    current = await self._capture.capture(
                        url=test_case.url,
                        viewport=viewport,
                        test_name=test_case.name,
                        wait_for=test_case.wait_for,
                        wait_timeout_ms=test_case.wait_timeout_ms,
                        hide_selectors=test_case.hide_selectors,
                    )
                    diff = self._compare_screenshot(
                        test_case, current, algorithm, update_baseline
                    )
                    diffs.append(diff)

            status = "passed" if all(d.is_passing for d in diffs) else "failed"

        except Exception as e:
            status = "error"
            diffs = []

        elapsed_ms = (datetime.now() - start_time).total_seconds() * 1000

        result = VisualTestResult(
            test_case=test_case,
            diffs=diffs,
            status=status,
            run_time_ms=elapsed_ms,
        )

        self._results.append(result)
        return result

    def _compare_screenshot(
        self,
        test_case: VisualTestCase,
        current: Screenshot,
        algorithm: DiffAlgorithm,
        update_baseline: bool,
    ) -> VisualDiff:
        """Compare current screenshot against baseline."""
        # Check for existing baseline
        has_baseline = self._baseline_manager.has_baseline(
            test_case.id, current.viewport, current.selector
        )

        if not has_baseline or update_baseline:
            # Save as new baseline
            self._baseline_manager.save_baseline(current)
            return VisualDiff(
                baseline=current,
                current=current,
                result=ComparisonResult.NEW_BASELINE,
                diff_percentage=0.0,
                threshold=test_case.threshold,
                algorithm=algorithm,
            )

        # Get baseline
        baseline = self._baseline_manager.get_baseline(
            test_case.id, current.viewport, current.selector
        )

        if baseline is None:
            return VisualDiff(
                baseline=current,
                current=current,
                result=ComparisonResult.MISSING_BASELINE,
                diff_percentage=100.0,
                threshold=test_case.threshold,
                algorithm=algorithm,
            )

        # Compare
        start_time = datetime.now()

        if algorithm == DiffAlgorithm.PERCEPTUAL:
            diff_pct, regions, diff_image = self._perceptual_diff.compare(
                baseline.image_data, current.image_data
            )
        else:
            diff_pct, regions, diff_image = self._pixel_diff.compare(
                baseline.image_data, current.image_data
            )

        elapsed_ms = (datetime.now() - start_time).total_seconds() * 1000

        result = ComparisonResult.MATCH if diff_pct <= test_case.threshold else ComparisonResult.MISMATCH

        return VisualDiff(
            baseline=baseline,
            current=current,
            result=result,
            diff_percentage=diff_pct,
            diff_regions=regions,
            diff_image_data=diff_image,
            algorithm=algorithm,
            threshold=test_case.threshold,
            analysis_time_ms=elapsed_ms,
        )

    async def run_all_tests(
        self,
        algorithm: DiffAlgorithm = DiffAlgorithm.PIXEL,
    ) -> List[VisualTestResult]:
        """Run all registered visual tests."""
        results = []
        for test_case in self._test_cases.values():
            result = await self.run_test(test_case, algorithm)
            results.append(result)
        return results

    def generate_report(self, report_name: str = "visual_regression") -> Tuple[str, str]:
        """Generate HTML and JSON reports."""
        html_path = self._report_generator.generate_report(self._results, report_name)
        json_path = self._report_generator.generate_json_report(self._results, report_name)
        return html_path, json_path

    def request_approval(self, result: VisualTestResult, requester: str) -> str:
        """Request approval for failing test."""
        return self._approval_workflow.request_approval(result, requester)

    def approve_change(self, approval_id: str, approver: str, notes: str = "") -> bool:
        """Approve a visual change and update baseline."""
        return self._approval_workflow.approve(approval_id, approver, notes)

    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        """Get pending visual approvals."""
        return self._approval_workflow.get_pending()

    def update_baseline_from_current(self, test_id: str, viewport_name: str) -> bool:
        """Update baseline from the current screenshot."""
        test_case = self._test_cases.get(test_id)
        if not test_case:
            return False

        viewport = VIEWPORTS.get(viewport_name)
        if not viewport:
            return False

        # Find the latest result for this test
        for result in reversed(self._results):
            if result.test_case.id == test_id:
                for diff in result.diffs:
                    if diff.current.viewport.name == viewport_name:
                        self._baseline_manager.update_baseline(diff.current)
                        return True

        return False


# Global visual regression tester instance
visual_regression_tester = VisualRegressionTester()
