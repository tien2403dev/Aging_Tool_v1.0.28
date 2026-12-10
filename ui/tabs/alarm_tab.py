# from __future__ import annotations
#
# from pathlib import Path
# from typing import Union
#
# from PyQt5.QtCore import (
#     QAbstractTableModel,
#     QModelIndex,
#     Qt,
#     QObject,
#     QRunnable,
#     QThreadPool,
#     pyqtSignal,
# )
# from PyQt5.QtGui import QColor
# from PyQt5.QtWidgets import (
#     QAbstractItemView,
#     QHeaderView,
#     QLabel,
#     QTableView,
#     QVBoxLayout,
#     QWidget,
#     QFileDialog,
#     QHBoxLayout,
#     QMessageBox,
#     QPushButton,
#     QComboBox,
#     QStyledItemDelegate,
# )
#
# from ui.slot_fail_history_dialog import (
#     SlotFailHistoryDialog,
# )
# from services.alarm_engineers import load_engineers
# from workers.alarm_update_worker import AlarmUpdateWorker
#
#
# class AlarmChoiceDelegate(QStyledItemDelegate):
#     def __init__(self, tab):
#         super().__init__(tab.table)
#         self.tab = tab
#
#     def createEditor(self, parent, option, index):
#         if self.tab.is_saving() or self.tab._alarm_loading:
#             return None
#         editor = QComboBox(parent)
#         editor.setEditable(False)
#         if index.column() == 10:
#             choices = ["Chưa tiến hành", "Đang tiến hành", "Đã tiến hành"]
#         else:
#             if self.tab._engineer_error:
#                 QMessageBox.warning(self.tab, "Engineer", self.tab._engineer_error)
#                 return None
#             choices = ["", *self.tab._engineers]
#         current = index.data(Qt.EditRole)
#         editor.addItems(choices)
#         # Tên cũ vẫn hiển thị nhưng không cho phân công mới tên đã bỏ.
#         if current not in choices:
#             editor.addItem(current)
#             editor.model().item(editor.count() - 1).setEnabled(False)
#         editor.activated.connect(lambda _i: self._commit(editor))
#         return editor
#
#     def setEditorData(self, editor, index):
#         editor.setCurrentText(index.data(Qt.EditRole))
#
#     def setModelData(self, editor, model, index):
#         model.setData(index, editor.currentText(), Qt.EditRole)
#
#     def _commit(self, editor):
#         self.commitData.emit(editor)
#         self.closeEditor.emit(editor)
#
#
# class AlarmExportSignals(QObject):
#     finished = pyqtSignal(str, str)
#
#
# class AlarmExportWorker(QRunnable):
#     """Ghi Excel ở luồng nền, không truy cập widget."""
#
#     def __init__(self, output_path, headers, rows):
#         super().__init__()
#         self.output_path = output_path
#         self.headers = headers
#         self.rows = rows
#         self.signals = AlarmExportSignals()
#
#     def run(self):
#         workbook = None
#         error_message = ""
#
#         try:
#             # Chỉ import khi người dùng xuất Excel.
#             from openpyxl import Workbook
#             from openpyxl.styles import (
#                 Alignment,
#                 Font,
#                 PatternFill,
#             )
#             from openpyxl.utils import get_column_letter
#
#             workbook = Workbook()
#             sheet = workbook.active
#             sheet.title = "List of Alarm"
#
#             sheet.append(self.headers)
#
#             for values in self.rows:
#                 sheet.append(values)
#
#                 # Giữ nguyên nội dung chuỗi, kể cả mã bắt đầu bằng "=".
#                 for cell in sheet[sheet.max_row]:
#                     if isinstance(cell.value, str):
#                         cell.data_type = "s"
#
#             header_fill = PatternFill(
#                 fill_type="solid",
#                 fgColor="E2E8F0",
#             )
#
#             for cell in sheet[1]:
#                 cell.font = Font(
#                     bold=True,
#                     color="1E293B",
#                 )
#                 cell.fill = header_fill
#                 cell.alignment = Alignment(
#                     horizontal="center",
#                     vertical="center",
#                 )
#
#             sheet.row_dimensions[1].height = 26
#
#             for row in sheet.iter_rows(min_row=2):
#                 for cell in row:
#                     cell.alignment = Alignment(
#                         vertical="center",
#                     )
#
#             # Bộ lọc bao phủ toàn bộ bảng.
#             last_column = get_column_letter(
#                 len(self.headers)
#             )
#             sheet.auto_filter.ref = (
#                 f"A1:{last_column}{sheet.max_row}"
#             )
#
#             # Cố định dòng tiêu đề khi cuộn.
#             sheet.freeze_panes = "A2"
#
#             widths = (
#                 14, 16, 12, 10, 23,
#                 23, 12, 30, 18, 65, 22, 24, 26,
#             )
#
#             for column, width in enumerate(widths, start=1):
#                 sheet.column_dimensions[
#                     get_column_letter(column)
#                 ].width = width
#
#             workbook.save(self.output_path)
#
#         except Exception as error:
#             error_message = (
#                 str(error).strip()
#                 or "Không thể xuất danh sách alarm."
#             )
#
#         finally:
#             if workbook is not None:
#                 workbook.close()
#
#         self.signals.finished.emit(
#             self.output_path,
#             error_message,
#         )
#
# class AlarmTableModel(QAbstractTableModel):
#     """Model nhẹ cho bảng Slot Fail Alarm."""
#
#     HEADERS = [
#         "DATE",
#         "EQP",
#         "CHAMBER",
#         "SLOT",
#         "START DATETIME",
#         "END DATETIME",
#         "FAIL QTY",
#         "SCRAP CODE",
#         "MODEL",
#         "LOTID",
#         "Status",
#         "Date complete",
#         "Engineer",
#     ]
#
#     edit_requested = pyqtSignal(object, str, str)
#
#     def __init__(self, parent=None):
#         super().__init__(parent)
#         self.rows = []
#         self.editing_enabled = True
#
#     def rowCount(
#         self,
#         parent=QModelIndex(),
#     ) -> int:
#         if parent.isValid():
#             return 0
#
#         return len(self.rows)
#
#     def columnCount(
#         self,
#         parent=QModelIndex(),
#     ) -> int:
#         if parent.isValid():
#             return 0
#
#         return len(self.HEADERS)
#
#     def data(
#         self,
#         index,
#         role=Qt.DisplayRole,
#     ):
#         if not index.isValid():
#             return None
#
#         row = self.rows[index.row()]
#
#         if role == Qt.TextAlignmentRole:
#             return int(Qt.AlignCenter)
#
#         if (
#             role == Qt.BackgroundRole
#             and row.fail_qty >= 3
#         ):
#             return QColor("#FEF2F2")
#
#         if role not in (Qt.DisplayRole, Qt.EditRole):
#             return None
#
#         values = (
#             row.alarm_date,
#             row.eqp,
#             row.chamber,
#             row.slot,
#             row.start_datetime,
#             row.end_datetime,
#             row.fail_qty,
#             row.scrap_codes,
#             row.models,
#             row.lotids,
#             row.status,
#             row.date_complete,
#             row.engineer,
#         )
#
#         return values[index.column()]
#
#     def flags(self, index):
#         flags = super().flags(index)
#         if index.isValid() and index.column() in (10, 12) and self.editing_enabled:
#             flags |= Qt.ItemIsEditable
#         return flags
#
#     def setData(self, index, value, role=Qt.EditRole):
#         if (role != Qt.EditRole or not index.isValid()
#                 or index.column() not in (10, 12) or not self.editing_enabled):
#             return False
#         row = self.rows[index.row()]
#         field = "status" if index.column() == 10 else "engineer"
#         if value == getattr(row, field):
#             return False
#         self.edit_requested.emit(row, field, value)
#         # Chỉ thay giá trị hiển thị khi worker đã commit thành công.
#         return True
#
#     def update_row(self, latest):
#         key = (latest.alarm_date, latest.eqp, latest.chamber, latest.slot)
#         for i, row in enumerate(self.rows):
#             if (row.alarm_date, row.eqp, row.chamber, row.slot) == key:
#                 self.rows[i] = latest
#                 self.dataChanged.emit(self.index(i, 0), self.index(i, 12))
#                 break
#
#     def headerData(
#         self,
#         section,
#         orientation,
#         role=Qt.DisplayRole,
#     ):
#         if (
#             role == Qt.DisplayRole
#             and orientation == Qt.Horizontal
#         ):
#             return self.HEADERS[section]
#
#         if role == Qt.TextAlignmentRole:
#             return int(Qt.AlignCenter)
#
#         return None
#
#     def set_rows(self, rows) -> None:
#         self.beginResetModel()
#         self.rows = list(rows)
#         self.endResetModel()
#
#     def clear(self) -> None:
#         self.set_rows([])
#
#     def row_at(
#         self,
#         row_index: int,
#     ):
#         if 0 <= row_index < len(self.rows):
#             return self.rows[row_index]
#
#         return None
#
#
# class AlarmTab(QWidget):
#     """Hiển thị Slot Fail Alarm theo From và To."""
#
#     def __init__(
#         self,
#         database_path: Union[str, Path],
#         parent=None,
#     ):
#         super().__init__(parent)
#
#         self.database_path = Path(
#             database_path
#         )
#
#         # self._history_dialog = None
#         #
#         # self._build_ui()
#         self._history_dialog = None
#
#         # Khoảng ngày tương ứng với dữ liệu đã tải vào bảng.
#         self._export_date_from = ""
#         self._export_date_to = ""
#
#         self._alarm_loading = False
#         self._exporting = False
#         self._export_worker = None
#
#         self._save_worker = None
#         self._engineers = []
#         self._engineer_error = ""
#         self._build_ui()
#
#     def _build_ui(self) -> None:
#         """Tạo tiêu đề và bảng Alarm."""
#
#         layout = QVBoxLayout(self)
#
#         layout.setContentsMargins(
#             10,
#             10,
#             10,
#             10,
#         )
#
#         layout.setSpacing(10)
#
#         self.title_label = QLabel(
#             "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model"
#             #"Slot Fail Alarm"
#         )
#
#         self.title_label.setStyleSheet(
#             """
#             QLabel {
#                 color: #1E293B;
#                 font-size: 14px;
#                 font-weight: 600;
#             }
#             """
#         )
#
#         self.status_label = QLabel(
#             "Chọn From, To và bấm Apply Filter."
#         )
#
#         self.status_label.setStyleSheet(
#             """
#             QLabel {
#                 color: #64748B;
#                 font-size: 12px;
#             }
#             """
#         )
#
#         self.table_model = AlarmTableModel(
#             self
#         )
#
#         self.table = QTableView(self)
#
#         self.table.setModel(
#             self.table_model
#         )
#
#         self.table.setAlternatingRowColors(
#             True
#         )
#
#         self.table.setSelectionBehavior(
#             QAbstractItemView.SelectRows
#         )
#
#         self.table.setSelectionMode(
#             QAbstractItemView.SingleSelection
#         )
#
#         self.table.setEditTriggers(
#             QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
#         )
#
#         self.table.setSortingEnabled(False)
#
#         self.table.verticalHeader().setVisible(
#             False
#         )
#
#         self.table.verticalHeader().setDefaultSectionSize(
#             28
#         )
#
#         self.table.horizontalHeader().setFixedHeight(
#             32
#         )
#
#         self.table.horizontalHeader().setSectionResizeMode(
#             QHeaderView.Fixed
#         )
#
#         widths = (
#             92,
#             95,
#             80,
#             60,
#             155,
#             155,
#             80,
#             180,
#             150,
#             240,
#             155,
#             175,
#             180,
#         )
#
#         for column, width in enumerate(widths):
#             self.table.setColumnWidth(
#                 column,
#                 width,
#             )
#
#         self.table.setStyleSheet(
#             """
#             QTableView {
#                 gridline-color: #CBD5E1;
#                 border: 1px solid #94A3B8;
#                 background-color: #FFFFFF;
#                 alternate-background-color: #F8FAFC;
#                 font-size: 12px;
#             }
#
#             QTableView::item:selected {
#                 color: #0F172A;
#                 background-color: #BFDBFE;
#             }
#
#             QHeaderView::section {
#                 color: #1E293B;
#                 background-color: #E2E8F0;
#                 border: none;
#                 border-right: 1px solid #CBD5E1;
#                 border-bottom: 1px solid #94A3B8;
#                 font-weight: 600;
#             }
#             """
#         )
#
#         self.table.setItemDelegateForColumn(10, AlarmChoiceDelegate(self))
#         self.table.setItemDelegateForColumn(12, AlarmChoiceDelegate(self))
#         self.table_model.edit_requested.connect(self._save_tracking)
#
#         # Click một dòng sẽ mở lịch sử.
#         self.table.clicked.connect(
#             self._open_slot_fail_history
#         )
#
#         layout.addWidget(
#             self.title_label
#         )
#
#         # layout.addWidget(
#         #     self.status_label
#         # )
#         status_layout = QHBoxLayout()
#         status_layout.setContentsMargins(0, 0, 0, 0)
#         status_layout.setSpacing(10)
#
#         status_layout.addWidget(self.status_label)
#         status_layout.addStretch(1)
#
#         self.export_button = QPushButton(
#             "Export Excel",
#             self,
#         )
#         self.export_button.setMinimumWidth(130)
#         self.export_button.setMinimumHeight(30)
#         self.export_button.setStyleSheet(
#             """
#             QPushButton {
#                 background-color: #1976D2;
#                 color: white;
#                 border: none;
#                 border-radius: 4px;
#                 padding: 6px 14px;
#                 font-weight: 600;
#             }
#
#             QPushButton:hover {
#                 background-color: #1565C0;
#             }
#
#             QPushButton:pressed {
#                 background-color: #0D47A1;
#             }
#
#             QPushButton:disabled {
#                 background-color: #90CAF9;
#                 color: #E3F2FD;
#             }
#             """
#         )
#
#         self.export_button.setEnabled(False)
#
#         self.export_button.clicked.connect(
#             self._export_alarm_excel
#         )
#
#         status_layout.addWidget(self.export_button)
#
#         layout.addLayout(status_layout)
#
#         layout.addWidget(
#             self.table,
#             1,
#         )
#
#     def set_loading(
#         self,
#         date_from: str,
#         date_to: str,
#     ) -> None:
#         """Hiển thị trạng thái loading."""
#         self._alarm_loading = True
#         self.table_model.editing_enabled = False
#         self.export_button.setEnabled(False)
#         self.title_label.setText(
#             "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model | "
#             f"{date_from} - {date_to}"
#         )
#
#         self.status_label.setText(
#             "Đang tải dữ liệu Alarm..."
#         )
#
#     def load_data(
#         self,
#         result,
#     ) -> None:
#         """Đổ dữ liệu vào bảng."""
#
#         self.title_label.setText(
#             "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model | "
#             f"{result.date_from} - "
#             f"{result.date_to}"
#         )
#
#         try:
#             self._engineers = load_engineers(self.database_path)
#             self._engineer_error = ""
#         except ValueError as error:
#             self._engineers = []
#             self._engineer_error = str(error)
#             QMessageBox.warning(self, "Cấu hình Engineer", self._engineer_error)
#         self.table_model.set_rows(result.rows)
#         self.table_model.editing_enabled = not self.is_saving()
#         self._export_date_from = str(result.date_from)
#         self._export_date_to = str(result.date_to)
#         self._alarm_loading = False
#
#         self.export_button.setEnabled(
#             self.table_model.rowCount() > 0
#             and not self._exporting
#         )
#
#         if result.rows:
#             self.status_label.setText(
#                 "Tổng số alarm: "
#                 f"{len(result.rows):,}"
#             )
#         else:
#             self.status_label.setText(
#                 "Không có Slot Fail Alarm "
#                 "trong khoảng đã chọn."
#             )
#
#     def show_error(
#         self,
#         error_message: str,
#     ) -> None:
#         """Xóa bảng và hiển thị lỗi."""
#
#         self.table_model.clear()
#         self._alarm_loading = False
#         self._export_date_from = ""
#         self._export_date_to = ""
#         self.export_button.setEnabled(False)
#
#         self.status_label.setText(
#             "Không thể tải dữ liệu Alarm: "
#             f"{error_message}"
#         )
#
#     def invalidate_cache(self) -> None:
#         """Xóa bảng sau khi PRIME/Tier thay đổi."""
#
#         self.table_model.clear()
#         self._alarm_loading = False
#         self._export_date_from = ""
#         self._export_date_to = ""
#         self.export_button.setEnabled(False)
#
#         self.status_label.setText(
#             "Dữ liệu đã thay đổi. "
#             "Vui lòng bấm Apply Filter."
#         )
#
#     def _open_slot_fail_history(
#         self,
#         index: QModelIndex,
#     ) -> None:
#         """Mở toàn bộ lịch sử FAIL của slot."""
#
#         if index.column() in (10, 12):
#             if not self.is_saving() and not self._alarm_loading:
#                 self.table.edit(index)
#             return
#         if index.column() == 11:
#             return
#
#         alarm_row = self.table_model.row_at(
#             index.row()
#         )
#
#         if alarm_row is None:
#             return
#
#         self._history_dialog = (
#             SlotFailHistoryDialog(
#                 database_path=self.database_path,
#                 eqp=alarm_row.eqp,
#                 chamber=alarm_row.chamber,
#                 slot=alarm_row.slot,
#                 parent=self,
#             )
#         )
#
#         self._history_dialog.exec_()
#
#         self._history_dialog.deleteLater()
#         self._history_dialog = None
#
#     def is_saving(self):
#         return self._save_worker is not None
#
#     def _save_tracking(self, expected, field, value):
#         if self.is_saving() or self._alarm_loading:
#             return
#         self.table_model.editing_enabled = False
#         self._save_worker = AlarmUpdateWorker(
#             self.database_path, expected, field, value
#         )
#         self._save_worker.signals.finished.connect(self._on_tracking_saved)
#         self.status_label.setText("Đang lưu thay đổi Alarm...")
#         QThreadPool.globalInstance().start(self._save_worker)
#
#     def _on_tracking_saved(self, latest, conflict, error):
#         self._save_worker = None
#         self.table_model.editing_enabled = not self._alarm_loading
#         if latest is not None:
#             self.table_model.update_row(latest)
#         if error:
#             self.status_label.setText("Chưa lưu thay đổi Alarm.")
#             QMessageBox.warning(self, "Không thể lưu Alarm", error)
#         elif conflict:
#             self.status_label.setText("Đã tải trạng thái mới nhất của Alarm.")
#             QMessageBox.warning(
#                 self, "Alarm đã thay đổi",
#                 "Alarm này vừa được người dùng khác cập nhật. "
#                 "Đã tải lại dữ liệu mới nhất của dòng alarm này.",
#             )
#         else:
#             self.status_label.setText("Đã lưu thay đổi Alarm.")
#
#     def _export_alarm_excel(self) -> None:
#         if self._exporting or self._alarm_loading:
#             return
#
#         model = self.table.model()
#
#         if model is None or model.rowCount() == 0:
#             QMessageBox.information(
#                 self,
#                 "Export Excel",
#                 "Không có alarm để xuất.",
#             )
#             return
#
#         default_name = (
#             f"List of Alarm from {self._export_date_from}"
#             f" - {self._export_date_to}.xlsx"
#         )
#
#         # Chụp dữ liệu đang hiển thị trước khi mở hộp thoại.
#         # Dữ liệu export không thay đổi nếu bảng được tải lại.
#         headers = [
#             str(
#                 model.headerData(
#                     column,
#                     Qt.Horizontal,
#                     Qt.DisplayRole,
#                 )
#                 or ""
#             )
#             for column in range(model.columnCount())
#         ]
#
#         rows = [
#             [
#                 model.data(
#                     model.index(row, column),
#                     Qt.DisplayRole,
#                 )
#                 for column in range(model.columnCount())
#             ]
#             for row in range(model.rowCount())
#         ]
#
#         output_path, _ = QFileDialog.getSaveFileName(
#             self,
#             "Export danh sách Alarm",
#             default_name,
#             "Excel Workbook (*.xlsx)",
#         )
#
#         if not output_path:
#             return
#
#         if not output_path.lower().endswith(".xlsx"):
#             output_path += ".xlsx"
#
#             # Xác nhận nếu đường dẫn sau khi thêm đuôi đã tồn tại.
#             if Path(output_path).exists():
#                 answer = QMessageBox.question(
#                     self,
#                     "Export Excel",
#                     "File đã tồn tại. Bạn có muốn ghi đè không?",
#                     QMessageBox.Yes | QMessageBox.No,
#                     QMessageBox.No,
#                 )
#                 if answer != QMessageBox.Yes:
#                     return
#
#         self._exporting = True
#         self.export_button.setEnabled(False)
#         self.export_button.setText("Exporting...")
#
#         self._export_worker = AlarmExportWorker(
#             output_path=output_path,
#             headers=headers,
#             rows=rows,
#         )
#
#         self._export_worker.signals.finished.connect(
#             self._on_alarm_export_finished
#         )
#
#         QThreadPool.globalInstance().start(
#             self._export_worker
#         )
#
#     def _on_alarm_export_finished(
#         self,
#         output_path: str,
#         error_message: str,
#     ) -> None:
#         self._exporting = False
#         self._export_worker = None
#
#         self.export_button.setText("Export Excel")
#         self.export_button.setEnabled(
#             not self._alarm_loading
#             and self.table_model.rowCount() > 0
#         )
#
#         if error_message:
#             QMessageBox.warning(
#                 self,
#                 "Export Excel",
#                 "Xuất Excel thất bại:\n"
#                 f"{error_message}",
#             )
#             return
#
#         QMessageBox.information(
#             self,
#             "Export Excel",
#             "Đã xuất danh sách alarm:\n"
#             f"{output_path}",
#         )

