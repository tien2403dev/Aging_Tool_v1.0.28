from __future__ import annotations

from PyQt5.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    Qt,
)
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLayout,
    QScrollArea,
    QSizePolicy,
    QStyle,
    QTableView,
    QVBoxLayout,
    QWidget,
)

class YieldSlotTableView(QTableView):
    """
    QTableView không tự scroll dọc.

    Khi lăn chuột theo chiều dọc trên bảng,
    chuyển thao tác scroll sang QScrollArea của tab.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self._outer_scroll_area = None

    def set_outer_scroll_area(
        self,
        scroll_area: QScrollArea,
    ) -> None:
        """Gắn vùng scroll dọc của toàn tab."""

        self._outer_scroll_area = (
            scroll_area
        )

    def wheelEvent(
        self,
        event,
    ) -> None:
        """Chuyển wheel dọc sang scroll của toàn tab."""

        vertical_delta = (
            event.pixelDelta().y()
            or event.angleDelta().y()
        )

        horizontal_delta = (
            event.pixelDelta().x()
            or event.angleDelta().x()
        )

        is_horizontal_scroll = (
            abs(horizontal_delta)
            > abs(vertical_delta)
            or bool(
                event.modifiers()
                & Qt.ShiftModifier
            )
        )

        if (
            self._outer_scroll_area is not None
            and vertical_delta != 0
            and not is_horizontal_scroll
        ):
            scroll_bar = (
                self._outer_scroll_area
                .verticalScrollBar()
            )

            scroll_bar.setValue(
                scroll_bar.value()
                - vertical_delta
            )

            event.accept()
            return

        super().wheelEvent(event)

class YieldSlotTableModel(
    QAbstractTableModel
):
    """Model nhẹ cho bảng có 120 cột slot."""

    FIXED_HEADERS = [
        "Date",
        "In",
        "Pass",
        "Fail",
        "Yield",
    ]

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self._result = None
        self._headers: list[str] = []

    def set_result(
        self,
        result,
    ) -> None:
        """Thay toàn bộ dữ liệu bằng một lần reset."""

        self.beginResetModel()

        self._result = result

        self._headers = [
            *self.FIXED_HEADERS,
            *[
                str(slot_no)
                for slot_no in result.slots
            ],
        ]

        self.endResetModel()

    def clear(self) -> None:
        """Xóa dữ liệu và header."""

        self.beginResetModel()

        self._result = None
        self._headers = []

        self.endResetModel()

    def rowCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        """Trả số ngày đang hiển thị."""

        if (
            parent.isValid()
            or self._result is None
        ):
            return 0

        return len(
            self._result.rows
        )

    def columnCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        """Trả 5 cột metric cộng 120 slot."""

        if parent.isValid():
            return 0

        return len(
            self._headers
        )

    def data(
        self,
        index,
        role=Qt.DisplayRole,
    ):
        """Chỉ tạo giá trị cho ô view cần render."""

        if (
            not index.isValid()
            or self._result is None
        ):
            return None

        row = self._result.rows[
            index.row()
        ]

        column = index.column()

        if role == Qt.TextAlignmentRole:
            return int(
                Qt.AlignCenter
            )

        # Tô hồng những slot có fail.
        if (
            role == Qt.BackgroundRole
            and column >= 5
        ):
            slot_no = self._result.slots[
                column - 5
            ]

            if (
                row.fail_qty_by_slot.get(
                    slot_no,
                    0,
                )
                > 0
            ):
                return QColor(
                    "#F9A8D4"
                )

        if role != Qt.DisplayRole:
            return None

        if column == 0:
            return row.date

        if column == 1:
            return str(
                row.in_qty
            )

        if column == 2:
            return str(
                row.pass_qty
            )

        if column == 3:
            return str(
                row.fail_qty
            )

        if column == 4:
            if row.yield_percent is None:
                return "—"

            return (
                f"{row.yield_percent:.2f}%"
            )

        slot_no = self._result.slots[
            column - 5
        ]

        fail_qty = (
            row.fail_qty_by_slot.get(
                slot_no,
                0,
            )
        )

        # Slot bằng 0 để trống.
        return (
            str(fail_qty)
            if fail_qty > 0
            else ""
        )

    def headerData(
        self,
        section,
        orientation,
        role=Qt.DisplayRole,
    ):
        """Hiển thị tiêu đề cột."""

        if (
            role == Qt.DisplayRole
            and orientation == Qt.Horizontal
            and 0 <= section < len(self._headers)
        ):
            return self._headers[
                section
            ]

        if role == Qt.TextAlignmentRole:
            return int(
                Qt.AlignCenter
            )

        return None

class YieldSlotScrapTableModel(
    QAbstractTableModel
):
    """Model bảng tổng hợp Slot theo Scrapcode."""

    FIXED_HEADERS = [
        "Slot",
        "In",
        "Pass",
        "Fail",
        "Yield",
    ]

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self._result = None
        self._headers: list[str] = []

    def set_result(
        self,
        result,
    ) -> None:
        """Thay toàn bộ dữ liệu trong một lần reset."""

        self.beginResetModel()

        self._result = result
        self._headers = [
            *self.FIXED_HEADERS,
            *result.scrap_codes,
        ]

        self.endResetModel()

    def clear(self) -> None:
        """Xóa dữ liệu hiện tại."""

        self.beginResetModel()

        self._result = None
        self._headers = []

        self.endResetModel()

    def rowCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        """Trả số Slot đang hiển thị."""

        if (
            parent.isValid()
            or self._result is None
        ):
            return 0

        return len(
            self._result.rows
        )

    def columnCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        """Trả 5 cột cố định và các cột Scrapcode."""

        if parent.isValid():
            return 0

        return len(
            self._headers
        )

    def data(
        self,
        index,
        role=Qt.DisplayRole,
    ):
        """Trả nội dung cho ô đang được render."""

        if (
            not index.isValid()
            or self._result is None
        ):
            return None

        row = self._result.rows[
            index.row()
        ]

        column = index.column()

        if role == Qt.TextAlignmentRole:
            return int(
                Qt.AlignCenter
            )

        # Tô màu ô có Scrapcode.
        if (
            role == Qt.BackgroundRole
            and column >= 5
        ):
            scrap_code = (
                self._result.scrap_codes[
                    column - 5
                ]
            )

            scrap_qty = (
                row.scrap_qty_by_code.get(
                    scrap_code,
                    0,
                )
            )

            if scrap_qty > 0:
                return QColor(
                    "#F9A8D4"
                )

        if role != Qt.DisplayRole:
            return None

        if column == 0:
            return str(
                row.slot
            )

        if column == 1:
            return str(
                row.in_qty
            )

        if column == 2:
            return str(
                row.pass_qty
            )

        if column == 3:
            return str(
                row.fail_qty
            )

        if column == 4:
            if row.yield_percent is None:
                return "—"

            return (
                f"{row.yield_percent:.2f}%"
            )

        scrap_code = (
            self._result.scrap_codes[
                column - 5
            ]
        )

        scrap_qty = (
            row.scrap_qty_by_code.get(
                scrap_code,
                0,
            )
        )

        # Giá trị bằng 0 hiển thị ô trống.
        return (
            str(scrap_qty)
            if scrap_qty > 0
            else ""
        )

    def headerData(
        self,
        section,
        orientation,
        role=Qt.DisplayRole,
    ):
        """Hiển thị tên cột."""

        if (
            role == Qt.DisplayRole
            and orientation == Qt.Horizontal
            and 0 <= section < len(self._headers)
        ):
            return self._headers[
                section
            ]

        if role == Qt.TextAlignmentRole:
            return int(
                Qt.AlignCenter
            )

        return None
class YieldSlotTab(QWidget):
    """Hiển thị Daily PRIME Yield theo Slot."""
    FIXED_COLUMN_COUNT = 5

    ROW_HEIGHT = 24
    HEADER_HEIGHT = 30
    SLOT_COLUMN_WIDTH = 30

    MAX_TABLE_HEIGHT = 500

    FIXED_COLUMN_WIDTHS = [
        60,  # Date
        60,  # In
        60,  # Pass
        60,  # Fail
        60,  # Yield
    ]
    SCRAP_COLUMN_WIDTH = 44

    SCRAP_FIXED_COLUMN_WIDTHS = [
        60,  # Slot
        60,  # In
        60,  # Pass
        60,  # Fail
        60,  # Yield
    ]
    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self._build_ui()

    def _build_ui(self) -> None:
        """
        Tạo vùng scroll dọc toàn tab và
        hai bảng dùng chung một model.

        Bảng trái cố định Date → Yield.
        Bảng phải chỉ scroll các cột Slot.
        """

        outer_layout = QVBoxLayout(self)

        outer_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.scroll_area = QScrollArea(
            self
        )

        self.scroll_area.setWidgetResizable(
            True
        )

        self.scroll_area.setFrameShape(
            QScrollArea.NoFrame
        )

        # Chỉ scroll dọc toàn màn hình.
        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.scroll_content = QWidget()

        main_layout = QVBoxLayout(
            self.scroll_content
        )

        main_layout.setContentsMargins(
            10,
            10,
            10,
            10,
        )

        main_layout.setSpacing(6)

        # Giúp QScrollArea nhận đúng chiều cao
        # khi bảng tự tăng để hiện tất cả các dòng.
        main_layout.setSizeConstraint(
            QLayout.SetMinimumSize
        )

        self.title_label = QLabel(
            "Daily Prime Yield by Slot | "
            "EQP:- & Chamber: -"
        )

        self.title_label.setFixedHeight(
            24
        )

        self.title_label.setStyleSheet(
            """
            font-size: 14px;
            font-weight: bold;
            color: #222222;
            """
        )

        self.status_label = QLabel(
            "Vui lòng chọn EQP, Chamber "
            "và bấm Apply Filter."
        )

        self.status_label.setStyleSheet(
            """
            color: #64748B;
            font-size: 12px;
            """
        )

        self.table_model = (
            YieldSlotTableModel(self)
        )

        # Bảng bên trái:
        # cố định Date, In, Pass, Fail, Yield.
        self.fixed_table = (
            self._create_table_view()
        )

        self.fixed_table.setModel(
            self.table_model
        )

        self.fixed_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )
        self.fixed_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.fixed_table.setFocusPolicy(
            Qt.NoFocus
        )

        # Bảng bên phải:
        # chỉ hiển thị và scroll 120 cột Slot.
        self.slot_table = (
            self._create_table_view()
        )

        self.slot_table.setModel(
            self.table_model
        )

        self.slot_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.slot_table.setHorizontalScrollMode(
            QAbstractItemView.ScrollPerPixel
        )

        self.slot_table.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        # Giữ tên self.table nếu đoạn code khác
        # trong project đang tham chiếu tới self.table.
        self.table = self.slot_table

        self.slot_table.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )
        self.fixed_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.slot_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        # Đồng bộ vị trí dòng giữa hai bảng.
        self.fixed_table.verticalScrollBar().valueChanged.connect(
            self.slot_table.verticalScrollBar().setValue
        )

        self.slot_table.verticalScrollBar().valueChanged.connect(
            self.fixed_table.verticalScrollBar().setValue
        )

        self.table_container = QWidget()

        table_layout = QHBoxLayout(
            self.table_container
        )

        table_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        table_layout.setSpacing(0)

        # Container riêng cho bảng cố định bên trái.
        self.fixed_table_container = QWidget()

        fixed_layout = QVBoxLayout(
            self.fixed_table_container
        )

        fixed_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        fixed_layout.setSpacing(0)

        fixed_layout.addWidget(
            self.fixed_table
        )

        # Khoảng trống này sẽ nằm đúng vị trí
        # horizontal scrollbar của bảng bên phải.
        self.fixed_bottom_spacer = QWidget()

        self.fixed_bottom_spacer.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        self.fixed_bottom_spacer.setStyleSheet(
            """
            QWidget {
                background-color: #FFFFFF;
                border-left: 1px solid #94A3B8;
                border-bottom: 1px solid #94A3B8;
                border-right: none;
                border-top: none;
            }
            """
        )

        fixed_layout.addWidget(
            self.fixed_bottom_spacer
        )

        table_layout.addWidget(
            self.fixed_table_container
        )

        table_layout.addWidget(
            self.slot_table,
            1,
        )

        self._build_scrap_table_section()

        main_layout.addWidget(
            self.title_label
        )

        main_layout.addWidget(
            self.status_label
        )

        main_layout.addWidget(
            self.table_container
        )
        main_layout.addSpacing(18)

        main_layout.addWidget(
            self.scrap_title_label
        )

        main_layout.addWidget(
            self.scrap_status_label
        )

        main_layout.addWidget(
            self.scrap_table_container
        )

        main_layout.addStretch()

        self.scroll_area.setWidget(
            self.scroll_content
        )

        outer_layout.addWidget(
            self.scroll_area
        )

        self._update_table_height(
            row_count=0
        )
        self._update_scrap_table_height(
            row_count=0
        )

    def _create_table_view(
            self,
    ) -> YieldSlotTableView:
        """Tạo QTableView dùng chung cấu hình."""

        table = YieldSlotTableView(
            self
        )

        table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        table.setSelectionMode(
            QAbstractItemView.NoSelection
        )

        table.setAlternatingRowColors(
            True
        )

        table.setSortingEnabled(
            False
        )

        table.verticalHeader().setVisible(
            False
        )

        table.verticalHeader().setSectionResizeMode(
            QHeaderView.Fixed
        )

        table.verticalHeader().setMinimumSectionSize(
            self.ROW_HEIGHT
        )

        table.verticalHeader().setDefaultSectionSize(
            self.ROW_HEIGHT
        )

        table.horizontalHeader().setFixedHeight(
            self.HEADER_HEIGHT
        )

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Fixed
        )
        # Cho phép đặt chiều rộng Slot chính xác 28px.
        table.horizontalHeader().setMinimumSectionSize(
            1
        )

        table.horizontalHeader().setDefaultSectionSize(
            self.SLOT_COLUMN_WIDTH
        )

        # Mỗi bảng tự scroll dọc.
        # Header của QTableView sẽ tự động đứng yên,
        # chỉ phần dữ liệu bên dưới scroll.
        table.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        table.setVerticalScrollMode(
            QAbstractItemView.ScrollPerItem
        )

        table.setSizePolicy(
            QSizePolicy.Fixed,
            QSizePolicy.Fixed,
        )

        table.setStyleSheet(
            """
            QTableView {
                gridline-color: #CBD5E1;
                border: 1px solid #94A3B8;
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                font-size: 12px;
            }

            QHeaderView::section {
                background-color: #D9EAF7;
                color: #0F172A;
                font-size: 12px;
                font-weight: bold;
                border: 1px solid #94A3B8;
                padding: 0px;
            }
            """
        )

        return table

    def _build_scrap_table_section(
            self,
    ) -> None:
        """Tạo bảng Slot by Scrapcode có 5 cột cố định."""

        self.scrap_title_label = QLabel(
            "Prime yield Slot by Scrapcode | "
            "EQP: - & chamber: -"
        )

        self.scrap_title_label.setFixedHeight(
            24
        )

        self.scrap_title_label.setStyleSheet(
            """
            font-size: 14px;
            font-weight: bold;
            color: #222222;
            """
        )

        self.scrap_status_label = QLabel(
            "Vui lòng chọn EQP, Chamber "
            "và bấm Apply Filter."
        )

        self.scrap_status_label.setStyleSheet(
            """
            color: #64748B;
            font-size: 12px;
            """
        )

        self.scrap_table_model = (
            YieldSlotScrapTableModel(self)
        )

        # Bảng trái: Slot → Yield.
        self.scrap_fixed_table = (
            self._create_table_view()
        )

        self.scrap_fixed_table.setModel(
            self.scrap_table_model
        )

        self.scrap_fixed_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.scrap_fixed_table.setFocusPolicy(
            Qt.NoFocus
        )
        self.scrap_fixed_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        # Bảng phải: chỉ các cột Scrapcode.
        self.scrap_table = (
            self._create_table_view()
        )

        self.scrap_table.setModel(
            self.scrap_table_model
        )

        self.scrap_table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        self.scrap_table.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.scrap_table.setHorizontalScrollMode(
            QAbstractItemView.ScrollPerPixel
        )

        self.scrap_table.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        self.scrap_fixed_table.verticalScrollBar().valueChanged.connect(
            self.scrap_table.verticalScrollBar().setValue
        )

        self.scrap_table.verticalScrollBar().valueChanged.connect(
            self.scrap_fixed_table.verticalScrollBar().setValue
        )

        self.scrap_table_container = QWidget()

        scrap_table_layout = QHBoxLayout(
            self.scrap_table_container
        )

        scrap_table_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        scrap_table_layout.setSpacing(0)

        self.scrap_fixed_table_container = QWidget()

        scrap_fixed_layout = QVBoxLayout(
            self.scrap_fixed_table_container
        )

        scrap_fixed_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        scrap_fixed_layout.setSpacing(0)

        scrap_fixed_layout.addWidget(
            self.scrap_fixed_table
        )

        self.scrap_fixed_bottom_spacer = QWidget()

        self.scrap_fixed_bottom_spacer.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed,
        )

        self.scrap_fixed_bottom_spacer.setStyleSheet(
            """
            QWidget {
                background-color: #FFFFFF;
                border-left: 1px solid #94A3B8;
                border-right: 1px solid #94A3B8;
                border-bottom: 1px solid #94A3B8;
                border-top: none;
            }
            """
        )

        scrap_table_layout.addWidget(
            self.scrap_fixed_table_container
        )

        scrap_table_layout.addWidget(
            self.scrap_table,
            1,
        )

    def _needs_horizontal_scrollbar(
            self,
            table: QTableView,
    ) -> bool:
        """
        Kiểm tra tổng chiều rộng các cột hiển thị
        có lớn hơn vùng viewport hiện tại hay không.
        """

        total_width = 0

        model = table.model()

        if model is None:
            return False

        for column in range(
                model.columnCount()
        ):
            if not table.isColumnHidden(
                    column
            ):
                total_width += (
                    table.columnWidth(
                        column
                    )
                )

        return (
                total_width
                > table.viewport().width()
        )

    def _configure_table_columns(
            self,
            total_columns: int,
    ) -> None:
        """
        Bảng trái chỉ hiện Date → Yield.

        Bảng phải chỉ hiện 120 cột Slot.
        """

        self.fixed_table.setUpdatesEnabled(
            False
        )

        self.slot_table.setUpdatesEnabled(
            False
        )

        try:
            for column in range(
                    total_columns
            ):
                is_fixed_column = (
                        column
                        < self.FIXED_COLUMN_COUNT
                )

                # Bảng trái:
                # chỉ hiện cột 0 → 4.
                self.fixed_table.setColumnHidden(
                    column,
                    not is_fixed_column,
                )

                # Bảng phải:
                # ẩn cột 0 → 4,
                # chỉ hiện các cột Slot.
                self.slot_table.setColumnHidden(
                    column,
                    is_fixed_column,
                )

            # Chiều rộng Date, In, Pass, Fail, Yield.
            for column, width in enumerate(
                    self.FIXED_COLUMN_WIDTHS
            ):
                self.fixed_table.setColumnWidth(
                    column,
                    width,
                )

            # Tất cả cột Slot rộng đúng 28px.
            for column in range(
                    self.FIXED_COLUMN_COUNT,
                    total_columns,
            ):
                self.slot_table.setColumnWidth(
                    column,
                    self.SLOT_COLUMN_WIDTH,
                )

            # Tổng chiều rộng chính xác của 5 cột cố định.
            fixed_table_width = (
                    sum(
                        self.FIXED_COLUMN_WIDTHS
                    )
                    + (
                            self.fixed_table.frameWidth()
                            * 2
                    )
            )

            self.fixed_table.setFixedWidth(
                fixed_table_width
            )

            # Đưa cả hai bảng về đúng vị trí đầu.
            self.fixed_table.horizontalHeader().setOffset(
                0
            )

            self.slot_table.horizontalHeader().setOffset(
                0
            )

            self.slot_table.horizontalScrollBar().setValue(
                0
            )

        finally:
            self.fixed_table.setUpdatesEnabled(
                True
            )

            self.slot_table.setUpdatesEnabled(
                True
            )

    def _configure_scrap_table_columns(
            self,
            total_columns: int,
    ) -> None:
        """
        Cố định Slot → Yield.

        Bảng bên phải chỉ hiển thị các cột Scrapcode.
        """

        self.scrap_fixed_table.setUpdatesEnabled(
            False
        )

        self.scrap_table.setUpdatesEnabled(
            False
        )

        try:
            for column in range(
                    total_columns
            ):
                is_fixed_column = (
                        column
                        < self.FIXED_COLUMN_COUNT
                )

                self.scrap_fixed_table.setColumnHidden(
                    column,
                    not is_fixed_column,
                )

                self.scrap_table.setColumnHidden(
                    column,
                    is_fixed_column,
                )

            for column, width in enumerate(
                    self.SCRAP_FIXED_COLUMN_WIDTHS
            ):
                self.scrap_fixed_table.setColumnWidth(
                    column,
                    width,
                )

            for column in range(
                    self.FIXED_COLUMN_COUNT,
                    total_columns,
            ):
                self.scrap_table.setColumnWidth(
                    column,
                    self.SCRAP_COLUMN_WIDTH,
                )

            fixed_table_width = (
                    sum(
                        self.SCRAP_FIXED_COLUMN_WIDTHS
                    )
                    + (
                            self.scrap_fixed_table.frameWidth()
                            * 2
                    )
            )

            self.scrap_fixed_table.setFixedWidth(
                fixed_table_width
            )

            self.scrap_fixed_table.horizontalHeader().setOffset(
                0
            )

            self.scrap_table.horizontalHeader().setOffset(
                0
            )

            self.scrap_table.horizontalScrollBar().setValue(
                0
            )

        finally:
            self.scrap_fixed_table.setUpdatesEnabled(
                True
            )

            self.scrap_table.setUpdatesEnabled(
                True
            )

    def _update_table_height(
            self,
            row_count: int,
    ) -> None:
        """
        Điều chỉnh chiều cao bảng Daily.

        Bảng phải bao gồm:
            header + rows + horizontal scrollbar

        Bảng trái chỉ bao gồm:
            header + rows

        Phần còn lại bên dưới bảng trái được bù bằng spacer.
        """

        header_height = (
            self.slot_table
            .horizontalHeader()
            .height()
        )

        needs_horizontal_scroll = (
            self._needs_horizontal_scrollbar(
                self.slot_table
            )
        )

        scrollbar_height = (
            self.slot_table
            .style()
            .pixelMetric(
                QStyle.PM_ScrollBarExtent
            )
            if needs_horizontal_scroll
            else 0
        )

        frame_height = (
                self.slot_table.frameWidth()
                * 2
        )

        rows_height = (
                row_count
                * self.ROW_HEIGHT
        )

        desired_height = (
                header_height
                + rows_height
                + scrollbar_height
                + frame_height
                + 2
        )

        desired_height = max(
            desired_height,
            80,
        )

        table_height = min(
            desired_height,
            self.MAX_TABLE_HEIGHT,
        )

        #
        # Bảng phải:
        # giữ toàn bộ chiều cao,
        # bao gồm scrollbar ngang.
        #
        self.slot_table.setFixedHeight(
            table_height
        )

        #
        # Bảng trái:
        # thấp hơn đúng chiều cao scrollbar.
        #
        fixed_height = max(
            table_height
            - scrollbar_height,
            1,
        )

        self.fixed_table.setFixedHeight(
            fixed_height
        )

        #
        # Spacer chiếm đúng phần scrollbar
        # mà bảng trái không có.
        #
        self.fixed_bottom_spacer.setFixedHeight(
            scrollbar_height
        )
        self.fixed_bottom_spacer.setVisible(
            needs_horizontal_scroll
        )

        self.fixed_table_container.setFixedHeight(
            table_height
        )

        self.table_container.setFixedHeight(
            table_height
        )

        content_layout = (
            self.scroll_content.layout()
        )

        self.scroll_content.setMinimumHeight(
            0
        )

        content_layout.invalidate()
        content_layout.activate()

        self.scroll_content.setMinimumHeight(
            content_layout.sizeHint().height()
        )

        self.scroll_content.updateGeometry()

    def _update_scrap_table_height(
            self,
            row_count: int,
    ) -> None:
        """
        Điều chỉnh chiều cao bảng Scrap.

        Chỉ chừa khoảng cho horizontal scrollbar
        nếu scrollbar thực sự cần xuất hiện.
        """

        header_height = (
            self.scrap_table
            .horizontalHeader()
            .height()
        )

        needs_horizontal_scroll = (
            self._needs_horizontal_scrollbar(
                self.scrap_table
            )
        )

        scrollbar_height = (
            self.scrap_table
            .style()
            .pixelMetric(
                QStyle.PM_ScrollBarExtent
            )
            if needs_horizontal_scroll
            else 0
        )

        frame_height = (
                self.scrap_table.frameWidth()
                * 2
        )

        rows_height = (
                row_count
                * self.ROW_HEIGHT
        )

        desired_height = (
                header_height
                + rows_height
                + scrollbar_height
                + frame_height
                + 2
        )

        desired_height = max(
            desired_height,
            80,
        )

        table_height = min(
            desired_height,
            self.MAX_TABLE_HEIGHT,
        )

        #
        # Bảng phải.
        #
        self.scrap_table.setFixedHeight(
            table_height
        )

        #
        # Nếu có scrollbar ngang:
        # bảng trái thấp hơn đúng chiều cao scrollbar.
        #
        # Nếu không có:
        # hai bảng bằng chiều cao nhau.
        #
        fixed_height = max(
            table_height
            - scrollbar_height,
            1,
        )

        self.scrap_fixed_table.setFixedHeight(
            fixed_height
        )

        #
        # Spacer chỉ xuất hiện khi scrollbar ngang tồn tại.
        #
        self.scrap_fixed_bottom_spacer.setFixedHeight(
            scrollbar_height
        )

        self.scrap_fixed_bottom_spacer.setVisible(
            needs_horizontal_scroll
        )

        self.scrap_fixed_table_container.setFixedHeight(
            table_height
        )

        self.scrap_table_container.setFixedHeight(
            table_height
        )

        content_layout = (
            self.scroll_content.layout()
        )

        self.scroll_content.setMinimumHeight(
            0
        )

        content_layout.invalidate()
        content_layout.activate()

        self.scroll_content.setMinimumHeight(
            content_layout.sizeHint().height()
        )

        self.scroll_content.updateGeometry()

    def load_data(
            self,
            page_result,
    ) -> None:
        """Hiển thị đồng thời hai bảng của tab Yield Slot."""

        daily_result = page_result.daily
        scrap_result = page_result.scrap

        self._set_title(
            daily_result.eqp,
            daily_result.chamber,
            daily_result.date_from,
            daily_result.date_to,
        )

        # Bảng Daily.
        self.table_model.set_result(
            daily_result
        )

        self._configure_table_columns(
            self.table_model.columnCount()
        )

        self._update_table_height(
            row_count=len(
                daily_result.rows
            )
        )

        # Bảng Slot by Scrapcode.
        self.scrap_table_model.set_result(
            scrap_result
        )

        self._configure_scrap_table_columns(
            self.scrap_table_model.columnCount()
        )

        self._update_scrap_table_height(
            row_count=len(
                scrap_result.rows
            )
        )

        self.status_label.clear()
        self.status_label.hide()

        self.scrap_status_label.clear()
        self.scrap_status_label.hide()

    def show_selection_required(
        self,
        eqp: str | None,
        chamber: int | None,
    ) -> None:
        """Không query nếu chưa chọn đủ filter."""

        self._set_title(
            eqp,
            chamber,
        )

        self.table_model.clear()
        self.scrap_table_model.clear()
        self._update_table_height(
            row_count=0
        )
        self._update_scrap_table_height(
            row_count=0
        )
        self.status_label.setText(
            "Vui lòng chọn EQP, Chamber "
            "và bấm Apply Filter."
        )

        self.status_label.show()
        self.scrap_status_label.setText(
            "Vui lòng chọn EQP, Chamber "
            "và bấm Apply Filter."
        )

        self.scrap_status_label.show()

    def set_loading(
        self,
        eqp: str,
        chamber: int,
    ) -> None:
        """Hiển thị trạng thái loading."""

        self._set_title(
            eqp,
            chamber,
        )

        self.status_label.setText(
            "Đang tải dữ liệu..."
        )

        self.status_label.show()
        self.scrap_status_label.setText(
            "Đang tải dữ liệu..."
        )

        self.scrap_status_label.show()

    def show_error(
            self,
            error_message: str,
    ) -> None:
        """Xóa dữ liệu cũ và hiển thị lỗi."""

        self.table_model.clear()
        self.scrap_table_model.clear()

        self._update_table_height(
            row_count=0
        )
        self._update_scrap_table_height(
            row_count=0
        )

        self.status_label.setText(
            "Không thể tải dữ liệu: "
            f"{error_message}"
        )

        self.status_label.show()
        self.scrap_status_label.setText(
            "Không thể tải dữ liệu: "
            f"{error_message}"
        )

        self.scrap_status_label.show()

    def invalidate_cache(self) -> None:
        """Xóa bảng sau khi dữ liệu thay đổi."""

        self.table_model.clear()
        self.scrap_table_model.clear()

        self._update_table_height(
            row_count=0
        )
        self._update_scrap_table_height(
            row_count=0
        )

        self.status_label.setText(
            "Dữ liệu đã thay đổi. "
            "Vui lòng bấm Apply Filter."
        )

        self.status_label.show()
        self.scrap_status_label.setText(
            "Dữ liệu đã thay đổi. "
            "Vui lòng bấm Apply Filter."
        )

        self.scrap_status_label.show()

    def _set_title(
            self,
            eqp: str | None,
            chamber: int | None,
            date_from: str | None = None,
            date_to: str | None = None,
    ) -> None:
        """Cập nhật tiêu đề của hai bảng."""

        eqp_text = eqp or "Chọn EQP"

        chamber_text = (
            str(chamber)
            if chamber is not None
            else "Chọn Chamber"
        )

        date_range_text = (
            f"{date_from} - {date_to}"
            if date_from and date_to
            else ""
        )

        self.title_label.setText(
            "Daily Prime Yield by Slot | "
            f"EQP: {eqp_text} "
            f"& Chamber: {chamber_text}"
        )

        self.scrap_title_label.setText(
            "Prime Yield Slot by Scrap Code "
            f"{date_range_text} | "
            f"EQP: {eqp_text} "
            f"& Chamber: {chamber_text}"
        )