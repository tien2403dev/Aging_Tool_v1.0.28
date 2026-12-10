from __future__ import annotations

from html import escape

from repositories.mail_template_repository import (
    MailAlarmPreview,
)


class MailContentBuilder:
    """Tạo Body HTML từ Slot Fail Alarm."""

    @classmethod
    def build_alarm_body_html(
            cls,
            target_dates: list[str],
            alarms: list[MailAlarmPreview],
            heading: str = "",
            closing: str = "",
    ) -> str:
        html_parts = [
            """
            <html>
            <body style="
                font-family: Segoe UI, Arial, sans-serif;
                font-size: 14px;
                color: #111827;
                background-color: #FFFFFF;
            ">
            """,
        ]

        if heading.strip():
            html_parts.append(
                cls._build_paragraph_html(
                    heading
                )
            )

        if not alarms:
            formatted_dates = ", ".join(
                cls._format_date(value)
                for value in target_dates
            )

            html_parts.append(
                (
                    '<div style="color:#64748B;'
                    'font-style:italic;">'
                    "Không có Slot Fail Alarm chưa gửi "
                    "trong các ngày: "
                    f"{escape(formatted_dates)}."
                    "</div>"
                )
            )
            if closing.strip():
                html_parts.append(
                    cls._build_paragraph_html(
                        closing
                    )
                )
            html_parts.append(
                "</body></html>"
            )

            return "".join(
                html_parts
            )

        alarms_by_date = cls._group_alarms_by_date(
            target_dates=target_dates,
            alarms=alarms,
        )

        for section_index, (
            alarm_date,
            date_alarms,
        ) in enumerate(alarms_by_date.items()):
            formatted_date = cls._format_date(
                alarm_date
            )

            top_margin = (
                "0"
                if section_index == 0
                else "32px"
            )

            html_parts.append(
                (
                    '<div style="font-size:14px;'
                    'font-weight:500;'
                    f'margin-top:{top_margin};'
                    'margin-bottom:18px;">'
                    "Danh sách slot phát sinh lỗi từ 2 lần "
                    "/1 ngày hoặc lỗi liên tiếp "
                    "từ 2 lần trong nhiều ngày theo cùng Model:"
                    "<br>"
                    f"{escape(formatted_date)}"
                    "</div>"
                )
            )

            for alarm in date_alarms:
                html_parts.append(
                    cls._build_alarm_block(
                        alarm
                    )
                )

        if closing.strip():
            html_parts.append(
                cls._build_paragraph_html(
                    closing
                )
            )

        html_parts.append(
            "</body></html>"
        )

        return "".join(
            html_parts
        )

    @classmethod
    def build_alarm_body_text(
            cls,
            target_dates: list[str],
            alarms: list[MailAlarmPreview],
            heading: str = "",
            closing: str = "",
    ) -> str:
        """Tạo nội dung text tương ứng với HTML."""

        lines = []

        if heading.strip():
            lines.extend(
                [
                    heading.strip(),
                    "",
                ]
            )

        if not alarms:
            formatted_dates = ", ".join(
                cls._format_date(value)
                for value in target_dates
            )

            lines.extend(
                [
                    (
                        "Không có Slot Fail Alarm chưa gửi "
                        "trong các ngày: "
                        f"{formatted_dates}."
                    ),
                ]
            )

        alarms_by_date = cls._group_alarms_by_date(
            target_dates=target_dates,
            alarms=alarms,
        )

        for alarm_date, date_alarms in (
            alarms_by_date.items()
        ):
            if lines:
                lines.append("")

            lines.extend(
                [
                    (
                        "Danh sách slot phát sinh lỗi từ 2 lần "
                        "/1 ngày hoặc lỗi liên tiếp "
                        "từ 2 lần trong nhiều ngày theo cùng Model:"
                    ),
                    cls._format_date(alarm_date),
                ]
            )

            for alarm in date_alarms:
                start_date = (
                    alarm.start_datetime[:8]
                )

                if start_date == alarm.alarm_date:
                    alarm_type = (
                        "Lỗi từ 2 lần trở lên trong ngày"
                    )
                else:
                    alarm_type = (
                        "Lỗi từ 2 lần liên tiếp qua nhiều ngày"
                    )

                lines.extend(
                    [
                        "",
                        (
                            f"EQP: {alarm.eqp} & "
                            f"Chamber: {alarm.chamber} & "
                            f"Slot: {alarm.slot}"
                        ),
                        f"Alarm Type: {alarm_type}",
                    ]
                )

                for detail in alarm.details:
                    lines.append(
                        " | ".join(
                            [
                                cls._format_date(
                                    detail.file_date
                                ),
                                cls._format_datetime(
                                    detail.file_date,
                                    detail.time,
                                ),
                                detail.model,
                                detail.lot_id,
                                detail.scrap_code,
                                str(detail.fail_qty),
                            ]
                        )
                    )

        if closing.strip():
            lines.extend(
                [
                    "",
                    closing.strip(),
                ]
            )

        return "\n".join(lines)

    @staticmethod
    def _group_alarms_by_date(
        target_dates: list[str],
        alarms: list[MailAlarmPreview],
    ) -> dict[str, list[MailAlarmPreview]]:
        """Nhóm Alarm theo ngày, ưu tiên thứ tự target_dates."""

        grouped: dict[str, list[MailAlarmPreview]] = {}

        for alarm in alarms:
            grouped.setdefault(
                alarm.alarm_date,
                [],
            ).append(alarm)

        ordered_dates = [
            value
            for value in dict.fromkeys(target_dates)
            if value in grouped
        ]

        extra_dates = sorted(
            (
                value
                for value in grouped
                if value not in ordered_dates
            ),
            reverse=True,
        )

        return {
            value: grouped[value]
            for value in [
                *ordered_dates,
                *extra_dates,
            ]
        }

    @staticmethod
    def _build_paragraph_html(
            value: str,
    ) -> str:
        """Tạo đoạn Heading hoặc Closing an toàn."""

        return (
            '<div style="white-space:pre-wrap;'
            'margin-bottom:18px;">'
            f"{escape(value.strip())}"
            "</div>"
        )

    @classmethod
    def _build_alarm_block(
        cls,
        alarm: MailAlarmPreview,
    ) -> str:
        start_date = (
            alarm.start_datetime[:8]
        )

        if start_date == alarm.alarm_date:
            alarm_type = (
                "Lỗi từ 2 lần trở lên trong ngày"
            )
        else:
            alarm_type = (
                "Lỗi từ 2 lần liên tiếp qua nhiều ngày"
            )

        html_parts = [
            """
            <div style="
                margin-top: 10px;
                margin-bottom: 22px;
            ">
            """,
            (
                '<div style="font-weight:600;'
                'margin-bottom:5px;">'
                f"EQP: {escape(alarm.eqp)}"
                "&nbsp;&nbsp;&amp;&nbsp;&nbsp;"
                f"Chamber: {alarm.chamber}"
                "&nbsp;&nbsp;&amp;&nbsp;&nbsp;"
                f"Slot: {alarm.slot}"
                "</div>"
            ),
            (
                '<div style="color:#EF4444;'
                'font-weight:600;'
                'margin-bottom:5px;">'
                "Alarm Type: "
                f"{escape(alarm_type)}"
                "</div>"
            ),
            """
            <table
                cellspacing="0"
                cellpadding="5"
                style="
                    border-collapse: collapse;
                    font-size: 12px;
                "
            >
                <thead>
                    <tr style="
                        background-color: #0D6EFD;
                        color: #FFFFFF;
                        font-weight: 600;
                    ">
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:90px;
                        ">
                            File Date
                        </th>
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:145px;
                        ">
                            Date time
                        </th>
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:75px;
                        ">
                            Model
                        </th>
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:105px;
                        ">
                            Lot ID
                        </th>
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:100px;
                        ">
                            Scrap code
                        </th>
                        <th style="
                            border:1px solid #CBD5E1;
                            min-width:65px;
                        ">
                            Fail qty
                        </th>
                    </tr>
                </thead>
                <tbody>
            """,
        ]

        if not alarm.details:
            html_parts.append(
                """
                <tr>
                    <td
                        colspan="6"
                        style="
                            border:1px solid #CBD5E1;
                            color:#64748B;
                            text-align:center;
                        "
                    >
                        Không tìm thấy dữ liệu FAIL chi tiết.
                    </td>
                </tr>
                """
            )

        else:
            for detail in alarm.details:
                formatted_file_date = (
                    cls._format_date(
                        detail.file_date
                    )
                )

                formatted_datetime = (
                    cls._format_datetime(
                        detail.file_date,
                        detail.time,
                    )
                )

                html_parts.append(
                    f"""
                    <tr>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {escape(formatted_file_date)}
                        </td>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {escape(formatted_datetime)}
                        </td>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {escape(detail.model)}
                        </td>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {escape(detail.lot_id)}
                        </td>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {escape(detail.scrap_code)}
                        </td>
                        <td style="
                            border:1px solid #CBD5E1;
                            text-align:center;
                        ">
                            {detail.fail_qty}
                        </td>
                    </tr>
                    """
                )

        html_parts.extend(
            [
                """
                    </tbody>
                </table>
                """,
                "</div>",
            ]
        )

        return "".join(
            html_parts
        )

    @staticmethod
    def _format_date(
        value: str,
    ) -> str:
        if (
            len(value) == 8
            and value.isdigit()
        ):
            return (
                f"{value[6:8]}/"
                f"{value[4:6]}/"
                f"{value[0:4]}"
            )

        return value

    @staticmethod
    def _format_datetime(
        date_value: str,
        time_value: str,
    ) -> str:
        if (
            len(date_value) == 8
            and date_value.isdigit()
        ):
            return (
                f"{date_value[0:4]}-"
                f"{date_value[4:6]}-"
                f"{date_value[6:8]} "
                f"{time_value}"
            )

        return (
            f"{date_value} {time_value}"
        ).strip()
