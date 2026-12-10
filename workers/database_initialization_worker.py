from __future__ import annotations

from pathlib import Path
from typing import Union

from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot


class DatabaseInitializationWorker(QObject):
    """Khởi tạo/kiểm tra schema database ngoài UI thread."""

    succeeded = pyqtSignal()
    failed = pyqtSignal(str)

    def __init__(self, database_path: Union[str, Path]):
        super().__init__()
        self.database_path = Path(database_path)

    @pyqtSlot()
    def run(self) -> None:
        try:
            import time
            from startup_profiler import log_startup
            started = time.perf_counter()
            log_startup("database_initialization_worker_started")
            # Import tại thời điểm worker chạy để giữ startup UI nhẹ.
            from database.schema import initialize_database

            initialize_database(self.database_path)
            log_startup("database_initialization_worker_succeeded", f"elapsed={time.perf_counter() - started:.3f}s")
            self.succeeded.emit()
        except Exception as error:
            try:
                from startup_profiler import log_startup
                log_startup("database_initialization_worker_failed", str(error))
            except Exception:
                pass
            message = str(error).strip() or "Không thể khởi tạo database."
            self.failed.emit(message)
