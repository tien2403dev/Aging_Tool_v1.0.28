from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import (
    Iterable,
    Union,
)

from database.connection import create_connection

@dataclass(frozen=True)
class MailTemplate:
    """Template được người dùng lưu trong database."""

    subject: str
    heading: str
    closing: str


@dataclass(frozen=True)
class MailAlarmDetail:
    """Một dòng PRIME FAIL trong nội dung email."""

    file_date: str
    time: str
    model: str
    lot_id: str
    scrap_code: str
    fail_qty: int


@dataclass
class MailAlarmPreview:
    """Một Alarm và các dòng FAIL thuộc Alarm."""

    alarm_id: int
    alarm_date: str
    eqp: str
    chamber: int
    slot: int
    start_datetime: str
    end_datetime: str
    details: list[MailAlarmDetail]


class MailTemplateRepository:
    """Đọc template và dữ liệu Alarm cho email."""

    TEMPLATE_ID = 1

    def __init__(
        self,
        database_path: Union[str, Path],
    ):
        self.database_path = Path(
            database_path
        )

    def get_template(self) -> MailTemplate:
        """Đọc template hiện tại từ database."""

        connection = create_connection(
            self.database_path
        )

        try:
            row = connection.execute(
                """
                SELECT
                    subject,
                    heading,
                    closing
                FROM mail_template
                WHERE id = ?
                """,
                (self.TEMPLATE_ID,),
            ).fetchone()

            if row is None:
                raise RuntimeError(
                    "Không tìm thấy Mail Template."
                )

            return MailTemplate(
                subject=str(
                    row["subject"] or ""
                ),
                heading=str(
                    row["heading"] or ""
                ),
                closing=str(
                    row["closing"] or ""
                ),
            )

        finally:
            connection.close()

    def save_template(
        self,
        subject: str,
        heading: str,
        closing: str,
    ) -> None:
        """Lưu template, không lưu Body Preview."""

        subject = subject.strip()

        if not subject:
            raise ValueError(
                "Subject không được để trống."
            )

        connection = create_connection(
            self.database_path
        )

        try:
            connection.execute(
                """
                INSERT INTO mail_template (
                    id,
                    subject,
                    heading,
                    closing
                )
                VALUES (?, ?, ?, ?)

                ON CONFLICT(id)
                DO UPDATE SET
                    subject = excluded.subject,
                    heading = excluded.heading,
                    closing = excluded.closing
                """,
                (
                    self.TEMPLATE_ID,
                    subject,
                    heading.strip(),
                    closing.strip(),
                ),
            )

            connection.commit()

        except Exception:
            connection.rollback()
            raise

        finally:
            connection.close()

    def get_alarm_previews(
        self,
        target_dates: str | Iterable[str],
    ) -> list[MailAlarmPreview]:
        """
        Lấy Alarm của các ngày cần kiểm tra và toàn bộ
        dòng FAIL thuộc mỗi Alarm.

        Vẫn chấp nhận một chuỗi yyyyMMdd để tương thích
        với các nơi chỉ cần xem Alarm của một ngày.
        """

        if isinstance(target_dates, str):
            normalized_dates = [target_dates]
        else:
            normalized_dates = list(
                dict.fromkeys(target_dates)
            )

        if not normalized_dates:
            return []

        for target_date in normalized_dates:
            self._validate_date(
                target_date
            )

        date_placeholders = ", ".join(
            "?" for _ in normalized_dates
        )

        connection = create_connection(
            self.database_path
        )

        try:
            rows = connection.execute(
                f"""
                SELECT
                    alarm.id AS alarm_id,
                    alarm.alarm_date,
                    alarm.eqp,
                    alarm.chamber,
                    alarm.slot,
                    alarm.start_datetime,
                    alarm.end_datetime,

                    prime.id AS prime_id,
                    prime.DATE AS file_date,
                    prime.TIME AS fail_time,
                    prime.MODEL AS model,
                    prime.LOTNO AS lot_id,
                    prime.SCRAPCODE AS scrap_code,
                    prime.QTY AS fail_qty

                FROM slot_fail_alarm AS alarm

                LEFT JOIN prime_data AS prime
                    ON prime.EQP = alarm.eqp
                   AND prime.Chamber = alarm.chamber
                   AND prime.Slot = alarm.slot

                    AND prime.RESULT = 'FAIL'

                   -- Chỉ lấy MODEL đã đủ điều kiện tạo Alarm.
                   AND trim(coalesce(prime.MODEL, '')) <> ''
                   AND instr(
                        ', ' || alarm.models || ', ',
                        ', ' || trim(prime.MODEL) || ', '
                   ) > 0

                   AND (
                        prime.DATE
                            > substr(
                                alarm.start_datetime,
                                1,
                                8
                            )
                        OR (
                            prime.DATE
                                = substr(
                                    alarm.start_datetime,
                                    1,
                                    8
                                )
                            AND prime.TIME
                                >= substr(
                                    alarm.start_datetime,
                                    10,
                                    8
                                )
                        )
                   )

                   AND (
                        prime.DATE
                            < substr(
                                alarm.end_datetime,
                                1,
                                8
                            )
                        OR (
                            prime.DATE
                                = substr(
                                    alarm.end_datetime,
                                    1,
                                    8
                                )
                            AND prime.TIME
                                <= substr(
                                    alarm.end_datetime,
                                    10,
                                    8
                                )
                        )
                   )

                WHERE alarm.alarm_date IN (
                    {date_placeholders}
                )

                ORDER BY
                    alarm.alarm_date DESC,
                    alarm.eqp,
                    alarm.chamber,
                    alarm.slot,
                    prime.DATE DESC,
                    prime.TIME DESC,
                    prime.id DESC
                """,
                tuple(normalized_dates),
            ).fetchall()

        finally:
            connection.close()

        alarms_by_id: dict[
            int,
            MailAlarmPreview,
        ] = {}

        for row in rows:
            alarm_id = int(
                row["alarm_id"]
            )

            alarm = alarms_by_id.get(
                alarm_id
            )

            if alarm is None:
                alarm = MailAlarmPreview(
                    alarm_id=alarm_id,
                    alarm_date=str(
                        row["alarm_date"]
                    ),
                    eqp=str(row["eqp"]),
                    chamber=int(
                        row["chamber"]
                    ),
                    slot=int(row["slot"]),
                    start_datetime=str(
                        row["start_datetime"]
                    ),
                    end_datetime=str(
                        row["end_datetime"]
                    ),
                    details=[],
                )

                alarms_by_id[
                    alarm_id
                ] = alarm

            if row["prime_id"] is None:
                continue

            alarm.details.append(
                MailAlarmDetail(
                    file_date=str(
                        row["file_date"]
                    ),
                    time=str(
                        row["fail_time"]
                    ),
                    model=str(
                        row["model"] or ""
                    ),
                    lot_id=str(
                        row["lot_id"] or ""
                    ),
                    scrap_code=str(
                        row["scrap_code"] or ""
                    ),
                    fail_qty=int(
                        row["fail_qty"] or 0
                    ),
                )
            )

        # Gửi tất cả Alarm của các ngày được chọn,
        # không lọc theo Scrapcode ưu tiên.
        return list(
            alarms_by_id.values()
        )

    @staticmethod
    def _validate_date(
        target_date: str,
    ) -> None:
        if (
            len(target_date) != 8
            or not target_date.isdigit()
        ):
            raise ValueError(
                "Ngày Alarm phải có dạng yyyyMMdd."
            )