from __future__ import annotations

from pathlib import Path
import re
from typing import Union

from PyQt5.QtCore import (
    QAbstractTableModel,
    QModelIndex,
    QPoint,
    Qt,
    QObject,
    QRunnable,
    QSortFilterProxyModel,
    QThreadPool,
    pyqtSignal,
)
from PyQt5.QtGui import QColor, QPen, QPolygon
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QHeaderView,
    QLabel,
    QTableView,
    QVBoxLayout,
    QWidget,
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QComboBox,
    QLineEdit,
    QStyledItemDelegate,
)

from ui.slot_fail_history_dialog import (
    SlotFailHistoryDialog,
)
from ui.filter_value_dialog import (
    FilterValueDialog,
)
from workers.alarm_update_worker import AlarmUpdateWorker


class AlarmChoiceDelegate(QStyledItemDelegate):
    def __init__(self, tab):
        super().__init__(tab.table)
        self.tab = tab

    def createEditor(self, parent, option, index):
        if self.tab.is_saving() or self.tab._alarm_loading:
            return None

        if index.column() == 10:
            editor = QComboBox(parent)
            editor.setEditable(False)
            choices = ["Chưa tiến hành", "Đang tiến hành", "Đã hoàn thành"]
            current = index.data(Qt.EditRole)
            editor.addItems(choices)
            if current not in choices:
                editor.addItem(current)
                editor.model().item(editor.count() - 1).setEnabled(False)
            editor.activated.connect(lambda _i: self._commit(editor))
            return editor

        return QLineEdit(parent)

    def setEditorData(self, editor, index):
        value = index.data(Qt.EditRole) or ""
        if isinstance(editor, QComboBox):
            editor.setCurrentText(value)
        else:
            editor.setText(value)
            editor.selectAll()

    def setModelData(self, editor, model, index):
        if isinstance(editor, QComboBox):
            value = editor.currentText()
        else:
            value = editor.text().strip()
        model.setData(index, value, Qt.EditRole)

    def _commit(self, editor):
        self.commitData.emit(editor)
        self.closeEditor.emit(editor)


