from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from PyQt5.QtCore import (
    QRectF,
    Qt,
    QThread,
    QTimer,
    pyqtSignal,
)
from PyQt5.QtGui import (
    QColor,
    QCloseEvent,
    QFont,
    QPainter,
    QPen,
)
from PyQt5.QtWidgets import (
    QAbstractButton,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)
from PyQt5.QtWidgets import QTabWidget


from workers.cum_import_worker import (
    CumImportWorker,
)
from workers.filter_option_worker import (
    FilterOptionWorker,
)
from workers.prime_import_worker import (
    PrimeImportWorker,
)
from ui.widgets.filter_panel import (
    FilterPanel,
)
from ui.tabs.sum_tab import SumTab
from workers.sum_worker import SumWorker
from ui.tabs.yield_eqp_tab import YieldEqpTab
from workers.yield_eqp_worker import YieldEqpWorker
from ui.tabs.yield_slot_tab import (
    YieldSlotTab,
)
from workers.yield_slot_worker import (
    YieldSlotWorker,
)
from ui.prime_log_import_dialog import (
    PrimeLogImportDialog,
)
from workers.chart_preload_worker import (
    ChartPreloadWorker,
)
from workers.mail_preload_worker import (
    MailPreloadWorker,
)
from ui.widgets.loading_dialog import (
    LoadingDialog,
)
class ThemeToggleButton(QAbstractButton):
    """
    Nút gạt Light/Dark hiển thị trên thanh tab.
    """

    def __init__(
            self,
            parent=None,
    ):
        super().__init__(parent)

        self.setCheckable(True)
        self.setFixedSize(
            120,
            30,
        )

        self.setCursor(
            Qt.PointingHandCursor
        )

        self.setToolTip(
            "Chuyển Light / Dark mode"
        )

    def paintEvent(
            self,
            event,
    ) -> None:
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.Antialiasing
        )

        dark_mode = self.isChecked()

        outer_rect = QRectF(
            self.rect().adjusted(
                1,
                1,
                -1,
                -1,
            )
        )

        painter.setPen(
            QPen(
                QColor(
                    "#64748B"
                    if dark_mode
                    else "#CBD5E1"
                ),
                2,
            )
        )

        painter.setBrush(
            QColor(
                "#151B2B"
                if dark_mode
                else "#E9EDF3"
            )
        )

        painter.drawRoundedRect(
            outer_rect,
            14,
            14,
        )

        thumb_size = 24

        thumb_x = (
            self.width() - thumb_size - 3
            if dark_mode
            else 3
        )

        thumb_rect = QRectF(
            thumb_x,
            3,
            thumb_size,
            thumb_size,
        )

        painter.setPen(
            QPen(
                QColor("#94A3B8"),
                1,
            )
        )

        painter.setBrush(
            QColor(
                "#8B96AA"
                if dark_mode
                else "#FFFFFF"
            )
        )

        painter.drawEllipse(
            thumb_rect
        )

        text_font = QFont(
            "Segoe UI",
            8,
        )
        text_font.setBold(True)

        painter.setFont(
            text_font
        )

        painter.setPen(
            QColor(
                "#AAB2C0"
                if dark_mode
                else "#7C8798"
            )
        )

        text_rect = (
            QRectF(
                3,
                1,
                88,
                28,
            )
            if dark_mode
            else QRectF(
                29,
                1,
                88,
                28,
            )
        )

        painter.drawText(
            text_rect,
            Qt.AlignCenter,
            (
                "DARK\nMODE"
                if dark_mode
                else "LIGHT\nMODE"
            ),
        )

        icon_font = QFont(
            "Segoe UI Symbol",
            13,
        )

        painter.setFont(
            icon_font
        )

        painter.setPen(
            QColor(
                "#E5E7EB"
                if dark_mode
                else "#AAB2C0"
            )
        )

        painter.drawText(
            thumb_rect,
            Qt.AlignCenter,
            (
                "☾"
                if dark_mode
                else "☀"
            ),
        )
@dataclass
class FilterCriteria:
    """
    Lưu điều kiện filter chung để các tab sử dụng sau này.
    """

    date_from: str
    date_to: str
    selected_date: str | None
    eqp: str | None
    chamber: int | None
    scrap_codes: list[str]
    tiers: list[str | None]
    models: list[str]


