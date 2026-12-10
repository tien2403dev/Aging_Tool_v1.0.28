from __future__ import annotations

from pathlib import Path
from typing import Union

from PyQt5.QtCore import (
    QObject,
    pyqtSignal,
    pyqtSlot,
)

from services.mail_send_job_service import (
    MailSendJobService,
)


class MailSendWorker(QObject):
    """Chạy cơ chế gửi mail chung ngoài UI thread."""

    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(
        self,
        database_path: Union[str, Path],
    ):
        super().__init__()

        self.database_path = Path(
            database_path
        )

    @pyqtSlot()
    def run(self) -> None:
        try:
            result = MailSendJobService(
                self.database_path
            ).run()

            self.succeeded.emit(
                result
            )

        except Exception as error:
            self.failed.emit(
                str(error).strip()
                or "Không thể gửi email."
            )