class AlarmExportSignals(QObject):
    finished = pyqtSignal(str, str)


class AlarmExportWorker(QRunnable):
    """Ghi Excel ở luồng nền, không truy cập widget."""

    def __init__(self, output_path, headers, rows):
        super().__init__()
        self.output_path = output_path
        self.headers = headers
        self.rows = rows
        self.signals = AlarmExportSignals()

    def run(self):
        workbook = None
        error_message = ""

        try:
            # Chỉ import khi người dùng xuất Excel.
            from openpyxl import Workbook
            from openpyxl.styles import (
                Alignment,
                Font,
                PatternFill,
            )
            from openpyxl.utils import get_column_letter

            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "List of Alarm"

            sheet.append(self.headers)

            for values in self.rows:
                sheet.append(values)

                # Giữ nguyên nội dung chuỗi, kể cả mã bắt đầu bằng "=".
                for cell in sheet[sheet.max_row]:
                    if isinstance(cell.value, str):
                        cell.data_type = "s"

            header_fill = PatternFill(
                fill_type="solid",
                fgColor="E2E8F0",
            )

            for cell in sheet[1]:
                cell.font = Font(
                    bold=True,
                    color="1E293B",
                )
                cell.fill = header_fill
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center",
                )

            sheet.row_dimensions[1].height = 26

            for row in sheet.iter_rows(min_row=2):
                for cell in row:
                    cell.alignment = Alignment(
                        vertical="center",
                    )

            # Bộ lọc bao phủ toàn bộ bảng.
            last_column = get_column_letter(
                len(self.headers)
            )
            sheet.auto_filter.ref = (
                f"A1:{last_column}{sheet.max_row}"
            )

            # Cố định dòng tiêu đề khi cuộn.
            sheet.freeze_panes = "A2"

            widths = (
                14, 16, 12, 10, 23,
                23, 12, 30, 18, 65, 22, 24, 26,
            )

            for column, width in enumerate(widths, start=1):
                sheet.column_dimensions[
                    get_column_letter(column)
                ].width = width

            workbook.save(self.output_path)

        except Exception as error:
            error_message = (
                str(error).strip()
                or "Không thể xuất danh sách alarm."
            )

        finally:
            if workbook is not None:
                workbook.close()

        self.signals.finished.emit(
            self.output_path,
            error_message,
        )