class MainWindow(QMainWindow):
    """
    Cửa sổ chính của ứng dụng Aging Performance Monitoring.
    """

    filter_applied = pyqtSignal(object)

    def __init__(
        self,
        database_path: Union[str, Path],
        defer_filter_load: bool = False,
    ):
        """Khởi tạo cửa sổ, filter chung và các worker cần thiết."""

        super().__init__()
        import time
        from startup_profiler import log_startup
        _init_started = time.perf_counter()
        log_startup("main_window_init_started")

        self.database_path = Path(database_path)

        self.import_thread = None
        self.import_worker = None

        self.filter_option_thread = None
        self.filter_option_worker = None
        self.sum_thread = None
        self.sum_worker = None
        self.yield_eqp_thread = None
        self.yield_eqp_worker = None
        self.yield_slot_thread = None
        self.yield_slot_worker = None
        self.alarm_thread = None
        self.alarm_worker = None
        self.loading_dialog = None
        # Trạng thái preload thư viện biểu đồ:
        # NOT_STARTED -> LOADING -> READY hoặc FAILED.
        self.chart_preload_thread = None
        self.chart_preload_worker = None
        self._chart_preload_state = "NOT_STARTED"
        self._chart_preload_error = None
        # Trạng thái preload thư viện gửi mail:
        # NOT_STARTED -> LOADING -> READY hoặc FAILED.
        self.mail_preload_thread = None
        self.mail_preload_worker = None
        self._mail_preload_state = "NOT_STARTED"
        self._mail_preload_error = None

        # Lưu filter mới nhất nếu người dùng Apply
        # trong lúc Matplotlib vẫn đang được tải.
        self._pending_chart_filter_criteria = None

        # Hộp thoại hiển thị trong toàn bộ quá trình
        # xử lý mỗi lần người dùng bấm Apply Filter.
        self.filter_loading_dialog = None

        # Chỉ cập nhật các key này sau khi
        # SumWorker tải dữ liệu thành công.
        self._last_summary_key = None
        self._last_daily_key = None
        self._last_prime_daily_key = None
        self._last_missing_dates_key = None
        self._last_scrap_key = None
        self._last_yield_eqp_model_key = None

        self._pending_sum_keys = None
        self._last_yield_eqp_data_key = None
        self._last_yield_eqp_scrap_key = None
        self._last_yield_slot_key = None
        self._pending_yield_slot_key = None
        self._last_alarm_key = None
        self._pending_alarm_key = None

        self._reload_alarm_after_finish = (
            False
        )
        # Dùng để bỏ kết quả cũ nếu người dùng thay filter khi query đang chạy.
        self._reload_yield_slot_after_finish = False

        self._pending_yield_eqp_keys = None
        self._latest_filter_criteria = None

        self.setWindowTitle(
            "Aging Yield Monitoring"
        )

        self.resize(1_100, 650)

        # Đặt trạng thái trước khi build các tab vì một số tab có worker
        # đọc database ngay khi được khởi tạo.
        self._filter_load_deferred = bool(defer_filter_load)
        self._database_ready = not self._filter_load_deferred
        _ui_build_started = time.perf_counter()
        self._build_ui()
        log_startup("main_window_build_ui_finished", f"elapsed={time.perf_counter() - _ui_build_started:.3f}s")

        if not self._filter_load_deferred:
            self._reload_filter_options()
        log_startup("main_window_init_finished", f"elapsed={time.perf_counter() - _init_started:.3f}s")

    def start_filter_option_loading(self) -> None:
        """Bắt đầu tải filter sau khi database đã sẵn sàng."""
        from startup_profiler import log_startup
        log_startup("filter_loading_requested_after_database_ready")
        self._filter_load_deferred = False
        self._database_ready = True
        # Keep the controls disabled until the option result is rendered.
        current_index = self.tab_widget.currentIndex()
        if current_index in self._lazy_tab_hosts:
            page = self._ensure_lazy_tab(current_index)
            if current_index in (4, 5) and page is not None:
                page.load_if_needed()
        self._reload_filter_options()

    def _build_ui(self) -> None:
        """Tạo cửa sổ chính và gắn FilterPanel vào phía trên."""
        from startup_profiler import log_startup
        log_startup("main_window_build_ui_started")

        self.central_widget = QWidget()

        self.setCentralWidget(
            self.central_widget
        )

        main_layout = QVBoxLayout(
            self.central_widget
        )

        self.filter_panel = FilterPanel(self)
        self.filter_panel.setEnabled(self._database_ready)

        self.filter_panel.import_prime_clicked.connect(
            self._choose_prime_log_folder
        )

        self.filter_panel.import_cum_clicked.connect(
            self._choose_cum_excel_file
        )

        self.filter_panel.filter_applied.connect(
            self._on_filter_applied
        )

        main_layout.addWidget(self.filter_panel)

        self.tab_widget = QTabWidget()

        self.tab_widget.setStyleSheet(
            """
            QTabWidget::pane {
                border: 1px solid #D8DEE6;
                border-radius: 6px;
                background-color: #FFFFFF;
                top: -1px;
            }

            QTabBar::tab {
                min-width: 160px;
                height: 28px;

                padding-left: 0px;
                padding-right: 0px;

                margin-right: 4px;

                background-color: #F1F5F9;
                color: #475569;

                border: 1px solid #D8DEE6;
                border-bottom: 2px solid transparent;

                border-top-left-radius: 6px;
                border-top-right-radius: 6px;

                font-family: "Segoe UI";
                font-size: 16px;
                font-weight: 400;
            }

            QTabBar::tab:hover {
                background-color: #E8EEF5;
                color: #1E293B;
            }

            QTabBar::tab:selected {
                background-color: #FFFFFF;
                color: #1976D2;

                border-bottom: 3px solid #1976D2;

                font-weight: 500;
            }
            """
        )
        self._tab_widget_base_style = (
            self.tab_widget.styleSheet()
        )

        self._dark_mode = False
        self.sum_tab = SumTab(self)

        self.tab_widget.addTab(
            self.sum_tab,
            "📊 Summary",
        )
        self.yield_eqp_tab = YieldEqpTab(
            self
        )

        self.tab_widget.addTab(
            self.yield_eqp_tab,
            "📈 Yield EQP",
        )
        self.yield_slot_tab = YieldSlotTab(
            self
        )

        self.tab_widget.addTab(
            self.yield_slot_tab,
            "📋 Yield Slot",
        )
        # Các tab phụ được tạo khi người dùng mở lần đầu. Việc tạo chúng
        # ngay lúc khởi động trước đây làm tăng đáng kể thời gian mở app.
        self.alarm_tab = None
        self.database_management_tab = None
        self.send_mail_tab = None
        self.report_tab = None
        self._lazy_tab_hosts = {}
        for tab_index, tab_title in (
            (3, "🚨 Alarm"),
            (4, "🗃️ File Management"),
            (5, "📤 Send Mail"),
            (6, "📝 Report"),
        ):
            host = QWidget(self.tab_widget)
            self._lazy_tab_hosts[tab_index] = host
            self.tab_widget.addTab(host, tab_title)
        # Đặt nút trực tiếp trên QTabWidget.
        # Không dùng setCornerWidget vì có thể bị ẩn.
        self.theme_button = ThemeToggleButton(
            self.tab_widget
        )

        self.theme_button.toggled.connect(
            self._apply_background_mode
        )

        # self.theme_button.show()
        # self.theme_button.raise_()
        self.theme_button.hide()

        # Chỉ đánh dấu các mặt nền được đổi màu.
        # Các bảng, biểu đồ và control con không có
        # property này nên vẫn giữ nguyên màu.
        theme_surfaces = (
            self.central_widget,

            self.sum_tab,
            self.sum_tab.scroll_content,
            self.sum_tab.scroll_area.viewport(),

            self.yield_eqp_tab,
            self.yield_eqp_tab.scroll_content,
            self.yield_eqp_tab.scroll_area.viewport(),

            self.yield_slot_tab,
            self.yield_slot_tab.scroll_content,
            self.yield_slot_tab.scroll_area.viewport(),

        )

        self._theme_surfaces = []

        for surface in theme_surfaces:
            surface.setProperty(
                "themeSurface",
                True,
            )

            self._theme_surfaces.append((
                surface,
                surface.styleSheet(),
            ))
        # Các panel có stylesheet riêng cần được
        # bổ sung stylesheet Dark Mode riêng.
        # Giữ nguyên các vị trí theme để không ảnh hưởng stylesheet cũ.
        self._theme_panels = [(self.filter_panel, self.filter_panel.styleSheet())] + [(None, "")] * 5

        # Các label nằm trực tiếp trên nền chính.
        # Không đưa label trong bảng hoặc biểu đồ vào đây.
        theme_text_labels = (
            self.sum_tab.summary_title_label,
            self.sum_tab.daily_title_label,
            self.sum_tab.prime_daily_title_label,

            self.yield_eqp_tab.prime_title_label,
            self.yield_eqp_tab.cum_title_label,
            self.yield_eqp_tab.prime_product_title_label,
            self.yield_eqp_tab.prime_model_scrap_title_label,

            self.yield_slot_tab.title_label,
            self.yield_slot_tab.status_label,
            self.yield_slot_tab.scrap_title_label,
            self.yield_slot_tab.scrap_status_label,

        )

        self._theme_text_labels = [
            (
                label,
                label.styleSheet(),
            )
            for label in theme_text_labels
        ]

        # Khi mở ứng dụng, mặc định là Light mode.
        self._apply_background_mode(
            False
        )

        self.tab_widget.currentChanged.connect(
            self._on_tab_changed
        )

        main_layout.addWidget(
            self.tab_widget,
            1,
        )
        # Chờ Qt hoàn tất tính kích thước tab
        # rồi mới đặt vị trí cho nút.
        QTimer.singleShot(
            0,
            self._position_theme_button,
        )
        log_startup("main_window_build_ui_completed")

    def _register_lazy_tab_theme(self, tab_index: int) -> None:
        """Đăng ký stylesheet cho tab vừa được khởi tạo."""
        if tab_index == 3:
            page = self.alarm_tab
            self._theme_surfaces.append((page, page.styleSheet()))
            self._theme_text_labels.extend([
                (page.title_label, page.title_label.styleSheet()),
                (page.status_label, page.status_label.styleSheet()),
            ])
        elif tab_index == 4:
            page = self.database_management_tab
            self._theme_surfaces.append((page, page.styleSheet()))
            self._theme_panels[1:4] = [
                (page.prime_panel, page.prime_panel.styleSheet()),
                (page.cum_panel, page.cum_panel.styleSheet()),
                (page.auto_import_panel, page.auto_import_panel.styleSheet()),
            ]
            self._theme_text_labels.append(
                (page.status_label, page.status_label.styleSheet())
            )
        elif tab_index == 5:
            page = self.send_mail_tab
            self._theme_surfaces.append((page, page.styleSheet()))
            self._theme_panels[4:6] = [
                (page, page.styleSheet()),
                (page.auto_send_mail_panel, page.auto_send_mail_panel.styleSheet()),
            ]
        elif tab_index == 6:
            page = self.report_tab
            self._theme_surfaces.append((page, page.styleSheet()))

        self._apply_background_mode(self._dark_mode)

    def _ensure_lazy_tab(self, tab_index: int):
        """Tạo tab phụ đúng một lần, tại lần đầu người dùng mở tab."""
        if tab_index not in self._lazy_tab_hosts:
            return None
        if tab_index == 3 and self.alarm_tab is None:
            from ui.tabs.alarm_tab import AlarmTab
            self.alarm_tab = AlarmTab(database_path=self.database_path, parent=self)
            current_index = self.tab_widget.currentIndex()
            self.tab_widget.blockSignals(True)
            self.tab_widget.removeTab(tab_index)
            self.tab_widget.insertTab(tab_index, self.alarm_tab, "🚨 Alarm")
            self.tab_widget.setCurrentIndex(current_index)
            self.tab_widget.blockSignals(False)
        elif tab_index == 4 and self.database_management_tab is None:
            from ui.tabs.database_management_tab import DatabaseManagementTab
            self.database_management_tab = DatabaseManagementTab(
                database_path=self.database_path, parent=self
            )
            current_index = self.tab_widget.currentIndex()
            self.tab_widget.blockSignals(True)
            self.tab_widget.removeTab(tab_index)
            self.tab_widget.insertTab(tab_index, self.database_management_tab, "🗃️ File Management")
            self.tab_widget.setCurrentIndex(current_index)
            self.tab_widget.blockSignals(False)
            self.database_management_tab.auto_import_panel.load_config_if_needed()
        elif tab_index == 5 and self.send_mail_tab is None:
            from ui.tabs.send_mail_tab import SendMailTab
            self.send_mail_tab = SendMailTab(database_path=self.database_path, parent=self)
            current_index = self.tab_widget.currentIndex()
            self.tab_widget.blockSignals(True)
            self.tab_widget.removeTab(tab_index)
            self.tab_widget.insertTab(tab_index, self.send_mail_tab, "📤 Send Mail")
            self.tab_widget.setCurrentIndex(current_index)
            self.tab_widget.blockSignals(False)
            self.send_mail_tab.auto_send_mail_panel.load_config_if_needed()
        elif tab_index == 6 and self.report_tab is None:
            from ui.tabs.report_tab import ReportTab
            self.report_tab = ReportTab(
                database_path=self.database_path,
                parent=self,
                defer_initial_load=self._filter_load_deferred,
            )
            current_index = self.tab_widget.currentIndex()
            self.tab_widget.blockSignals(True)
            self.tab_widget.removeTab(tab_index)
            self.tab_widget.insertTab(tab_index, self.report_tab, "📝 Report")
            self.tab_widget.setCurrentIndex(current_index)
            self.tab_widget.blockSignals(False)
            if not self._filter_load_deferred:
                self.report_tab.start_initial_load()

        page = {
            3: self.alarm_tab,
            4: self.database_management_tab,
            5: self.send_mail_tab,
            6: self.report_tab,
        }[tab_index]
        if page is not None and self._lazy_tab_hosts.get(tab_index) is not None:
            self._lazy_tab_hosts[tab_index] = None
            self._register_lazy_tab_theme(tab_index)
        return page

    def _position_theme_button(
            self,
    ) -> None:
        """
        Đặt nút Light/Dark ở phía bên phải thanh tab.
        """

        if not hasattr(
                self,
                "theme_button",
        ):
            return

        tab_bar = self.tab_widget.tabBar()

        if tab_bar.count() == 0:
            return

        send_mail_index = (
                tab_bar.count() - 1
        )

        send_mail_rect = tab_bar.tabRect(
            send_mail_index
        )

        button_x = (
                tab_bar.x()
                + send_mail_rect.right()
                + 8
        )

        button_y = (
                tab_bar.y()
                + max(
            0,
            (
                    send_mail_rect.height()
                    - self.theme_button.height()
            ) // 2,
        )
        )

        # Bảo đảm nút không chạy ra ngoài
        # mép phải của QTabWidget.
        maximum_x = (
                self.tab_widget.width()
                - self.theme_button.width()
                - 4
        )

        button_x = min(
            button_x,
            maximum_x,
        )

        self.theme_button.move(
            button_x,
            button_y,
        )

        self.theme_button.raise_()

    def resizeEvent(
            self,
            event,
    ) -> None:
        """
        Căn lại nút khi cửa sổ thay đổi kích thước.
        """

        super().resizeEvent(event)

        if hasattr(
                self,
                "theme_button",
        ):
            self._position_theme_button()

    def _apply_background_mode(
            self,
            dark_mode: bool,
    ) -> None:
        """
        Đổi màu các vùng nền và chữ nằm trên nền.

        Không đổi màu bảng, biểu đồ, ô nhập liệu
        và các danh sách lựa chọn.
        """

        self._dark_mode = bool(dark_mode)
        background_color = (
            "#202838"
            if dark_mode
            else "#FFFFFF"
        )

        # =====================================================
        # NỀN CHÍNH VÀ NỀN CÁC SCROLL AREA
        # =====================================================

        for surface, base_style in self._theme_surfaces:
            surface.setStyleSheet(
                base_style
                + f"""
                QWidget[themeSurface="true"] {{
                    background-color: {background_color};
                }}
                """
            )

        # =====================================================
        # MÀU CÁC TAB
        # =====================================================

        if dark_mode:
            tab_theme_style = """
                QTabWidget::pane {
                    background-color: #202838;
                    border-color: #64748B;
                }

                QTabBar::tab {
                    background-color: #2D3748;
                    color: #E5E7EB;
                    border-color: #64748B;
                }

                QTabBar::tab:hover {
                    background-color: #3B475B;
                    color: #FFFFFF;
                }

                QTabBar::tab:selected {
                    background-color: #334155;
                    color: #60A5FA;
                    border-bottom: 3px solid #3B82F6;
                }
            """
        else:
            tab_theme_style = """
                QTabWidget::pane {
                    background-color: #FFFFFF;
                }
            """

        self.tab_widget.setStyleSheet(
            self._tab_widget_base_style
            + tab_theme_style
        )

        # =====================================================
        # PANEL BỘ LỌC
        # =====================================================

        filter_panel, filter_base_style = (
            self._theme_panels[0]
        )

        if dark_mode:
            filter_dark_style = """
                FilterPanel {
                    background-color: #202838;
                }

                QFrame#filterFrame {
                    background-color: #202838;
                    border-color: #64748B;
                }

                QFrame#chartFilterFrame {
                    background-color: #273244;
                    border-color: #64748B;
                }

                QFrame#filterFrame QLabel {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                QFrame#chartFilterFrame QLabel {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                QFrame#chartFilterFrame QLabel#chartFilterHint {
                    color: #CBD5E1;
                }

                /*
                Các control lựa chọn vẫn giữ nền trắng,
                chữ đen.
                */
                QFrame#filterFrame QDateEdit,
                QFrame#filterFrame QComboBox,
                QFrame#filterFrame QListWidget {
                    color: #0F172A;
                    background-color: #FFFFFF;
                }

                QFrame#filterFrame QComboBox QAbstractItemView {
                    color: #0F172A;
                    background-color: #FFFFFF;
                }
            """
        else:
            filter_dark_style = ""

        filter_panel.setStyleSheet(
            filter_base_style
            + filter_dark_style
        )

        # =====================================================
        # FILE MANAGEMENT
        # =====================================================

        data_panel_dark_style = (
            """
            QFrame#dataListPanel {
                background-color: #273244;
                border-color: #64748B;
            }

            QLabel#panelTitle {
                color: #F8FAFC;
                background-color: transparent;
            }

            QFrame#dataListPanel QCheckBox {
                color: #F8FAFC;
                background-color: transparent;
            }

            /*
            Bảng vẫn giữ nền trắng và chữ đen.
            */
            QFrame#dataListPanel QTableWidget {
                color: #0F172A;
                background-color: #FFFFFF;
            }

            QFrame#dataListPanel QHeaderView::section {
                color: #0F172A;
            }
            """
            if dark_mode
            else ""
        )

        for panel_index in (
                1,
                2,
        ):
            panel, base_style = (
                self._theme_panels[
                    panel_index
                ]
            )

            if panel is None:
                continue

            panel.setStyleSheet(
                base_style
                + data_panel_dark_style
            )

        # =====================================================
        # AUTO IMPORT PANEL
        # =====================================================

        auto_import_panel, auto_import_base_style = (
            self._theme_panels[3]
        )

        if auto_import_panel is None:
            auto_import_dark_style = ""
        elif dark_mode:
            auto_import_dark_style = """
                QFrame#autoImportSchedulerPanel {
                    background-color: #273244;
                    border-color: #64748B;
                }

                QFrame#autoImportSchedulerPanel QLabel,
                QFrame#autoImportSchedulerPanel QCheckBox {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                /*
                Ô nhập folder và thời gian giữ màu trắng.
                */
                QFrame#autoImportSchedulerPanel QLineEdit,
                QFrame#autoImportSchedulerPanel QTimeEdit {
                    color: #0F172A;
                    background-color: #FFFFFF;
                }
            """
        else:
            auto_import_dark_style = ""

        if auto_import_panel is not None:
            auto_import_panel.setStyleSheet(
                auto_import_base_style + auto_import_dark_style
            )

        # =====================================================
        # SEND MAIL TAB
        # =====================================================

        send_mail_panel, send_mail_base_style = (
            self._theme_panels[4]
        )

        if send_mail_panel is None:
            send_mail_dark_style = ""
        elif dark_mode:
            send_mail_dark_style = """
                SendMailTab {
                    background-color: #202838;
                }

                SendMailTab QGroupBox {
                    background-color: #273244;
                    color: #F8FAFC;
                    border-color: #64748B;
                }

                SendMailTab QGroupBox::title {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                SendMailTab QLabel,
                SendMailTab QCheckBox {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                /*
                Các bảng và control lựa chọn giữ màu trắng.
                */
                SendMailTab QTableWidget,
                SendMailTab QComboBox,
                SendMailTab QLineEdit,
                SendMailTab QTimeEdit {
                    color: #0F172A;
                    background-color: #FFFFFF;
                }

                SendMailTab QHeaderView::section {
                    color: #0F172A;
                }
            """
        else:
            send_mail_dark_style = ""

        if send_mail_panel is not None:
            send_mail_panel.setStyleSheet(send_mail_base_style + send_mail_dark_style)

        # =====================================================
        # AUTO SEND MAIL PANEL
        # =====================================================

        auto_send_panel, auto_send_base_style = (
            self._theme_panels[5]
        )

        if auto_send_panel is None:
            auto_send_dark_style = ""
        elif dark_mode:
            auto_send_dark_style = """
                QGroupBox#autoSendMailPanel {
                    background-color: #273244;
                    color: #F8FAFC;
                    border-color: #64748B;
                }

                QGroupBox#autoSendMailPanel::title {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                QGroupBox#autoSendMailPanel QLabel,
                QGroupBox#autoSendMailPanel QCheckBox {
                    color: #F8FAFC;
                    background-color: transparent;
                }

                QGroupBox#autoSendMailPanel QTimeEdit {
                    color: #0F172A;
                    background-color: #FFFFFF;
                }
            """
        else:
            auto_send_dark_style = ""

        if auto_send_panel is not None:
            auto_send_panel.setStyleSheet(auto_send_base_style + auto_send_dark_style)

        # =====================================================
        # CÁC TIÊU ĐỀ TRÊN NỀN CHÍNH
        # =====================================================

        for label, base_style in self._theme_text_labels:
            if dark_mode:
                # Thay trực tiếp thuộc tính color cũ,
                # ví dụ #222222 hoặc #64748B,
                # nhưng vẫn giữ font-size/font-weight.
                dark_label_style, replaced_count = (
                    re.subn(
                        r"(^|\s)color\s*:\s*[^;]+;",
                        lambda match: (
                            f"{match.group(1)}"
                            "color: #F8FAFC;"
                        ),
                        base_style,
                        flags=re.MULTILINE,
                    )
                )

                # Dự phòng nếu label chưa có color
                # trong stylesheet ban đầu.
                if replaced_count == 0:
                    dark_label_style += """
                    QLabel {
                        color: #F8FAFC;
                    }
                    """

                label.setStyleSheet(
                    dark_label_style
                )

            else:
                # Light Mode: khôi phục chính xác
                # stylesheet và màu ban đầu.
                label.setStyleSheet(
                    base_style
                )

        self.theme_button.update()

    def _handle_sum_filter(
            self,
            criteria,
    ) -> None:
        """
        Chỉ tải lại các phần bị ảnh hưởng
        bởi bộ lọc vừa thay đổi.
        """

        tier_key = tuple(
            criteria.tiers
        )

        # Summary không phụ thuộc EQP hoặc Scrap Code.
        summary_key = (
            criteria.date_from,
            criteria.date_to,
            tier_key,
            tuple(sorted(criteria.models)),
        )


        # Daily phụ thuộc Date, EQP và Tier.
        daily_key = (
            criteria.date_from,
            criteria.date_to,
            criteria.eqp,
            tier_key,
            tuple(sorted(criteria.models)),
        )

        # Cảnh báo thiếu CUM chỉ phụ thuộc ngày.
        missing_dates_key = (
            criteria.date_from,
            criteria.date_to,
        )

        # Thứ tự người dùng tick không làm thay đổi kết quả.
        scrap_key = tuple(
            sorted(criteria.scrap_codes)
        )

        load_eqp_summary = (
                summary_key
                != self._last_summary_key
        )

        load_daily_summary = (
                daily_key
                != self._last_daily_key
        )
        load_prime_daily_summary = (
                daily_key
                != self._last_prime_daily_key
        )

        load_missing_dates = (
                missing_dates_key
                != self._last_missing_dates_key
        )

        scrap_changed = (
                scrap_key
                != self._last_scrap_key
        )

        if not any((
                load_eqp_summary,
                load_daily_summary,
                load_prime_daily_summary,
                load_missing_dates,
        )):
            if scrap_changed:
                self.sum_tab.update_daily_chart_scraps(
                    criteria.scrap_codes
                )

                self._last_scrap_key = (
                    scrap_key
                )

            # Không chạy query vì dữ liệu đã có trong cache.
            self._close_filter_loading_dialog()
            return

        if (
                self.sum_thread is not None
                and self.sum_thread.isRunning()
        ):
            return

        # Lưu tạm; chỉ commit sau khi worker thành công.
        self._pending_sum_keys = {
            "summary": summary_key,
            "daily": daily_key,
            "missing_dates": missing_dates_key,
            "scrap": scrap_key,
            "load_eqp_summary": load_eqp_summary,
            "load_daily_summary": load_daily_summary,
            "load_prime_daily_summary": (
                load_prime_daily_summary
            ),
            "load_missing_dates": load_missing_dates,
        }

        self._load_sum_data(
            date_from=criteria.date_from,
            date_to=criteria.date_to,
            eqpid=criteria.eqp,
            tiers=criteria.tiers,
            selected_scrap_codes=(
                criteria.scrap_codes
            ),
            load_eqp_summary=load_eqp_summary,
            load_daily_summary=load_daily_summary,
            load_prime_daily_summary=(
                load_prime_daily_summary
            ),
            load_missing_dates=load_missing_dates,
            selected_models=criteria.models,
        )

    def start_chart_preload(self) -> None:
        """
        Import Matplotlib và các module chart trong QThread.

        Hàm có thể được gọi từ QTimer hoặc khi người dùng
        Apply sớm nhưng luôn chỉ tạo một preload worker.
        """

        if self._chart_preload_state != "NOT_STARTED":
            return

        self._chart_preload_state = "LOADING"
        self._chart_preload_error = None

        self.chart_preload_thread = QThread(
            self
        )

        self.chart_preload_worker = (
            ChartPreloadWorker()
        )

        self.chart_preload_worker.moveToThread(
            self.chart_preload_thread
        )

        self.chart_preload_thread.started.connect(
            self.chart_preload_worker.run
        )

        self.chart_preload_worker.succeeded.connect(
            self._on_chart_preload_succeeded
        )

        self.chart_preload_worker.failed.connect(
            self._on_chart_preload_failed
        )

        self.chart_preload_worker.succeeded.connect(
            self.chart_preload_thread.quit
        )

        self.chart_preload_worker.failed.connect(
            self.chart_preload_thread.quit
        )

        self.chart_preload_thread.finished.connect(
            self.chart_preload_worker.deleteLater
        )

        self.chart_preload_thread.finished.connect(
            self._on_chart_preload_thread_finished
        )

        self.chart_preload_thread.start()

    def _request_filter_load(
            self,
            criteria,
    ) -> None:
        """
        Chỉ tiếp tục Apply sau khi thư viện chart sẵn sàng.

        Hộp thoại loading đã được mở tại
        _on_filter_applied(). Hàm này không tạo
        thêm hộp thoại loading khác.
        """

        if self._chart_preload_state == "READY":
            self._load_active_tab(
                criteria
            )
            return

        if self._chart_preload_state == "FAILED":
            self._close_filter_loading_dialog()

            QMessageBox.critical(
                self,
                "Không thể tải biểu đồ",
                self._chart_preload_error
                or "Không thể tải thư viện biểu đồ.",
            )
            return

        # Nếu người dùng Apply trong lúc preload,
        # chỉ giữ lại điều kiện filter mới nhất.
        self._pending_chart_filter_criteria = (
            criteria
        )

        # Trường hợp người dùng bấm Apply
        # trước khi QTimer bắt đầu preload.
        if self._chart_preload_state == "NOT_STARTED":
            self.start_chart_preload()

    def _on_chart_preload_succeeded(
            self,
    ) -> None:
        """
        Tiếp tục yêu cầu Apply đang chờ
        sau khi module chart đã import xong.

        Không đóng loading ở đây vì app còn phải
        query và cập nhật bảng/biểu đồ.
        """

        self._chart_preload_state = "READY"
        self._chart_preload_error = None

        pending_criteria = (
            self._pending_chart_filter_criteria
        )

        self._pending_chart_filter_criteria = None

        if pending_criteria is not None:
            # Module chart đã có trong sys.modules.
            # Tiếp tục query và cập nhật giao diện.
            self._load_active_tab(
                pending_criteria
            )

    def _on_chart_preload_failed(
            self,
            error_message: str,
    ) -> None:
        """Ghi nhận lỗi preload và dừng Apply đang chờ."""

        had_pending_filter = (
                self._pending_chart_filter_criteria
                is not None
        )

        self._chart_preload_state = "FAILED"
        self._chart_preload_error = (
            error_message
        )

        self._pending_chart_filter_criteria = None

        self._close_filter_loading_dialog()

        if had_pending_filter:
            QMessageBox.critical(
                self,
                "Không thể tải biểu đồ",
                error_message,
            )

    def _on_chart_preload_thread_finished(
            self,
    ) -> None:
        """Dọn worker và QThread preload."""

        if self.chart_preload_thread is not None:
            self.chart_preload_thread.deleteLater()

        self.chart_preload_thread = None
        self.chart_preload_worker = None

    def start_mail_preload(self) -> None:
        """
        Import requests và các module gửi mail
        sau khi giao diện chính đã hiển thị.

        Chỉ import thư viện, không login
        và không gửi bất kỳ request nào.
        """

        if self._mail_preload_state != "NOT_STARTED":
            return

        self._mail_preload_state = "LOADING"
        self._mail_preload_error = None

        self.mail_preload_thread = QThread(
            self
        )

        self.mail_preload_worker = (
            MailPreloadWorker()
        )

        self.mail_preload_worker.moveToThread(
            self.mail_preload_thread
        )

        self.mail_preload_thread.started.connect(
            self.mail_preload_worker.run
        )

        self.mail_preload_worker.succeeded.connect(
            self._on_mail_preload_succeeded
        )

        self.mail_preload_worker.failed.connect(
            self._on_mail_preload_failed
        )

        self.mail_preload_worker.succeeded.connect(
            self.mail_preload_thread.quit
        )

        self.mail_preload_worker.failed.connect(
            self.mail_preload_thread.quit
        )

        self.mail_preload_thread.finished.connect(
            self.mail_preload_worker.deleteLater
        )

        self.mail_preload_thread.finished.connect(
            self._on_mail_preload_thread_finished
        )

        self.mail_preload_thread.start()

    def _on_mail_preload_succeeded(
            self,
    ) -> None:
        """Đánh dấu thư viện mail đã sẵn sàng."""

        self._mail_preload_state = "READY"
        self._mail_preload_error = None

    def _on_mail_preload_failed(
            self,
            error_message: str,
    ) -> None:
        """
        Ghi nhận lỗi preload.

        Không hiện MessageBox ở startup vì
        đây không phải chức năng bắt buộc
        để mở Aging Yield.
        """

        self._mail_preload_state = "FAILED"
        self._mail_preload_error = (
            error_message
        )

    def _on_mail_preload_thread_finished(
            self,
    ) -> None:
        """Dọn QThread preload mail."""

        if self.mail_preload_thread is not None:
            self.mail_preload_thread.deleteLater()

        self.mail_preload_thread = None
        self.mail_preload_worker = None

    def _show_filter_loading_dialog(
            self,
    ) -> None:
        """
        Hiển thị loading trong quá trình Apply Filter.
        """

        if self.filter_loading_dialog is not None:
            return

        self.filter_loading_dialog = LoadingDialog(
            parent=self,
            text="Loading...",
            title="Please Wait",
        )

        self.filter_loading_dialog.show()

    def _close_filter_loading_dialog(
            self,
    ) -> None:
        """Đóng thông báo sau khi Apply hoàn tất."""

        if self.filter_loading_dialog is None:
            return

        self.filter_loading_dialog.close()
        self.filter_loading_dialog.deleteLater()

        self.filter_loading_dialog = None


    def _on_filter_applied(
            self,
            criteria,
    ) -> None:
        """
        Hiển thị loading và xử lý filter
        sau khi thư viện biểu đồ sẵn sàng.
        """

        self.filter_applied.emit(
            criteria
        )

        self._latest_filter_criteria = (
            criteria
        )

        # Mỗi lần bấm Apply đều hiển thị
        # duy nhất thông báo này.
        self._show_filter_loading_dialog()

        self._request_filter_load(
            criteria
        )

    def _on_tab_changed(
            self,
            tab_index: int,
    ) -> None:
        """
        Lazy-load tab vừa mở nhưng vẫn phải chờ
        thư viện biểu đồ được preload hoàn tất.
        """

        if not self._database_ready:
            return

        if tab_index in self._lazy_tab_hosts and self._lazy_tab_hosts[tab_index] is not None:
            self._ensure_lazy_tab(tab_index)

        if (
                self.tab_widget.currentWidget()
                is self.database_management_tab
        ):
            self.database_management_tab.load_if_needed()
            return
        if (
            self.tab_widget.currentWidget()
            is self.send_mail_tab
        ):
            self.send_mail_tab.load_if_needed()
            return
        if self._latest_filter_criteria is None:
            return

        self._request_filter_load(
            self._latest_filter_criteria
        )

    def _load_active_tab(
        self,
        criteria,
    ) -> None:
        """Không query hoặc render tab đang ẩn."""

        current_widget = (
            self.tab_widget.currentWidget()
        )

        if current_widget is self.database_management_tab:
            self.database_management_tab.load_if_needed()

            self._close_filter_loading_dialog()

            return

        current_widget = (
            self.tab_widget.currentWidget()
        )
        if current_widget is self.send_mail_tab:
            self.send_mail_tab.load_if_needed()

            self._close_filter_loading_dialog()
            return

        if current_widget is self.sum_tab:
            self._handle_sum_filter(
                criteria
            )
            return

        if current_widget is self.yield_eqp_tab:
            tier_key = tuple(
                criteria.tiers
            )

            data_key = (
                criteria.date_from,
                criteria.date_to,
                tier_key,
                tuple(sorted(criteria.models)),
            )

            scrap_key = tuple(
                sorted(
                    criteria.scrap_codes
                )
            )

            model_key = tuple(
                sorted(criteria.models)
            )

            self._handle_yield_eqp_filter(
                criteria=criteria,
                data_key=data_key,
                scrap_key=scrap_key,
                model_key=model_key,
            )

            return
        if current_widget is self.yield_slot_tab:
            self._handle_yield_slot_filter(
                criteria
            )
            return

        if current_widget is self.alarm_tab:
            self._handle_alarm_filter(
                criteria
            )

    def _load_sum_data(
            self,
            date_from: str,
            date_to: str,
            eqpid: str | None,
            tiers: list[str | None],
            selected_scrap_codes: list[str],
            load_eqp_summary: bool,
            load_daily_summary: bool,
            load_prime_daily_summary: bool,
            load_missing_dates: bool,
            selected_models: list[str] | None = None,
    ) -> None:
        """Chạy truy vấn CUM theo EQPID trong QThread."""

        if (
                self.sum_thread is not None
                and self.sum_thread.isRunning()
        ):
            return

        self.sum_tab.set_loading(
            date_from=date_from,
            date_to=date_to,
        )

        self.sum_thread = QThread(self)

        self.sum_worker = SumWorker(
            database_path=self.database_path,
            date_from=date_from,
            date_to=date_to,
            eqpid=eqpid,
            tiers=tiers,
            selected_scrap_codes=(
                selected_scrap_codes
            ),
            load_eqp_summary=load_eqp_summary,
            load_daily_summary=load_daily_summary,
            load_prime_daily_summary=(
                load_prime_daily_summary
            ),
            load_missing_dates=load_missing_dates,
            selected_models=selected_models,
        )

        self.sum_worker.moveToThread(
            self.sum_thread
        )

        self.sum_thread.started.connect(
            self.sum_worker.run
        )

        self.sum_worker.succeeded.connect(
            self._on_sum_data_loaded
        )

        self.sum_worker.failed.connect(
            self._on_sum_data_failed
        )

        self.sum_worker.succeeded.connect(
            self.sum_thread.quit
        )

        self.sum_worker.failed.connect(
            self.sum_thread.quit
        )

        self.sum_thread.finished.connect(
            self.sum_worker.deleteLater
        )

        self.sum_thread.finished.connect(
            self._on_sum_thread_finished
        )

        self.sum_thread.start()

    def _on_sum_data_loaded(
            self,
            result,
    ) -> None:
        """
        Hiển thị phần dữ liệu vừa tải và
        ghi nhận filter đã tải thành công.
        """

        self.sum_tab.load_sum_data(
            result
        )

        pending = self._pending_sum_keys

        # if pending is None:
        #     return
        if pending is None:
            self._close_filter_loading_dialog()
            return

        if result.eqp_summary is not None:
            self._last_summary_key = pending[
                "summary"
            ]

        if result.daily_summary is not None:
            self._last_daily_key = pending[
                "daily"
            ]
        if result.prime_daily_summary is not None:
            self._last_prime_daily_key = pending[
                "daily"
            ]

        if result.missing_cum_dates is not None:
            self._last_missing_dates_key = pending[
                "missing_dates"
            ]

        self._last_scrap_key = pending[
            "scrap"
        ]

        self._pending_sum_keys = None
        self._close_filter_loading_dialog()

    def _on_sum_data_failed(
            self,
            error_message: str,
    ) -> None:
        """Chỉ báo lỗi ở phần vừa được query."""

        pending = (
                self._pending_sum_keys
                or {}
        )

        self.sum_tab.show_error(
            error_message,
            clear_summary=pending.get(
                "load_eqp_summary",
                True,
            ),
            clear_daily=pending.get(
                "load_daily_summary",
                True,
            ),
            clear_missing_dates=pending.get(
                "load_missing_dates",
                True,
            ),
            clear_prime_daily=pending.get(
                "load_prime_daily_summary",
                True,
            ),
        )

        # Không cập nhật last key khi query lỗi.
        self._pending_sum_keys = None
        self._close_filter_loading_dialog()

    def _on_sum_thread_finished(
            self,
    ) -> None:
        """Dọn worker sau khi tải Tab Sum xong."""

        if self.sum_thread is not None:
            self.sum_thread.deleteLater()

        self.sum_thread = None
        self.sum_worker = None

    def _handle_yield_eqp_filter(
            self,
            criteria,
            data_key: tuple,
            scrap_key: tuple,
            model_key: tuple,
    ) -> None:
        data_changed = (
                data_key
                != self._last_yield_eqp_data_key
        )

        scrap_changed = (
                scrap_key
                != self._last_yield_eqp_scrap_key
        )

        model_changed = (
                model_key
                != self._last_yield_eqp_model_key
        )

        if not data_changed:
            if scrap_changed:
                self.yield_eqp_tab.update_chart_scraps(
                    criteria.scrap_codes
                )

                self._last_yield_eqp_scrap_key = (
                    scrap_key
                )

            if model_changed:
                self.yield_eqp_tab.update_product_chart_models(
                    criteria.models
                )

                self._last_yield_eqp_model_key = (
                    model_key
                )

            # Chỉ cập nhật chart từ cache, không chạy worker.
            self._close_filter_loading_dialog()
            return

        if (
                self.yield_eqp_thread is not None
                and self.yield_eqp_thread.isRunning()
        ):
            return

        self._pending_yield_eqp_keys = {
            "data": data_key,
            "scrap": scrap_key,
            "model": model_key,
        }

        self._load_yield_eqp_data(
            date_from=criteria.date_from,
            date_to=criteria.date_to,
            tiers=criteria.tiers,
            selected_scrap_codes=(
                criteria.scrap_codes
            ),
            selected_models=criteria.models,
        )

    def _load_yield_eqp_data(
        self,
        date_from: str,
        date_to: str,
        tiers: list[str | None],
        selected_scrap_codes: list[str],
        selected_models: list[str],
    ) -> None:
        """Chạy truy vấn Yield EQP trong QThread."""

        self.yield_eqp_tab.set_loading(
            date_from=date_from,
            date_to=date_to,
        )

        self.yield_eqp_thread = QThread(
            self
        )

        self.yield_eqp_worker = YieldEqpWorker(
            database_path=self.database_path,
            date_from=date_from,
            date_to=date_to,
            tiers=tiers,
            selected_scrap_codes=(
                selected_scrap_codes
            ),
            selected_models=selected_models,
        )

        self.yield_eqp_worker.moveToThread(
            self.yield_eqp_thread
        )

        self.yield_eqp_thread.started.connect(
            self.yield_eqp_worker.run
        )

        self.yield_eqp_worker.succeeded.connect(
            self._on_yield_eqp_data_loaded
        )

        self.yield_eqp_worker.failed.connect(
            self._on_yield_eqp_data_failed
        )

        self.yield_eqp_worker.succeeded.connect(
            self.yield_eqp_thread.quit
        )

        self.yield_eqp_worker.failed.connect(
            self.yield_eqp_thread.quit
        )

        self.yield_eqp_thread.finished.connect(
            self.yield_eqp_worker.deleteLater
        )

        self.yield_eqp_thread.finished.connect(
            self._on_yield_eqp_thread_finished
        )

        self.yield_eqp_thread.start()

    def _on_yield_eqp_data_loaded(
        self,
        result,
    ) -> None:
        """Hiển thị và commit cache key."""

        self.yield_eqp_tab.load_data(
            result
        )

        pending = (
            self._pending_yield_eqp_keys
        )

        if pending is not None:
            self._last_yield_eqp_data_key = (
                pending["data"]
            )

            self._last_yield_eqp_scrap_key = (
                pending["scrap"]
            )
            self._last_yield_eqp_model_key = (
                pending["model"]
            )

        self._pending_yield_eqp_keys = None
        self._close_filter_loading_dialog()

    def _on_yield_eqp_data_failed(
        self,
        error_message: str,
    ) -> None:
        """Không commit cache nếu query lỗi."""

        self.yield_eqp_tab.show_error(
            error_message
        )

        self._pending_yield_eqp_keys = None
        self._close_filter_loading_dialog()

    def _on_yield_eqp_thread_finished(
        self,
    ) -> None:
        """Dọn worker và QThread."""

        if self.yield_eqp_thread is not None:
            self.yield_eqp_thread.deleteLater()

        self.yield_eqp_thread = None
        self.yield_eqp_worker = None

    def _handle_yield_slot_filter(
            self,
            criteria,
    ) -> None:
        """
        Query lại khi Date, Tier, EQP
        hoặc Chamber thay đổi.
        """

        if (
                criteria.eqp is None
                or criteria.chamber is None
        ):
            self._last_yield_slot_key = None
            self._pending_yield_slot_key = None

            self.yield_slot_tab.show_selection_required(
                criteria.eqp,
                criteria.chamber,
            )

            self._close_filter_loading_dialog()
            return

        data_key = self._build_yield_slot_key(
            criteria
        )

        # Filter không đổi thì dùng dữ liệu hiện có.
        if data_key == self._last_yield_slot_key:
            self._close_filter_loading_dialog()
            return

        # Kết quả cũ sẽ được kiểm tra lại khi worker xong.
        if (
                self.yield_slot_thread is not None
                and self.yield_slot_thread.isRunning()
        ):
            return

        self._pending_yield_slot_key = (
            data_key
        )

        self.yield_slot_tab.set_loading(
            criteria.eqp,
            criteria.chamber,
        )

        self.yield_slot_thread = QThread(
            self
        )

        self.yield_slot_worker = YieldSlotWorker(
            database_path=self.database_path,
            date_from=criteria.date_from,
            date_to=criteria.date_to,
            eqp=criteria.eqp,
            chamber=criteria.chamber,
            tiers=criteria.tiers,
            selected_models=criteria.models,
        )

        self.yield_slot_worker.moveToThread(
            self.yield_slot_thread
        )

        self.yield_slot_thread.started.connect(
            self.yield_slot_worker.run
        )

        self.yield_slot_worker.succeeded.connect(
            self._on_yield_slot_data_loaded
        )

        self.yield_slot_worker.failed.connect(
            self._on_yield_slot_data_failed
        )

        self.yield_slot_worker.succeeded.connect(
            self.yield_slot_thread.quit
        )

        self.yield_slot_worker.failed.connect(
            self.yield_slot_thread.quit
        )

        self.yield_slot_thread.finished.connect(
            self.yield_slot_worker.deleteLater
        )

        self.yield_slot_thread.finished.connect(
            self._on_yield_slot_thread_finished
        )

        self.yield_slot_thread.start()

    @staticmethod
    def _build_yield_slot_key(
        criteria,
    ) -> tuple | None:
        """Cache theo các bộ lọc dùng để truy vấn Yield Slot."""

        if (
            criteria is None
            or criteria.eqp is None
            or criteria.chamber is None
        ):
            return None

        return (
            criteria.date_from,
            criteria.date_to,
            criteria.eqp,
            criteria.chamber,
            tuple(criteria.tiers),
            tuple(sorted(criteria.models)),
        )

    def _on_yield_slot_data_loaded(
            self,
            result,
    ) -> None:
        """Hiển thị kết quả nếu filter vẫn còn đúng."""

        latest_key = (
            self._build_yield_slot_key(
                self._latest_filter_criteria
            )
        )

        # Người dùng đã thay filter trong khi query.
        if (
                self._pending_yield_slot_key is None
                or self._pending_yield_slot_key
                != latest_key
        ):
            self._pending_yield_slot_key = None

            self._reload_yield_slot_after_finish = (
                True
            )

            return

        self.yield_slot_tab.load_data(
            result
        )

        self._last_yield_slot_key = (
            self._pending_yield_slot_key
        )

        self._pending_yield_slot_key = None
        self._close_filter_loading_dialog()

    def _on_yield_slot_data_failed(
            self,
            error_message: str,
    ) -> None:
        """Hiển thị lỗi nếu request vẫn còn hiện hành."""

        latest_key = (
            self._build_yield_slot_key(
                self._latest_filter_criteria
            )
        )

        if (
                self._pending_yield_slot_key is None
                or self._pending_yield_slot_key
                != latest_key
        ):
            self._pending_yield_slot_key = None

            self._reload_yield_slot_after_finish = (
                True
            )

            return

        self.yield_slot_tab.show_error(
            error_message
        )

        self._pending_yield_slot_key = None

        self._close_filter_loading_dialog()

    def _on_yield_slot_thread_finished(
            self,
    ) -> None:
        """Dọn worker và tải filter mới nếu cần."""

        if self.yield_slot_thread is not None:
            self.yield_slot_thread.deleteLater()

        self.yield_slot_thread = None
        self.yield_slot_worker = None

        should_reload = (
            self._reload_yield_slot_after_finish
        )

        self._reload_yield_slot_after_finish = (
            False
        )

        if (
                should_reload
                and self._latest_filter_criteria
                is not None
                and self.tab_widget.currentWidget()
                is self.yield_slot_tab
        ):
            self._handle_yield_slot_filter(
                self._latest_filter_criteria
            )

    def _handle_alarm_filter(
        self,
        criteria,
    ) -> None:
        """Query Alarm theo đúng From và To."""

        alarm_key = self._build_alarm_key(
            criteria
        )

        if self.alarm_tab.is_saving():
            self._close_filter_loading_dialog()
            QMessageBox.warning(
                self, "Alarm", "Đang lưu Alarm. Vui lòng thử lại bộ lọc sau."
            )
            return
        # Luôn đọc lại Alarm để lấy trạng thái từ máy khác và config mới.

        if (
            self.alarm_thread is not None
            and self.alarm_thread.isRunning()
        ):
            self._pending_alarm_key = alarm_key

            self._reload_alarm_after_finish = (
                True
            )

            return

        self._pending_alarm_key = alarm_key

        self.alarm_tab.set_loading(
            date_from=criteria.date_from,
            date_to=criteria.date_to,
        )

        self.alarm_thread = QThread(self)

        from workers.alarm_worker import AlarmWorker
        self.alarm_worker = AlarmWorker(
            database_path=self.database_path,
            date_from=criteria.date_from,
            date_to=criteria.date_to,
            # selected_models=criteria.models,
        )

        self.alarm_worker.moveToThread(
            self.alarm_thread
        )

        self.alarm_thread.started.connect(
            self.alarm_worker.run
        )

        self.alarm_worker.succeeded.connect(
            self._on_alarm_data_loaded
        )

        self.alarm_worker.failed.connect(
            self._on_alarm_data_failed
        )

        self.alarm_worker.succeeded.connect(
            self.alarm_thread.quit
        )

        self.alarm_worker.failed.connect(
            self.alarm_thread.quit
        )

        self.alarm_thread.finished.connect(
            self.alarm_worker.deleteLater
        )

        self.alarm_thread.finished.connect(
            self._on_alarm_thread_finished
        )

        self.alarm_thread.start()

    @staticmethod
    # def _build_alarm_key(
    #         criteria,
    # ) -> tuple | None:
    #     """Cache Alarm theo khoảng ngày và Model."""
    #
    #     if criteria is None:
    #         return None
    #
    #     return (
    #         criteria.date_from,
    #         criteria.date_to,
    #         tuple(
    #             sorted(
    #                 set(criteria.models)
    #             )
    #         ),
    #     )
    @staticmethod
    def _build_alarm_key(
            criteria,
    ) -> tuple | None:
        """Cache Alarm chỉ theo khoảng ngày."""

        if criteria is None:
            return None

        return (
            criteria.date_from,
            criteria.date_to,
        )

    def _on_alarm_data_loaded(
        self,
        result,
    ) -> None:
        """Chỉ hiển thị kết quả còn đúng filter."""

        latest_key = self._build_alarm_key(
            self._latest_filter_criteria
        )

        result_key = (
            result.date_from,
            result.date_to,
            # result.selected_models,
        )

        if result_key != latest_key:
            self._reload_alarm_after_finish = (
                True
            )

            return

        self.alarm_tab.load_data(
            result
        )

        self._last_alarm_key = result_key
        self._pending_alarm_key = None
        self._close_filter_loading_dialog()

    def _on_alarm_data_failed(
        self,
        error_message: str,
    ) -> None:
        """Hiển thị lỗi request Alarm hiện hành."""

        latest_key = self._build_alarm_key(
            self._latest_filter_criteria
        )

        if (
            self._pending_alarm_key
            != latest_key
        ):
            self._reload_alarm_after_finish = (
                True
            )

            return

        self.alarm_tab.show_error(
            error_message
        )

        self._pending_alarm_key = None

        self._close_filter_loading_dialog()

    def _on_alarm_thread_finished(
        self,
    ) -> None:
        """Dọn worker và tải filter mới nếu cần."""

        if self.alarm_thread is not None:
            self.alarm_thread.deleteLater()

        self.alarm_thread = None
        self.alarm_worker = None

        should_reload = (
            self._reload_alarm_after_finish
        )

        self._reload_alarm_after_finish = (
            False
        )

        if (
            should_reload
            and self._latest_filter_criteria
            is not None
            and self.tab_widget.currentWidget()
            is self.alarm_tab
        ):
            self._handle_alarm_filter(
                self._latest_filter_criteria
            )

    def _choose_prime_log_folder(
            self,
    ) -> None:
        """Chọn ngày và folder gốc chứa toàn bộ log PRIME."""

        dialog = PrimeLogImportDialog(
            self
        )

        if dialog.exec_() != dialog.Accepted:
            return

        from_date, to_date = dialog.selected_date_range()
        self._start_prime_import(
            root_folder=dialog.selected_folder(),
            from_date=from_date,
            to_date=to_date,
        )

    def _choose_cum_excel_file(
        self,
    ) -> None:
        """Mở hộp thoại để người dùng chọn file Excel CUM."""

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file CUM",
            "",
            "Excel Files (*.xlsx)",
        )

        if not file_path:
            return

        self._start_cum_import(
            excel_path=Path(file_path)
        )

    def _start_prime_import(
            self,
            root_folder: Path,
            from_date: str,
            to_date: str,
    ) -> None:
        """Chạy import log PRIME trong QThread theo khoảng ngày."""

        self._set_import_buttons_enabled(
            False
        )

        self._show_loading_dialog(
            import_type="PRIME"
        )

        self.import_thread = QThread(
            self
        )

        self.import_worker = PrimeImportWorker(
            database_path=self.database_path,
            root_folder=root_folder,
            from_date=from_date,
            to_date=to_date,
        )

        self.import_worker.moveToThread(
            self.import_thread
        )

        self.import_thread.started.connect(
            self.import_worker.run
        )

        self.import_worker.succeeded.connect(
            self._on_prime_import_success
        )

        self.import_worker.failed.connect(
            self._on_prime_import_failed
        )

        self.import_worker.succeeded.connect(
            self.import_thread.quit
        )

        self.import_worker.failed.connect(
            self.import_thread.quit
        )

        self.import_thread.finished.connect(
            self.import_worker.deleteLater
        )

        self.import_thread.finished.connect(
            self._on_import_thread_finished
        )

        self.import_thread.start()
    def _start_cum_import(
        self,
        excel_path: Path,
    ) -> None:
        """Khởi động worker Import CUM trong QThread."""

        self._set_import_buttons_enabled(False)

        self._show_loading_dialog(
            import_type="CUM"
        )

        self.import_thread = QThread(self)

        self.import_worker = CumImportWorker(
            database_path=self.database_path,
            excel_path=excel_path,
        )

        self.import_worker.moveToThread(
            self.import_thread
        )

        self.import_thread.started.connect(
            self.import_worker.run
        )

        self.import_worker.succeeded.connect(
            self._on_cum_import_success
        )

        self.import_worker.failed.connect(
            self._on_cum_import_failed
        )

        self.import_worker.succeeded.connect(
            self.import_thread.quit
        )

        self.import_worker.failed.connect(
            self.import_thread.quit
        )

        self.import_thread.finished.connect(
            self.import_worker.deleteLater
        )

        self.import_thread.finished.connect(
            self._on_import_thread_finished
        )

        self.import_thread.start()

    def _show_loading_dialog(
            self,
            import_type: str,
    ) -> None:
        """Hiển thị loading khi import PRIME/CUM."""

        if self.loading_dialog is not None:
            return

        self.loading_dialog = LoadingDialog(
            parent=self,
            title="Please Wait",
            text="Loading ...",
        )

        self.loading_dialog.show()

    def _on_prime_import_success(
        self,
        result,
    ) -> None:
        """Hiển thị kết quả Import PRIME và reload cache filter."""

        imported_dates = ", ".join(
            result.imported_dates
        )

        QMessageBox.information(
            self,
            "Import PRIME thành công",
            "Import PRIME thành công.\n\n"
        )

        # self._reload_filter_options()
        if self.database_management_tab is not None:
            self.database_management_tab.mark_data_changed("PRIME")
        self._invalidate_prime_daily_cache()
        self._invalidate_alarm_cache()
        self._reload_filter_options()

    def _invalidate_yield_eqp_cache(
        self,
    ) -> None:
        """Xóa cache sau khi PRIME/CUM thay đổi."""

        self._last_yield_eqp_data_key = None
        self._last_yield_eqp_scrap_key = None
        self._pending_yield_eqp_keys = None
        self._last_yield_eqp_model_key = None

        self.yield_eqp_tab.invalidate_cache()

    def _invalidate_alarm_cache(
        self,
    ) -> None:
        """Xóa cache Alarm khi PRIME/Tier đổi."""

        self._last_alarm_key = None
        self._pending_alarm_key = None

        self._reload_alarm_after_finish = (
            False
        )

        if self.alarm_tab is not None:
            self.alarm_tab.invalidate_cache()

    def _on_prime_import_failed(
        self,
        error_message: str,
    ) -> None:
        """Hiển thị lỗi khi Import PRIME thất bại."""

        QMessageBox.critical(
            self,
            "Import PRIME thất bại",
            error_message,
        )

    def _on_cum_import_success(
        self,
        result,
    ) -> None:
        """Hiển thị kết quả Import CUM và reload cache filter."""

        imported_dates = ", ".join(
            result.imported_dates
        )

        QMessageBox.information(
            self,
            "Import CUM thành công",
            "Import CUM thành công.\n\n"
        )
        if self.database_management_tab is not None:
            self.database_management_tab.mark_data_changed("CUM")
        self._invalidate_sum_cache()
        self._reload_filter_options()

    def _invalidate_sum_cache(
            self,
    ) -> None:
        """Xóa cache Sum khi dữ liệu CUM thay đổi."""
        self._last_prime_daily_key = None
        self._last_summary_key = None
        self._last_daily_key = None
        self._last_missing_dates_key = None
        self._last_scrap_key = None
        self._pending_sum_keys = None

        self.sum_tab.invalidate_cache()
        self._invalidate_yield_eqp_cache()
        self._invalidate_yield_slot_cache()
        self._invalidate_alarm_cache()
    def _invalidate_prime_daily_cache(
            self,
    ) -> None:
        """Xóa cache Prime Daily sau Import PRIME."""

        self._last_prime_daily_key = None
        self._pending_sum_keys = None

        self.sum_tab.invalidate_prime_cache()
        self._invalidate_yield_eqp_cache()
        self._invalidate_yield_slot_cache()

    def _invalidate_yield_slot_cache(
            self,
    ) -> None:
        """Xóa cache Yield Slot khi PRIME/Tier đổi."""

        self._last_yield_slot_key = None
        self._pending_yield_slot_key = None

        self._reload_yield_slot_after_finish = (
            False
        )

        self.yield_slot_tab.invalidate_cache()
    def _on_cum_import_failed(
        self,
        error_message: str,
    ) -> None:
        """Hiển thị lỗi khi Import CUM thất bại."""

        QMessageBox.critical(
            self,
            "Import CUM thất bại",
            error_message,
        )

    def _reload_filter_options(
        self,
    ) -> None:
        """Chạy worker để tải lại EQP, Chamber và Scrap code từ cache."""
        from startup_profiler import log_startup
        log_startup("filter_worker_thread_start_requested")

        if (
            self.filter_option_thread is not None
            and self.filter_option_thread.isRunning()
        ):
            return

        self.filter_option_thread = QThread(self)

        self.filter_option_worker = FilterOptionWorker(
            database_path=self.database_path
        )

        self.filter_option_worker.moveToThread(
            self.filter_option_thread
        )

        self.filter_option_thread.started.connect(
            self.filter_option_worker.run
        )

        self.filter_option_worker.succeeded.connect(
            self._on_filter_options_loaded
        )

        self.filter_option_worker.failed.connect(
            self._on_filter_options_failed
        )

        self.filter_option_worker.succeeded.connect(
            self.filter_option_thread.quit
        )

        self.filter_option_worker.failed.connect(
            self.filter_option_thread.quit
        )

        self.filter_option_thread.finished.connect(
            self.filter_option_worker.deleteLater
        )

        self.filter_option_thread.finished.connect(
            self._on_filter_option_thread_finished
        )

        self.filter_option_thread.start()

    def _on_filter_options_loaded(
            self,
            result,
    ) -> None:
        """Đổ dữ liệu cache vào FilterPanel."""
        from startup_profiler import log_startup
        import time
        started = time.perf_counter()
        log_startup("filter_options_received", f"EQP={len(result.eqps)}; Chamber={len(result.chambers)}; Scrap={len(result.scrap_codes)}; Tier={len(result.tiers)}; Model={len(result.models)}")
        self.filter_panel.load_options(result)
        log_startup("filter_options_rendered", f"elapsed={time.perf_counter() - started:.3f}s")
        self.filter_panel.setEnabled(True)

    def _on_filter_options_failed(
        self,
        error_message: str,
    ) -> None:
        """Hiển thị trạng thái lỗi khi không tải được option filter."""
        from startup_profiler import log_startup
        log_startup("filter_options_failed", error_message)
        # Keep the rest of the application usable if the cache read fails.
        self.filter_panel.setEnabled(True)

        # self.filter_status_label.setText(
        #     f"Không thể tải bộ lọc: {error_message}"
        # )

    def _on_filter_option_thread_finished(
        self,
    ) -> None:
        """Dọn QThread và worker sau khi tải option filter xong."""
        from startup_profiler import log_startup
        log_startup("filter_worker_thread_finished")

        if self.filter_option_thread is not None:
            self.filter_option_thread.deleteLater()

        self.filter_option_thread = None
        self.filter_option_worker = None

    def _set_import_buttons_enabled(
            self,
            is_enabled: bool,
    ) -> None:
        """Bật hoặc tắt nút import thông qua FilterPanel."""

        self.filter_panel.set_import_buttons_enabled(
            is_enabled
        )

    def _on_import_thread_finished(
        self,
    ) -> None:
        """Dọn QThread import, loading dialog và bật lại nút import."""

        if self.loading_dialog is not None:
            self.loading_dialog.close()

            self.loading_dialog.deleteLater()

            self.loading_dialog = None

        self._set_import_buttons_enabled(True)

        if self.import_thread is not None:
            self.import_thread.deleteLater()

        self.import_thread = None
        self.import_worker = None

    def showEvent(self, event) -> None:
        """Record when Qt actually shows the main window."""
        super().showEvent(event)
        if not getattr(self, "_startup_show_logged", False):
            self._startup_show_logged = True
            from startup_profiler import log_startup
            log_startup("main_window_first_show_event")

    def closeEvent(
        self,
        event: QCloseEvent,
    ) -> None:
        """Ngăn đóng app khi đang import hoặc tải option filter."""

        is_import_running = (
            self.import_thread is not None
            and self.import_thread.isRunning()
        )

        is_filter_loading = (
            self.filter_option_thread is not None
            and self.filter_option_thread.isRunning()
        )
        is_chart_preload_loading = (
                self.chart_preload_thread is not None
                and self.chart_preload_thread.isRunning()
        )
        is_mail_preload_loading = (
                self.mail_preload_thread is not None
                and self.mail_preload_thread.isRunning()
        )
        is_sum_loading = (
                self.sum_thread is not None
                and self.sum_thread.isRunning()
        )
        is_yield_eqp_loading = (
            self.yield_eqp_thread is not None
            and self.yield_eqp_thread.isRunning()
        )
        is_yield_slot_loading = (
                self.yield_slot_thread is not None
                and self.yield_slot_thread.isRunning()
        )
        is_alarm_loading = (
            self.alarm_thread is not None
            and self.alarm_thread.isRunning()
        )
        is_database_management_loading = (
            self.database_management_tab is not None
            and self.database_management_tab.is_busy()
        )
        is_mail_login_loading = (
            self.send_mail_tab is not None
            and self.send_mail_tab.is_busy()
        )
        is_report_loading = (
            self.report_tab is not None
            and self.report_tab.is_busy()
        )

        if (
                is_import_running
                or is_filter_loading
                or is_chart_preload_loading
                or is_mail_preload_loading
                or is_sum_loading
                or is_yield_eqp_loading
                or is_yield_slot_loading
                or is_alarm_loading
                or (self.alarm_tab is not None and self.alarm_tab.is_saving())
                or is_database_management_loading
                or is_mail_login_loading
                or is_report_loading
        ):
            QMessageBox.warning(
                self,
                "Tác vụ đang chạy",
                "Không thể đóng ứng dụng khi tác vụ đang chạy.",
            )


            event.ignore()
            return

        event.accept()
