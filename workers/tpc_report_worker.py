"""Background jobs for TPC report; each job owns its database connection."""
from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot


class TpcReportWorker(QObject):
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, database_path, action, arguments):
        """Capture immutable request data before entering the worker thread."""
        super().__init__()
        self.database_path = database_path
        self.action = action
        self.arguments = arguments

    @pyqtSlot()
    def run(self):
        """Run options/query/refresh/export without blocking the GUI."""
        try:
            from services.tpc_report_service import (
                TpcRepository, load_groups, refresh_groups, export_excel,
            )
            if self.action == 'options':
                result = TpcRepository(self.database_path).get_eqps()
            elif self.action == 'preview':
                result = load_groups(self.database_path, **self.arguments)
            elif self.action == 'refresh':
                result = refresh_groups(self.database_path, self.arguments['groups'])
            elif self.action == 'export':
                export_excel(**self.arguments)
                result = self.arguments['path']
            else:
                raise ValueError('Tác vụ báo cáo không hợp lệ.')
            self.succeeded.emit(result)
        except Exception as error:
            self.failed.emit(str(error) or 'Không thể xử lý báo cáo.')
        finally:
            self.finished.emit()