class AlarmTableModel(QAbstractTableModel):
    """Model nhẹ cho bảng Slot Fail Alarm."""

    HEADERS = [
        "DATE",
        "EQP",
        "CHAMBER",
        "SLOT",
        "START DATETIME",
        "END DATETIME",
        "FAIL QTY",
        "SCRAP CODE",
        "MODEL",
        "LOTID",
        "Status",
        "Date complete",
        "Engineer",
    ]

    edit_requested = pyqtSignal(object, str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows = []
        self.editing_enabled = True

    def rowCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        if parent.isValid():
            return 0

        return len(self.rows)

    def columnCount(
        self,
        parent=QModelIndex(),
    ) -> int:
        if parent.isValid():
            return 0

        return len(self.HEADERS)

    def data(
        self,
        index,
        role=Qt.DisplayRole,
    ):
        if not index.isValid():
            return None

        row = self.rows[index.row()]

        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)

        if role == Qt.BackgroundRole:
            if index.column() == 10:
                status_colors = {
                    "Chưa tiến hành": "#FCA5A5",
                    "Đang tiến hành": "#FDE68A",
                    "Đã hoàn thành": "#BBF7D0",
                }
                color = status_colors.get(row.status)
                if color:
                    return QColor(color)

            if row.fail_qty >= 3:
                return QColor("#FEF2F2")

        if role not in (Qt.DisplayRole, Qt.EditRole):
            return None

        values = (
            row.alarm_date,
            row.eqp,
            row.chamber,
            row.slot,
            row.start_datetime,
            row.end_datetime,
            row.fail_qty,
            row.scrap_codes,
            row.models,
            row.lotids,
            row.status,
            row.date_complete,
            row.engineer,
        )

        return values[index.column()]

    def flags(self, index):
        flags = super().flags(index)
        if index.isValid() and index.column() in (10, 12) and self.editing_enabled:
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.EditRole):
        if (role != Qt.EditRole or not index.isValid()
                or index.column() not in (10, 12) or not self.editing_enabled):
            return False
        row = self.rows[index.row()]
        field = "status" if index.column() == 10 else "engineer"
        if value == getattr(row, field):
            return False
        self.edit_requested.emit(row, field, value)
        # Chỉ thay giá trị hiển thị khi worker đã commit thành công.
        return True

    def update_row(self, latest):
        key = (latest.alarm_date, latest.eqp, latest.chamber, latest.slot)
        for i, row in enumerate(self.rows):
            if (row.alarm_date, row.eqp, row.chamber, row.slot) == key:
                self.rows[i] = latest
                self.dataChanged.emit(self.index(i, 0), self.index(i, 12))
                break

    def headerData(
        self,
        section,
        orientation,
        role=Qt.DisplayRole,
    ):
        if (
            role == Qt.DisplayRole
            and orientation == Qt.Horizontal
        ):
            return self.HEADERS[section]

        if role == Qt.TextAlignmentRole:
            return int(Qt.AlignCenter)

        return None

    def set_rows(self, rows) -> None:
        self.beginResetModel()
        self.rows = list(rows)
        self.endResetModel()

    def clear(self) -> None:
        self.set_rows([])

    def row_at(
        self,
        row_index: int,
    ):
        if 0 <= row_index < len(self.rows):
            return self.rows[row_index]

        return None


