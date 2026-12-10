import ctypes
import os
import sys
import time

from pathlib import Path

from startup_profiler import log_startup, reset_startup_log

reset_startup_log()
log_startup("python_module_import_started")

from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QApplication,
    QMessageBox,
)
from PyQt5.QtCore import QObject, QThread, QTimer, pyqtSlot



PROJECT_ROOT = Path(__file__).resolve().parent


def get_resource_path(relative_path: str) -> Path:
    """Lấy đường dẫn resource khi chạy source hoặc khi build PyInstaller."""
    if getattr(sys, "frozen", False):
        base_path = Path(sys._MEIPASS)
    else:
        base_path = PROJECT_ROOT
    return base_path / relative_path


def get_database_path() -> Path:
    """Lấy đường dẫn database do Launcher truyền vào."""
    configured_path = os.environ.get("AGING_DB_PATH")

    if configured_path:
        database_path = Path(configured_path)
        allow_database_creation = (
            os.environ.get("AGING_ALLOW_DB_CREATE") == "1"
        )

        if not database_path.is_file() and not allow_database_creation:
            raise FileNotFoundError(
                "Không tìm thấy database dùng chung:\n"
                f"{database_path}\n\n"
                "Vui lòng kiểm tra kết nối mạng."
            )
        return database_path

    if getattr(sys, "frozen", False):
        raise RuntimeError(
            "Chưa nhận được đường dẫn database.\n\n"
            "Vui lòng mở Aging Yield bằng Aging Yield Launcher."
        )

    return PROJECT_ROOT / "database" / "aging_monitoring.db"


def complete_database_initialization(database_path: Path) -> None:
    """Xóa cờ initializing sau khi initialize_database thành công."""
    if os.environ.get("AGING_ALLOW_DB_CREATE") != "1":
        return

    initializing_flag = database_path.parent / "database_initializing.flag"
    if initializing_flag.is_file():
        initializing_flag.unlink()


class StartupCoordinator(QObject):
    """Nhận kết quả init ở UI thread và mở khóa các chức năng của app."""

    def __init__(self, window, database_path: Path):
        super().__init__(window)
        self.window = window
        self.database_path = database_path

    @pyqtSlot()
    def on_initialization_succeeded(self) -> None:
        log_startup("database_initialization_success_signal")
        try:
            complete_database_initialization(self.database_path)
        except Exception as error:
            self.window.setEnabled(False)
            QMessageBox.critical(
                self.window,
                "Không thể hoàn tất khởi tạo Aging Yield",
                str(error),
            )
            return

        self.window.setEnabled(True)
        log_startup("database_ready_start_filter_load")
        self.window.start_filter_option_loading()
        QTimer.singleShot(500, self.window.start_chart_preload)
        QTimer.singleShot(500, self.window.start_mail_preload)

    @pyqtSlot(str)
    def on_initialization_failed(self, error_message: str) -> None:
        log_startup("database_initialization_failed_signal", error_message)
        self.window.setEnabled(False)
        QMessageBox.critical(
            self.window,
            "Không thể mở Aging Yield",
            error_message,
        )


def main() -> None:
    """Hiển thị giao diện trước, sau đó khởi tạo database ở background."""
    log_startup("main_entered")
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "Hanyang.AgingYield.1.0"
        )

    app = QApplication(sys.argv)
    log_startup("qapplication_created")
    icon_path = get_resource_path("icon_aging.ico")
    app_icon = QIcon(str(icon_path))
    app.setWindowIcon(app_icon)

    try:
        database_path = get_database_path()
        log_startup("database_path_resolved", str(database_path))
    except Exception as error:
        QMessageBox.critical(None, "Không thể mở Aging Yield", str(error))
        sys.exit(1)

    # Import UI only after QApplication exists; log import time separately.
    import_started = time.perf_counter()
    from ui.main_window import MainWindow
    log_startup("main_window_module_imported", f"elapsed={time.perf_counter() - import_started:.3f}s")

    # Không để MainWindow tự đọc filter trước khi schema/migration hoàn tất.
    ui_started = time.perf_counter()
    window = MainWindow(
        database_path=database_path,
        defer_filter_load=True,
    )
    window.setWindowIcon(app_icon)
    log_startup("main_window_constructed", f"elapsed={time.perf_counter() - ui_started:.3f}s")
    window.showMaximized()
    log_startup("window_show_requested")

    # Giữ QThread/worker sống trong suốt quá trình khởi tạo.
    initialization_thread = QThread(window)
    from workers.database_initialization_worker import DatabaseInitializationWorker

    initialization_worker = DatabaseInitializationWorker(database_path)
    initialization_worker.moveToThread(initialization_thread)
    window.database_initialization_thread = initialization_thread
    window.database_initialization_worker = initialization_worker

    startup_coordinator = StartupCoordinator(window, database_path)
    window.startup_coordinator = startup_coordinator

    initialization_thread.started.connect(initialization_worker.run)
    initialization_worker.succeeded.connect(
        startup_coordinator.on_initialization_succeeded
    )
    initialization_worker.failed.connect(
        startup_coordinator.on_initialization_failed
    )
    initialization_worker.succeeded.connect(initialization_thread.quit)
    initialization_worker.failed.connect(initialization_thread.quit)
    initialization_thread.finished.connect(initialization_worker.deleteLater)
    initialization_thread.start()
    log_startup("database_initialization_thread_started")

    result = app.exec_()
    log_startup("application_event_loop_finished", str(result))
    sys.exit(result)


if __name__ == "__main__":
    main()
