"""
File Watcher
Owner: Dev (Coder Agent)

File system watcher for hot reloading.
"""

import asyncio
import os
from pathlib import Path
from typing import Callable, List, Optional, Set
import logging

logger = logging.getLogger(__name__)


class FileWatcher:
    """
    File system watcher for development hot reloading.

    Monitors directories for changes and triggers callbacks.
    """

    def __init__(
        self,
        paths: List[str],
        callback: Callable[[str, str], None],
        patterns: Optional[List[str]] = None,
        debounce_ms: int = 500,
    ):
        self.paths = [Path(p) for p in paths]
        self.callback = callback
        self.patterns = patterns or ["*.py", "*.yaml", "*.yml", "*.json"]
        self.debounce_ms = debounce_ms

        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._file_mtimes: dict = {}
        self._pending_changes: Set[tuple] = set()
        self._debounce_task: Optional[asyncio.Task] = None

    async def start(self):
        """Start watching for file changes."""
        if self._running:
            return

        self._running = True
        self._file_mtimes = {}

        # Initial scan
        await self._scan_files()

        # Start watch loop
        self._task = asyncio.create_task(self._watch_loop())
        logger.info(f"File watcher started for: {[str(p) for p in self.paths]}")

    async def stop(self):
        """Stop watching."""
        self._running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        if self._debounce_task:
            self._debounce_task.cancel()

        logger.info("File watcher stopped")

    async def _watch_loop(self):
        """Main watch loop."""
        while self._running:
            try:
                await self._check_changes()
                await asyncio.sleep(0.5)  # Check every 500ms
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Watch loop error: {e}")
                await asyncio.sleep(1)

    async def _scan_files(self):
        """Scan all files and record modification times."""
        for base_path in self.paths:
            if not base_path.exists():
                continue

            for pattern in self.patterns:
                for file_path in base_path.glob(f"**/{pattern}"):
                    try:
                        mtime = file_path.stat().st_mtime
                        self._file_mtimes[str(file_path)] = mtime
                    except OSError:
                        pass

    async def _check_changes(self):
        """Check for file changes."""
        changes = []

        for base_path in self.paths:
            if not base_path.exists():
                continue

            for pattern in self.patterns:
                for file_path in base_path.glob(f"**/{pattern}"):
                    str_path = str(file_path)

                    try:
                        mtime = file_path.stat().st_mtime
                    except OSError:
                        continue

                    if str_path not in self._file_mtimes:
                        # New file
                        self._file_mtimes[str_path] = mtime
                        changes.append((str_path, "created"))
                    elif self._file_mtimes[str_path] != mtime:
                        # Modified file
                        self._file_mtimes[str_path] = mtime
                        changes.append((str_path, "modified"))

        # Check for deleted files
        current_files = set()
        for base_path in self.paths:
            if base_path.exists():
                for pattern in self.patterns:
                    for file_path in base_path.glob(f"**/{pattern}"):
                        current_files.add(str(file_path))

        for tracked_path in list(self._file_mtimes.keys()):
            if tracked_path not in current_files:
                del self._file_mtimes[tracked_path]
                changes.append((tracked_path, "deleted"))

        # Add changes to pending set for debouncing
        for change in changes:
            self._pending_changes.add(change)

        # Start debounce timer if we have changes
        if self._pending_changes and not self._debounce_task:
            self._debounce_task = asyncio.create_task(self._debounce_callback())

    async def _debounce_callback(self):
        """Debounce callback to avoid rapid-fire triggers."""
        await asyncio.sleep(self.debounce_ms / 1000)

        # Process pending changes
        changes = list(self._pending_changes)
        self._pending_changes.clear()
        self._debounce_task = None

        for path, event_type in changes:
            try:
                if asyncio.iscoroutinefunction(self.callback):
                    await self.callback(path, event_type)
                else:
                    self.callback(path, event_type)
            except Exception as e:
                logger.error(f"Callback error for {path}: {e}")


class FileWatcherPolling(FileWatcher):
    """
    Polling-based file watcher.

    Fallback for systems without inotify/fsevents.
    """

    def __init__(
        self,
        paths: List[str],
        callback: Callable[[str, str], None],
        patterns: Optional[List[str]] = None,
        poll_interval: float = 1.0,
        debounce_ms: int = 500,
    ):
        super().__init__(paths, callback, patterns, debounce_ms)
        self.poll_interval = poll_interval


# Try to use platform-specific watchers if available

def create_watcher(
    paths: List[str],
    callback: Callable[[str, str], None],
    patterns: Optional[List[str]] = None,
) -> FileWatcher:
    """
    Create the best available file watcher.

    Uses native watchers if available, falls back to polling.
    """
    try:
        import watchdog
        return WatchdogFileWatcher(paths, callback, patterns)
    except ImportError:
        pass

    # Fall back to polling
    return FileWatcher(paths, callback, patterns)


class WatchdogFileWatcher(FileWatcher):
    """
    File watcher using watchdog library.

    More efficient than polling on supported platforms.
    """

    def __init__(
        self,
        paths: List[str],
        callback: Callable[[str, str], None],
        patterns: Optional[List[str]] = None,
        debounce_ms: int = 500,
    ):
        super().__init__(paths, callback, patterns, debounce_ms)
        self._observer = None

    async def start(self):
        """Start watching with watchdog."""
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler, FileSystemEvent

            class Handler(FileSystemEventHandler):
                def __init__(handler_self, watcher):
                    handler_self.watcher = watcher

                def on_any_event(handler_self, event: FileSystemEvent):
                    if event.is_directory:
                        return

                    # Check if file matches patterns
                    path = Path(event.src_path)
                    if not any(path.match(p) for p in self.patterns):
                        return

                    event_type = {
                        "created": "created",
                        "modified": "modified",
                        "deleted": "deleted",
                        "moved": "modified",
                    }.get(event.event_type, "modified")

                    handler_self.watcher._pending_changes.add(
                        (event.src_path, event_type)
                    )

                    # Trigger debounced callback
                    if not handler_self.watcher._debounce_task:
                        handler_self.watcher._debounce_task = asyncio.create_task(
                            handler_self.watcher._debounce_callback()
                        )

            self._observer = Observer()
            handler = Handler(self)

            for path in self.paths:
                if Path(path).exists():
                    self._observer.schedule(handler, str(path), recursive=True)

            self._observer.start()
            self._running = True
            logger.info(f"Watchdog file watcher started for: {[str(p) for p in self.paths]}")

        except ImportError:
            # Fall back to polling
            await super().start()

    async def stop(self):
        """Stop watchdog observer."""
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None

        await super().stop()