class AlarmFilterProxyModel(QSortFilterProxyModel):
    """Lọc độc lập nhiều cột trên dữ liệu Alarm đang hiển thị."""

    filter_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._column_filters: dict[int, set[str]] = {}
        # Dòng tự ẩn/hiện lại nếu Status hoặc Engineer vừa được cập nhật.
        self.setDynamicSortFilter(True)

    @staticmethod
    def normalized_value(value) -> str:
        """Chuẩn hóa giá trị để so sánh và hiển thị trong dialog."""
        return "" if value is None else str(value)

    @staticmethod
    def natural_sort_key(value: str):
        """Sắp xếp SLOT, ngày, mã... theo thứ tự tự nhiên."""
        parts = re.split(r"(\d+)", value.casefold())
        return tuple(
            (0, int(part)) if part.isdigit() else (1, part)
            for part in parts
        )

    def filterAcceptsRow(self, source_row, source_parent):
        return self._row_matches_filters(
            source_row,
            source_parent,
        )

    def _row_matches_filters(
            self,
            source_row: int,
            source_parent=QModelIndex(),
            ignored_column: int | None = None,
    ) -> bool:
        """Kiểm tra một dòng theo các filter, trừ cột được bỏ qua."""

        source_model = self.sourceModel()

        if source_model is None:
            return False

        for column, selected_values in self._column_filters.items():
            if column == ignored_column:
                continue

            value = source_model.data(
                source_model.index(
                    source_row,
                    column,
                    source_parent,
                ),
                Qt.DisplayRole,
            )

            if self.normalized_value(value) not in selected_values:
                return False

        return True

    def values_for_column(self, column: int) -> list[str]:
        """
        Lấy giá trị của cột sau khi áp dụng
        bộ lọc của tất cả các cột khác.
        """

        source_model = self.sourceModel()

        if source_model is None:
            return []

        values = {
            self.normalized_value(
                source_model.data(
                    source_model.index(row, column),
                    Qt.DisplayRole,
                )
            )
            for row in range(source_model.rowCount())
            if self._row_matches_filters(
                row,
                ignored_column=column,
            )
        }

        return sorted(
            values,
            key=self.natural_sort_key,
        )

    def selected_values_for_column(self, column: int) -> set[str]:
        all_values = set(self.values_for_column(column))
        return set(self._column_filters.get(column, all_values))

    def set_column_filter(
        self,
        column: int,
        selected_values: set[str],
    ) -> None:
        all_values = set(self.values_for_column(column))
        selected_values = set(selected_values)

        if selected_values == all_values:
            self._column_filters.pop(column, None)
        else:
            self._column_filters[column] = selected_values

        self.invalidateFilter()
        self.headerDataChanged.emit(Qt.Horizontal, column, column)
        self.filter_changed.emit()

    def clear_filters(self) -> None:
        if not self._column_filters:
            return

        changed_columns = list(self._column_filters)
        self._column_filters.clear()
        self.invalidateFilter()

        for column in changed_columns:
            self.headerDataChanged.emit(Qt.Horizontal, column, column)

        self.filter_changed.emit()

    def has_active_filters(self) -> bool:
        return bool(self._column_filters)

    def is_column_filtered(self, column: int) -> bool:
        return column in self._column_filters

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        value = super().headerData(section, orientation, role)

        if orientation == Qt.Horizontal and role == Qt.ToolTipRole:
            if section in self._column_filters:
                return "Đang lọc cột này. Bấm để thay đổi bộ lọc."
            return "Bấm để lọc cột này."

        return value


class AlarmFilterHeader(QHeaderView):
    """Header có mũi tên thường và biểu tượng phễu khi đang lọc."""

    def paintSection(self, painter, rect, logical_index):
        if not rect.isValid():
            return

        model = self.model()
        is_filtered = (
            isinstance(model, AlarmFilterProxyModel)
            and model.is_column_filtered(logical_index)
        )

        painter.save()

        background = QColor(
            "#DBEAFE" if is_filtered else "#E2E8F0"
        )
        foreground = QColor(
            "#0D47A1" if is_filtered else "#1E293B"
        )

        painter.fillRect(rect, background)
        painter.setPen(QPen(QColor("#CBD5E1"), 1))
        painter.drawLine(rect.topRight(), rect.bottomRight())
        painter.drawLine(rect.bottomLeft(), rect.bottomRight())

        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(foreground)

        header_text = model.headerData(
            logical_index,
            Qt.Horizontal,
            Qt.DisplayRole,
        )
        text_rect = rect.adjusted(4, 0, -20, 0)
        painter.drawText(
            text_rect,
            int(Qt.AlignCenter | Qt.AlignVCenter | Qt.TextSingleLine),
            str(header_text or ""),
        )

        icon_x = rect.right() - 10
        icon_y = rect.center().y()
        painter.setPen(Qt.NoPen)

        if is_filtered:
            painter.setBrush(QColor("#1565C0"))
            funnel = QPolygon([
                QPoint(icon_x - 6, icon_y - 5),
                QPoint(icon_x + 6, icon_y - 5),
                QPoint(icon_x + 2, icon_y),
                QPoint(icon_x + 2, icon_y + 5),
                QPoint(icon_x - 2, icon_y + 3),
                QPoint(icon_x - 2, icon_y),
            ])
            painter.drawPolygon(funnel)
            painter.fillRect(
                rect.left(),
                rect.bottom() - 2,
                rect.width(),
                3,
                QColor("#1976D2"),
            )
        else:
            painter.setBrush(QColor("#334155"))
            arrow = QPolygon([
                QPoint(icon_x - 5, icon_y - 3),
                QPoint(icon_x + 5, icon_y - 3),
                QPoint(icon_x, icon_y + 3),
            ])
            painter.drawPolygon(arrow)

        painter.restore()


class AlarmTab(QWidget):
    """Hiển thị Slot Fail Alarm theo From và To."""

    def __init__(
        self,
        database_path: Union[str, Path],
        parent=None,
    ):
        super().__init__(parent)

        self.database_path = Path(
            database_path
        )

        # self._history_dialog = None
        #
        # self._build_ui()
        self._history_dialog = None

        # Khoảng ngày tương ứng với dữ liệu đã tải vào bảng.
        self._export_date_from = ""
        self._export_date_to = ""

        self._alarm_loading = False
        self._exporting = False
        self._export_worker = None

        self._save_worker = None
        self._build_ui()

    def _build_ui(self) -> None:
        """Tạo tiêu đề và bảng Alarm."""

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            10,
            10,
            10,
            10,
        )

        layout.setSpacing(10)

        self.title_label = QLabel(
            "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model"
            #"Slot Fail Alarm"
        )

        self.title_label.setStyleSheet(
            """
            QLabel {
                color: #1E293B;
                font-size: 14px;
                font-weight: 600;
            }
            """
        )

        self.status_label = QLabel(
            "Chọn From, To và bấm Apply Filter."
        )

        self.status_label.setStyleSheet(
            """
            QLabel {
                color: #64748B;
                font-size: 12px;
            }
            """
        )

        self.table_model = AlarmTableModel(
            self
        )

        self.filter_model = AlarmFilterProxyModel(
            self
        )

        self.filter_model.setSourceModel(
            self.table_model
        )

        self.table = QTableView(self)

        self.filter_header = AlarmFilterHeader(
            Qt.Horizontal,
            self.table,
        )
        self.table.setHorizontalHeader(
            self.filter_header
        )

        self.table.setModel(
            self.filter_model
        )

        self.table.setAlternatingRowColors(
            True
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )

        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )

        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
        )

        self.table.setSortingEnabled(False)

        self.table.verticalHeader().setVisible(
            False
        )

        self.table.verticalHeader().setDefaultSectionSize(
            28
        )

        header = self.table.horizontalHeader()

        header.setFixedHeight(
            32
        )

        header.setSectionResizeMode(
            QHeaderView.Fixed
        )

        header.setSectionsClickable(True)
        header.setHighlightSections(False)
        header.sectionClicked.connect(
            self._open_column_filter
        )

        self.filter_model.filter_changed.connect(
            self._on_column_filter_changed
        )
        self.filter_model.filter_changed.connect(
            header.viewport().update
        )

        widths = (
            92,
            95,
            80,
            60,
            155,
            155,
            80,
            180,
            150,
            240,
            155,
            175,
            180,
        )

        for column, width in enumerate(widths):
            self.table.setColumnWidth(
                column,
                width,
            )

        self.table.setStyleSheet(
            """
            QTableView {
                gridline-color: #CBD5E1;
                border: 1px solid #94A3B8;
                background-color: #FFFFFF;
                alternate-background-color: #F8FAFC;
                font-size: 12px;
            }

            QTableView::item:selected {
                color: #0F172A;
                background-color: #BFDBFE;
            }

            QHeaderView::section {
                color: #1E293B;
                background-color: #E2E8F0;
                border: none;
                border-right: 1px solid #CBD5E1;
                border-bottom: 1px solid #94A3B8;
                font-weight: 600;
            }
            """
        )

        self.table.setItemDelegateForColumn(10, AlarmChoiceDelegate(self))
        self.table.setItemDelegateForColumn(12, AlarmChoiceDelegate(self))
        self.table_model.edit_requested.connect(self._save_tracking)

        # Click một dòng sẽ mở lịch sử.
        self.table.clicked.connect(
            self._open_slot_fail_history
        )

        layout.addWidget(
            self.title_label
        )

        # layout.addWidget(
        #     self.status_label
        # )
        status_layout = QHBoxLayout()
        status_layout.setContentsMargins(0, 0, 0, 0)
        status_layout.setSpacing(10)

        status_layout.addWidget(self.status_label)
        status_layout.addStretch(1)

        self.export_button = QPushButton(
            "Export Excel",
            self,
        )
        self.export_button.setMinimumWidth(130)
        self.export_button.setMinimumHeight(30)
        self.export_button.setStyleSheet(
            """
            QPushButton {
                background-color: #1976D2;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 14px;
                font-weight: 600;
            }

            QPushButton:hover {
                background-color: #1565C0;
            }

            QPushButton:pressed {
                background-color: #0D47A1;
            }

            QPushButton:disabled {
                background-color: #90CAF9;
                color: #E3F2FD;
            }
            """
        )

        self.export_button.setEnabled(False)

        self.export_button.clicked.connect(
            self._export_alarm_excel
        )

        status_layout.addWidget(self.export_button)

        layout.addLayout(status_layout)

        layout.addWidget(
            self.table,
            1,
        )

    def set_loading(
        self,
        date_from: str,
        date_to: str,
    ) -> None:
        """Hiển thị trạng thái loading."""
        self._alarm_loading = True
        self.table_model.editing_enabled = False
        self.export_button.setEnabled(False)
        self.title_label.setText(
            "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model | "
            f"{date_from} - {date_to}"
        )

        self.status_label.setText(
            "Đang tải dữ liệu Alarm..."
        )

    def load_data(
        self,
        result,
    ) -> None:
        """Đổ dữ liệu vào bảng."""

        self.title_label.setText(
            "Danh sách slot fail từ 2 lần trong 1 ngày/ fail từ 2 lần liên tiếp trong nhiều ngày theo cùng Model | "
            f"{result.date_from} - "
            f"{result.date_to}"
        )

        self.filter_model.clear_filters()
        self.table_model.set_rows(result.rows)
        self.table_model.editing_enabled = not self.is_saving()
        self._export_date_from = str(result.date_from)
        self._export_date_to = str(result.date_to)
        self._alarm_loading = False

        self.export_button.setEnabled(
            self.filter_model.rowCount() > 0
            and not self._exporting
        )

        if result.rows:
            self.status_label.setText(
                "Tổng số alarm: "
                f"{len(result.rows):,}"
            )
        else:
            self.status_label.setText(
                "Không có Slot Fail Alarm "
                "trong khoảng đã chọn."
            )

    def show_error(
        self,
        error_message: str,
    ) -> None:
        """Xóa bảng và hiển thị lỗi."""

        self.filter_model.clear_filters()
        self.table_model.clear()
        self._alarm_loading = False
        self._export_date_from = ""
        self._export_date_to = ""
        self.export_button.setEnabled(False)

        self.status_label.setText(
            "Không thể tải dữ liệu Alarm: "
            f"{error_message}"
        )

    def invalidate_cache(self) -> None:
        """Xóa bảng sau khi PRIME/Tier thay đổi."""

        self.filter_model.clear_filters()
        self.table_model.clear()
        self._alarm_loading = False
        self._export_date_from = ""
        self._export_date_to = ""
        self.export_button.setEnabled(False)

        self.status_label.setText(
            "Dữ liệu đã thay đổi. "
            "Vui lòng bấm Apply Filter."
        )

    def _open_slot_fail_history(
        self,
        index: QModelIndex,
    ) -> None:
        """Mở toàn bộ lịch sử FAIL của slot."""

        if index.column() in (10, 12):
            if not self.is_saving() and not self._alarm_loading:
                self.table.edit(index)
            return
        if index.column() == 11:
            return

        source_index = self.filter_model.mapToSource(index)

        alarm_row = self.table_model.row_at(source_index.row())

        if alarm_row is None:
            return

        self._history_dialog = (
            SlotFailHistoryDialog(
                database_path=self.database_path,
                eqp=alarm_row.eqp,
                chamber=alarm_row.chamber,
                slot=alarm_row.slot,
                parent=self,
            )
        )

        self._history_dialog.exec_()

        self._history_dialog.deleteLater()
        self._history_dialog = None

    def is_saving(self):
        return self._save_worker is not None

    def _open_column_filter(self, column: int) -> None:
        """Mở dialog lọc khi bấm mũi tên trên tiêu đề cột."""
        if self._alarm_loading or self.is_saving():
            return

        raw_values = self.filter_model.values_for_column(column)

        if not raw_values:
            return

        blank_label = "(Trống)"
        display_by_raw = {
            value: blank_label if value == "" else value
            for value in raw_values
        }
        raw_by_display = {
            display: raw
            for raw, display in display_by_raw.items()
        }

        selected_raw = (
            self.filter_model.selected_values_for_column(column)
        )

        dialog = FilterValueDialog(
            title=f"Filter {AlarmTableModel.HEADERS[column]}",
            values=[display_by_raw[value] for value in raw_values],
            selected_values={
                display_by_raw[value]
                for value in selected_raw
                if value in display_by_raw
            },
            apply_immediately=True,
            compact=True,
            parent=self,
        )

        def apply_selected_values(selected_display_values):
            self.filter_model.set_column_filter(
                column,
                {
                    raw_by_display[value]
                    for value in selected_display_values
                    if value in raw_by_display
                },
            )

        dialog.selection_changed.connect(
            apply_selected_values
        )

        self._position_column_filter_dialog(
            dialog,
            column,
        )
        dialog.exec_()

    def _position_column_filter_dialog(
        self,
        dialog: FilterValueDialog,
        column: int,
    ) -> None:
        """Đặt popup sát mép dưới header của đúng cột được bấm."""
        header = self.table.horizontalHeader()
        column_x = header.sectionViewportPosition(column)
        anchor = header.viewport().mapToGlobal(
            QPoint(column_x, header.height())
        )

        screen = QApplication.screenAt(anchor)
        if screen is None:
            screen = QApplication.primaryScreen()

        target_x = anchor.x()
        target_y = anchor.y()

        if screen is not None:
            available = screen.availableGeometry()
            target_x = max(
                available.left(),
                min(
                    target_x,
                    available.right() - dialog.width() + 1,
                ),
            )

            if target_y + dialog.height() > available.bottom() + 1:
                target_y = max(
                    available.top(),
                    anchor.y() - header.height() - dialog.height(),
                )

        dialog.move(target_x, target_y)

    def _on_column_filter_changed(self) -> None:
        """Cập nhật số dòng và nút Export sau khi lọc cột."""
        visible_count = self.filter_model.rowCount()
        total_count = self.table_model.rowCount()

        self.export_button.setEnabled(
            visible_count > 0
            and not self._alarm_loading
            and not self._exporting
        )

        if self.filter_model.has_active_filters():
            self.status_label.setText(
                f"Đang hiển thị: {visible_count:,} / "
                f"Tổng số alarm: {total_count:,}"
            )
        elif total_count:
            self.status_label.setText(
                f"Tổng số alarm: {total_count:,}"
            )

    def _save_tracking(self, expected, field, value):
        if self.is_saving() or self._alarm_loading:
            return
        self.table_model.editing_enabled = False
        self._save_worker = AlarmUpdateWorker(
            self.database_path, expected, field, value
        )
        self._save_worker.signals.finished.connect(self._on_tracking_saved)
        self.status_label.setText("Đang lưu thay đổi Alarm...")
        QThreadPool.globalInstance().start(self._save_worker)

    def _on_tracking_saved(self, latest, conflict, error):
        self._save_worker = None
        self.table_model.editing_enabled = not self._alarm_loading
        if latest is not None:
            self.table_model.update_row(latest)
            self.export_button.setEnabled(
                self.filter_model.rowCount() > 0
                and not self._alarm_loading
                and not self._exporting
            )
        if error:
            self.status_label.setText("Chưa lưu thay đổi Alarm.")
            QMessageBox.warning(self, "Không thể lưu Alarm", error)
        elif conflict:
            self.status_label.setText("Đã tải trạng thái mới nhất của Alarm.")
            QMessageBox.warning(
                self, "Alarm đã thay đổi",
                "Alarm này vừa được người dùng khác cập nhật. "
                "Đã tải lại dữ liệu mới nhất của dòng alarm này.",
            )
        else:
            self.status_label.setText("Đã lưu thay đổi Alarm.")

    def _export_alarm_excel(self) -> None:
        if self._exporting or self._alarm_loading:
            return

        model = self.table.model()

        if model is None or model.rowCount() == 0:
            QMessageBox.information(
                self,
                "Export Excel",
                "Không có alarm để xuất.",
            )
            return

        default_name = (
            f"List of Alarm from {self._export_date_from}"
            f" - {self._export_date_to}.xlsx"
        )

        # Chụp dữ liệu đang hiển thị trước khi mở hộp thoại.
        # Dữ liệu export không thay đổi nếu bảng được tải lại.
        # Không đưa ký hiệu trạng thái bộ lọc trên UI vào file Excel.
        headers = list(AlarmTableModel.HEADERS)

        rows = [
            [
                model.data(
                    model.index(row, column),
                    Qt.DisplayRole,
                )
                for column in range(model.columnCount())
            ]
            for row in range(model.rowCount())
        ]

        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export danh sách Alarm",
            default_name,
            "Excel Workbook (*.xlsx)",
        )

        if not output_path:
            return

        if not output_path.lower().endswith(".xlsx"):
            output_path += ".xlsx"

            # Xác nhận nếu đường dẫn sau khi thêm đuôi đã tồn tại.
            if Path(output_path).exists():
                answer = QMessageBox.question(
                    self,
                    "Export Excel",
                    "File đã tồn tại. Bạn có muốn ghi đè không?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    return

        self._exporting = True
        self.export_button.setEnabled(False)
        self.export_button.setText("Exporting...")

        self._export_worker = AlarmExportWorker(
            output_path=output_path,
            headers=headers,
            rows=rows,
        )

        self._export_worker.signals.finished.connect(
            self._on_alarm_export_finished
        )

        QThreadPool.globalInstance().start(
            self._export_worker
        )

    def _on_alarm_export_finished(
        self,
        output_path: str,
        error_message: str,
    ) -> None:
        self._exporting = False
        self._export_worker = None

        self.export_button.setText("Export Excel")
        self.export_button.setEnabled(
            not self._alarm_loading
            and self.filter_model.rowCount() > 0
        )

        if error_message:
            QMessageBox.warning(
                self,
                "Export Excel",
                "Xuất Excel thất bại:\n"
                f"{error_message}",
            )
            return

        QMessageBox.information(
            self,
            "Export Excel",
            "Đã xuất danh sách alarm:\n"
            f"{output_path}",
        )
