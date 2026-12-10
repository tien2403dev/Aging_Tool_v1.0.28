# from __future__ import annotations
#
# import sqlite3
#
# from dataclasses import dataclass, replace
# from datetime import datetime
# from pathlib import Path
# from typing import Iterable, Union
#
# from database.connection import create_connection
#
#
# @dataclass(frozen=True)
# class SlotFailAlarmRow:
#     """Một dòng hiển thị trong bảng Slot Fail Alarm."""
#
#     alarm_date: str
#     eqp: str
#     chamber: int
#     slot: int
#     start_datetime: str
#     end_datetime: str
#     fail_qty: int
#     scrap_codes: str
#     models: str
#     lotids: str
#     status: str = "Chưa tiến hành"
#     date_complete: str = ""
#     engineer: str = ""
#
#
# @dataclass(frozen=True)
# class SlotFailAlarmResult:
#     """Kết quả query của tab Alarm."""
#
#     date_from: str
#     date_to: str
#     rows: list[SlotFailAlarmRow]
#
#     # Ghi nhận bộ lọc của kết quả để đối chiếu cache.
#     # selected_models: tuple[str, ...] | None = None
#
#
# @dataclass(frozen=True)
# class SlotFailHistoryRow:
#     """Một dòng FAIL trong lịch sử của một slot."""
#
#     date: str
#     time: str
#     model: str
#     lotid: str
#     scrap: str
#     fail_qty: int
#
#
# @dataclass(frozen=True)
# class SlotFailHistoryResult:
#     """Kết quả lịch sử FAIL của một slot."""
#
#     eqp: str
#     chamber: int
#     slot: int
#     rows: list[SlotFailHistoryRow]
#
#
# class AlarmRepository:
#     """Tạo và truy vấn Slot Fail Alarm từ prime_data."""
#
#     FAIL_THRESHOLD = 2
#     INSERT_BATCH_SIZE = 1_000
#     DATE_BATCH_SIZE = 500
#
#     def __init__(
#             self,
#             database_path: Union[str, Path] | None = None,
#     ):
#         self.database_path = (
#             Path(database_path)
#             if database_path is not None
#             else None
#         )
#
#     @staticmethod
#     def prepare_affected_slots_for_prime_replace(
#             connection: sqlite3.Connection,
#     ) -> None:
#         """
#         Lưu các slot bị tác động bởi dữ liệu PRIME cũ và staging.
#
#         Phải chạy sau khi temp_prime_delete_ids được tạo
#         và trước khi dữ liệu PRIME cũ bị xóa.
#         """
#
#         AlarmRepository._reset_affected_slot_table(
#             connection
#         )
#
#         # Slot có trong dữ liệu cũ chuẩn bị bị xóa.
#         connection.execute(
#             """
#             INSERT OR IGNORE INTO temp_alarm_affected_slot (
#                 eqp,
#                 chamber,
#                 slot
#             )
#             SELECT DISTINCT
#                 prime.EQP,
#                 prime.Chamber,
#                 prime.Slot
#             FROM prime_data AS prime
#             INNER JOIN temp_prime_delete_ids AS deleted
#                 ON deleted.id = prime.id
#             """
#         )
#
#         # Slot có trong dữ liệu staging chuẩn bị insert.
#         connection.execute(
#             """
#             INSERT OR IGNORE INTO temp_alarm_affected_slot (
#                 eqp,
#                 chamber,
#                 slot
#             )
#             SELECT DISTINCT
#                 stage.EQP,
#                 stage.Chamber,
#                 stage.Slot
#             FROM staging_prime.staging_prime_data AS stage
#             """
#         )
#
#     @staticmethod
#     def prepare_affected_slots_for_dates(
#             connection: sqlite3.Connection,
#             business_dates: Iterable[str],
#     ) -> None:
#         """Lưu các slot có PRIME thuộc những ngày vừa đổi Tier."""
#
#         dates = sorted(set(business_dates))
#
#         AlarmRepository._reset_affected_slot_table(
#             connection
#         )
#
#         if not dates:
#             return
#
#         for start_index in range(
#                 0,
#                 len(dates),
#                 AlarmRepository.DATE_BATCH_SIZE,
#         ):
#             date_batch = dates[
#                 start_index:
#                 start_index
#                 + AlarmRepository.DATE_BATCH_SIZE
#             ]
#
#             placeholders = ", ".join(
#                 "?" for _ in date_batch
#             )
#
#             connection.execute(
#                 f"""
#                 INSERT OR IGNORE INTO temp_alarm_affected_slot (
#                     eqp,
#                     chamber,
#                     slot
#                 )
#                 SELECT DISTINCT
#                     EQP,
#                     Chamber,
#                     Slot
#                 FROM prime_data
#                 WHERE DATE IN ({placeholders})
#                 """,
#                 date_batch,
#             )
#
#     @staticmethod
#     def _reset_affected_slot_table(
#             connection: sqlite3.Connection,
#     ) -> None:
#         """Tạo lại bảng TEMP chứa khóa slot cần tính alarm."""
#
#         connection.execute(
#             """
#             DROP TABLE IF EXISTS temp_alarm_affected_slot
#             """
#         )
#
#         connection.execute(
#             """
#             CREATE TEMP TABLE temp_alarm_affected_slot (
#                 eqp TEXT NOT NULL,
#                 chamber INTEGER NOT NULL,
#                 slot INTEGER NOT NULL,
#
#                 PRIMARY KEY (
#                     eqp,
#                     chamber,
#                     slot
#                 )
#             ) WITHOUT ROWID
#             """
#         )
#
#     def rebuild_affected_slots(
#             self,
#             connection: sqlite3.Connection,
#             affected_dates: Iterable[str] | None = None,
#     ) -> int:
#         """
#         Build lại alarm của các slot bị ảnh hưởng.
#
#         Nếu affected_dates được truyền vào:
#         - Cập nhật alarm thuộc các ngày đó, giữ dữ liệu xử lý.
#         - Chỉ tạo alarm có alarm_date thuộc các ngày đó.
#         - Chỉ đọc lịch sử từ PASS gần nhất trước ngày đầu
#           đến ngày cuối bị ảnh hưởng.
#
#         Nếu affected_dates là None:
#         - Dùng cho code cũ như CUM import.
#         - Đồng bộ toàn bộ alarm của slot bị ảnh hưởng.
#         """
#
#         target_dates: list[str] | None
#
#         if affected_dates is None:
#             target_dates = None
#             target_date_set = None
#
#         else:
#             target_dates = sorted(
#                 {
#                     str(date)
#                     for date in affected_dates
#                     if str(date).strip()
#                 }
#             )
#
#             if not target_dates:
#                 return 0
#
#             target_date_set = set(
#                 target_dates
#             )
#
#         # Đồng bộ bằng UPSERT; giữ dữ liệu xử lý của alarm cùng khóa.
#
#         # ========================================================
#         # LẤY DỮ LIỆU PRIME
#         # ========================================================
#
#         if target_dates is None:
#             # Chế độ cũ dành cho CUM hoặc lời gọi chưa truyền ngày.
#             cursor = connection.execute(
#                 """
#                 SELECT
#                     prime.id,
#                     prime.DATE,
#                     prime.TIME,
#                     prime.RESULT,
#                     prime.SCRAPCODE,
#                     prime.MODEL,
#                     prime.LOTNO,
#                     prime.QTY,
#                     prime.EQP,
#                     prime.Chamber,
#                     prime.Slot
#
#                 FROM temp_alarm_affected_slot AS affected
#
#                 CROSS JOIN prime_data AS prime
#                     INDEXED BY idx_prime_alarm_event_order
#
#                     ON prime.EQP = affected.eqp
#                    AND prime.Chamber = affected.chamber
#                    AND prime.Slot = affected.slot
#
#                 ORDER BY
#                     affected.eqp,
#                     affected.chamber,
#                     affected.slot,
#                     prime.DATE,
#                     prime.TIME,
#                     prime.id
#                 """
#             )
#
#         else:
#             minimum_date = target_dates[0]
#             maximum_date = target_dates[-1]
#             # Với mỗi slot, tìm PASS hợp lệ gần nhất trước
#             # ngày đầu tiên bị ảnh hưởng.
#             cursor = connection.execute(
#                 """
#                 WITH affected_with_last_pass AS (
#                     SELECT
#                         affected.eqp,
#                         affected.chamber,
#                         affected.slot,
#
#                         (
#                             SELECT previous.id
#
#                             FROM prime_data AS previous
#                                 INDEXED BY
#                                     idx_prime_alarm_event_order
#
#                             WHERE previous.EQP =
#                                     affected.eqp
#                               AND previous.Chamber =
#                                     affected.chamber
#                               AND previous.Slot =
#                                     affected.slot
#
#                               AND previous.RESULT = 'PASS'
#                               AND previous.DATE < ?
#
#                             ORDER BY
#                                 previous.DATE DESC,
#                                 previous.TIME DESC,
#                                 previous.id DESC
#
#                             LIMIT 1
#                         ) AS last_pass_id
#
#                     FROM temp_alarm_affected_slot AS affected
#                 ),
#
#                 affected_boundary AS (
#                     SELECT
#                         affected.eqp,
#                         affected.chamber,
#                         affected.slot,
#                         affected.last_pass_id,
#
#                         boundary.DATE AS boundary_date,
#                         boundary.TIME AS boundary_time,
#                         boundary.id AS boundary_id
#
#                     FROM affected_with_last_pass AS affected
#
#                     LEFT JOIN prime_data AS boundary
#                         ON boundary.id =
#                             affected.last_pass_id
#                 )
#
#                 SELECT
#                     prime.id,
#                     prime.DATE,
#                     prime.TIME,
#                     prime.RESULT,
#                     prime.SCRAPCODE,
#                     prime.MODEL,
#                     prime.LOTNO,
#                     prime.QTY,
#                     prime.EQP,
#                     prime.Chamber,
#                     prime.Slot
#
#                 FROM affected_boundary AS affected
#
#                 CROSS JOIN prime_data AS prime
#                     INDEXED BY idx_prime_alarm_event_order
#
#                     ON prime.EQP = affected.eqp
#                    AND prime.Chamber = affected.chamber
#                    AND prime.Slot = affected.slot
#
#                                 -- Không đọc dữ liệu sau ngày cuối bị ảnh hưởng.
#                 WHERE prime.DATE <= ?
#
#                   AND (
#                         -- Luôn lấy toàn bộ lần chạy trong
#                         -- khoảng ngày đang build.
#                         prime.DATE >= ?
#
#                         -- Nếu slot chưa từng PASS thì phải lấy
#                         -- toàn bộ chuỗi lịch sử trước đó.
#                         OR affected.last_pass_id IS NULL
#
#                         -- Lấy các lần chạy sau PASS gần nhất.
#                         OR prime.DATE >
#                             affected.boundary_date
#
#                         OR (
#                             prime.DATE =
#                                 affected.boundary_date
#                             AND prime.TIME >
#                                 affected.boundary_time
#                         )
#
#                         OR (
#                             prime.DATE =
#                                 affected.boundary_date
#                             AND prime.TIME =
#                                 affected.boundary_time
#                             AND prime.id >
#                                 affected.boundary_id
#                         )
#                   )
#
#                 ORDER BY
#                     affected.eqp,
#                     affected.chamber,
#                     affected.slot,
#                     prime.DATE,
#                     prime.TIME,
#                     prime.id
#                 """,
#                 (
#                     minimum_date,
#                     maximum_date,
#                     minimum_date,
#                 ),
#             )
#
#         # ========================================================
#         # BUILD THEO TỪNG SLOT
#         # ========================================================
#
#         current_slot = None
#         slot_events: list[sqlite3.Row] = []
#
#         insert_rows: list[tuple] = []
#         inserted_count = 0
#
#         for row in cursor:
#             slot_key = (
#                 str(row["EQP"]),
#                 int(row["Chamber"]),
#                 int(row["Slot"]),
#             )
#
#             if (
#                     current_slot is not None
#                     and slot_key != current_slot
#             ):
#                 insert_rows.extend(
#                     self._build_slot_alarms(
#                         events=slot_events,
#                         target_dates=target_date_set,
#                     )
#                 )
#
#                 inserted_count += (
#                     self._flush_insert_rows(
#                         connection=connection,
#                         insert_rows=insert_rows,
#                         force=False,
#                     )
#                 )
#
#                 slot_events = []
#
#             current_slot = slot_key
#             slot_events.append(row)
#
#         if slot_events:
#             insert_rows.extend(
#                 self._build_slot_alarms(
#                     events=slot_events,
#                     target_dates=target_date_set,
#                 )
#             )
#
#         inserted_count += self._flush_insert_rows(
#             connection=connection,
#             insert_rows=insert_rows,
#             force=True,
#         )
#
#         return inserted_count
#
#     def _flush_insert_rows(
#             self,
#             connection: sqlite3.Connection,
#             insert_rows: list[tuple],
#             force: bool,
#     ) -> int:
#         """Insert alarm theo batch."""
#
#         if not insert_rows:
#             return 0
#
#         if (
#                 not force
#                 and len(insert_rows)
#                 < self.INSERT_BATCH_SIZE
#         ):
#             return 0
#
#         connection.executemany(
#             """
#             INSERT INTO slot_fail_alarm (
#                 alarm_date,
#                 eqp,
#                 chamber,
#                 slot,
#                 start_prime_id,
#                 end_prime_id,
#                 start_datetime,
#                 end_datetime,
#                 fail_qty,
#                 scrap_codes,
#                 models,
#                 lotids
#             )
#             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
#             ON CONFLICT (alarm_date, eqp, chamber, slot) DO UPDATE SET
#                 start_prime_id = excluded.start_prime_id,
#                 end_prime_id = excluded.end_prime_id,
#                 start_datetime = excluded.start_datetime,
#                 end_datetime = excluded.end_datetime,
#                 fail_qty = excluded.fail_qty,
#                 scrap_codes = excluded.scrap_codes,
#                 models = excluded.models,
#                 lotids = excluded.lotids
#             """,
#             insert_rows,
#         )
#
#         inserted_count = len(insert_rows)
#         insert_rows.clear()
#
#         return inserted_count
#
#     @staticmethod
#     def _build_slot_alarms(
#             events: list[sqlite3.Row],
#             target_dates: set[str] | None = None,
#     ) -> list[tuple]:
#         """
#         Tạo tối đa một alarm cho mỗi slot trong mỗi ngày.
#
#         Hai quy tắc được xét độc lập:
#
#         1. Daily:
#            Có từ FAIL_THRESHOLD FAIL trong cùng ngày,
#            PASS được phép xen giữa.
#
#         2. Consecutive:
#            Có từ FAIL_THRESHOLD lần chạy FAIL liên tiếp.
#            Khi đủ ngưỡng, lấy ngược toàn bộ chuỗi cho đến PASS.
#
#         Daily và Consecutive chỉ được hợp nhất khi chúng
#         tạo alarm trong cùng một alarm_date.
#
#         Hai alarm khác ngày được phép sử dụng chung
#         một dòng PRIME FAIL.
#         """
#
#         if not events:
#             return []
#
#         threshold = (
#             AlarmRepository.FAIL_THRESHOLD
#         )
#
#         # Đếm FAIL riêng theo từng ngày và MODEL.
#         daily_fail_indexes: dict[
#             tuple[str, str],
#             list[int],
#         ] = {}
#
#         # Các index FAIL thuộc chuỗi cùng MODEL đã đạt ngưỡng,
#         # gom theo ngày mà chuỗi đạt/tiếp tục đạt ngưỡng.
#         consecutive_indexes_by_date: dict[
#             str,
#             set[int],
#         ] = {}
#
#         # Đếm FAIL riêng theo MODEL trong chuỗi FAIL liên tục của slot.
#         # FAIL của MODEL khác không ngắt chuỗi.
#         # PASS của bất kỳ MODEL nào reset tất cả bộ đếm.
#         run_fail_indexes_by_model: dict[
#             str,
#             list[int],
#         ] = {}
#
#         for index, event in enumerate(events):
#             result = str(
#                 event["RESULT"] or ""
#             ).strip().upper()
#
#             event_model = str(
#                 event["MODEL"] or ""
#             ).strip()
#
#             # if result != "FAIL" or not event_model:
#             #     # PASS, kết quả khác FAIL hoặc thiếu MODEL
#             #     # đều kết thúc chuỗi liên tiếp.
#             #     run_start_index = None
#             #     run_model = None
#             #     continue
#             #
#             # if (
#             #         run_start_index is None
#             #         or event_model != run_model
#             # ):
#             #     # FAIL đầu tiên hoặc đổi MODEL:
#             #     # bắt đầu một chuỗi mới tại dòng hiện tại.
#             #     run_start_index = index
#             #     run_model = event_model
#             if not event_model:
#                 # Không xác định được MODEL nên reset toàn bộ
#                 # để tránh nối nhầm chuỗi.
#                 run_fail_indexes_by_model.clear()
#                 continue
#
#             if result != "FAIL":
#                 # PASS/kết quả khác FAIL ngắt toàn bộ chuỗi của slot,
#                 # bất kể MODEL của dòng đó.
#                 run_fail_indexes_by_model.clear()
#                 continue
#
#             model_run_indexes = (
#                 run_fail_indexes_by_model.setdefault(
#                     event_model,
#                     [],
#                 )
#             )
#
#             model_run_indexes.append(index)
#
#             event_date = str(
#                 event["DATE"]
#             )
#
#             # Nếu chỉ build một số ngày thì những FAIL thuộc
#             # ngày khác chỉ đóng vai trò lịch sử cho chuỗi.
#             if (
#                     target_dates is not None
#                     and event_date not in target_dates
#             ):
#                 continue
#
#             # daily_fail_indexes.setdefault(
#             #     event_date,
#             #     [],
#             # ).append(index)
#             daily_fail_indexes.setdefault(
#                 (event_date, event_model),
#                 [],
#             ).append(index)
#
#             if len(model_run_indexes) >= threshold:
#                 # Chỉ thêm FAIL của đúng MODEL.
#                 # Không dùng range vì giữa các FAIL có thể có MODEL khác.
#                 consecutive_indexes_by_date.setdefault(
#                     event_date,
#                     set(),
#                 ).update(model_run_indexes)
#
#         # ========================================================
#         # GOM ỨNG VIÊN THEO ALARM_DATE
#         # ========================================================
#
#         candidate_indexes_by_date: dict[
#             str,
#             set[int],
#         ] = {}
#
#         # Quy tắc Daily:
#         # Chỉ lấy FAIL của MODEL tự đạt ngưỡng trong ngày.
#         for (
#                 (alarm_date, _model),
#                 fail_indexes,
#         ) in daily_fail_indexes.items():
#             if len(fail_indexes) < threshold:
#                 continue
#
#             candidate_indexes_by_date.setdefault(
#                 alarm_date,
#                 set(),
#             ).update(
#                 fail_indexes
#             )
#
#         # Quy tắc Consecutive:
#         # Lấy toàn bộ chuỗi FAIL từ run_start đến run_end.
#         for (
#                 alarm_date,
#                 fail_indexes,
#         ) in consecutive_indexes_by_date.items():
#             candidate_indexes_by_date.setdefault(
#                 alarm_date,
#                 set(),
#             ).update(fail_indexes)
#
#         # ========================================================
#         # TẠO DÒNG INSERT
#         # ========================================================
#
#         alarm_rows: list[tuple] = []
#
#         for alarm_date in sorted(
#                 candidate_indexes_by_date
#         ):
#             candidate_indexes = (
#                 candidate_indexes_by_date[
#                     alarm_date
#                 ]
#             )
#
#             if not candidate_indexes:
#                 continue
#
#             ordered_indexes = sorted(
#                 candidate_indexes
#             )
#
#             group = [
#                 events[index]
#                 for index in ordered_indexes
#             ]
#
#             # Chỉ giữ dòng FAIL.
#             # Về nguyên tắc các index phía trên đã là FAIL,
#             # nhưng kiểm tra lại để tránh dữ liệu bất thường.
#             group = [
#                 row
#                 for row in group
#                 if (
#                         str(
#                             row["RESULT"] or ""
#                         ).strip().upper()
#                         == "FAIL"
#                 )
#             ]
#
#             if len(group) < threshold:
#                 continue
#
#             start_event = group[0]
#             end_event = group[-1]
#
#             alarm_rows.append(
#                 (
#                     alarm_date,
#                     str(end_event["EQP"]),
#                     int(end_event["Chamber"]),
#                     int(end_event["Slot"]),
#                     int(start_event["id"]),
#                     int(end_event["id"]),
#                     (
#                         f'{start_event["DATE"]} '
#                         f'{start_event["TIME"]}'
#                     ),
#                     (
#                         f'{end_event["DATE"]} '
#                         f'{end_event["TIME"]}'
#                     ),
#                     sum(
#                         int(row["QTY"] or 0)
#                         for row in group
#                     ),
#                     AlarmRepository._join_unique(
#                         row["SCRAPCODE"]
#                         for row in group
#                     ),
#                     AlarmRepository._join_unique(
#                         row["MODEL"]
#                         for row in group
#                     ),
#                     AlarmRepository._join_unique(
#                         row["LOTNO"]
#                         for row in group
#                     ),
#                 )
#             )
#
#         return alarm_rows
#
#     @staticmethod
#     def _join_unique(
#             values: Iterable[object],
#     ) -> str:
#         """
#         Nối giá trị khác rỗng, không lặp
#         và giữ thứ tự xuất hiện.
#         """
#
#         seen: set[str] = set()
#         result: list[str] = []
#
#         for value in values:
#             normalized = str(
#                 value or ""
#             ).strip()
#
#             if (
#                     not normalized
#                     or normalized in seen
#             ):
#                 continue
#
#             seen.add(normalized)
#             result.append(normalized)
#
#         return ", ".join(result)
#
#     # def get_alarm_rows(
#     #         self,
#     #         date_from: str,
#     #         date_to: str,
#     #         selected_models: list[str] | None = None,
#     # ) -> SlotFailAlarmResult:
#     #     """
#     #     Lấy alarm theo khoảng ngày và Model.
#     #
#     #     selected_models=[]:
#     #         Người dùng bỏ chọn tất cả -> không có dữ liệu.
#     #
#     #     selected_models=None:
#     #         Nơi gọi không sử dụng bộ lọc Model,
#     #         ví dụ luồng gửi mail hiện tại.
#     #     """
#     #
#     #     model_key = (
#     #         None
#     #         if selected_models is None
#     #         else tuple(sorted(set(selected_models)))
#     #     )
#     #
#     #     model_sql = ""
#     #     params = [
#     #         date_from,
#     #         date_to,
#     #     ]
#     #
#     #     if model_key is not None:
#     #         # Danh sách rỗng: trả kết quả rỗng ngay,
#     #         # không cần mở connection.
#     #         if not model_key:
#     #             return SlotFailAlarmResult(
#     #                 date_from=date_from,
#     #                 date_to=date_to,
#     #                 rows=[],
#     #                 selected_models=(),
#     #             )
#     #
#     #         placeholders = ", ".join(
#     #             "?" for _ in model_key
#     #         )
#     #
#     #         # Mỗi alarm có một Model.
#     #         # "models" là tên cột hiện có trong database.
#     #         model_sql = (
#     #             f"AND models IN ({placeholders})"
#     #         )
#     #
#     #         params.extend(model_key)
#     #
#     #     connection = self._create_read_connection()
#     #
#     #     try:
#     #         rows = connection.execute(
#     #             f"""
#     #             SELECT
#     #                 alarm_date,
#     #                 eqp,
#     #                 chamber,
#     #                 slot,
#     #                 start_datetime,
#     #                 end_datetime,
#     #                 fail_qty,
#     #                 scrap_codes,
#     #                 models,
#     #                 lotids, status, date_complete, engineer
#     #
#     #             FROM slot_fail_alarm
#     #
#     #             WHERE alarm_date BETWEEN ? AND ?
#     #               {model_sql}
#     #
#     #             ORDER BY
#     #                 alarm_date DESC,
#     #                 end_datetime DESC,
#     #                 eqp,
#     #                 chamber,
#     #                 slot
#     #             """,
#     #             params,
#     #         ).fetchall()
#     #
#     #     finally:
#     #         connection.close()
#     #
#     #     return SlotFailAlarmResult(
#     #         date_from=date_from,
#     #         date_to=date_to,
#     #         selected_models=model_key,
#     #         rows=[
#     #             SlotFailAlarmRow(
#     #                 alarm_date=str(
#     #                     row["alarm_date"]
#     #                 ),
#     #                 eqp=str(row["eqp"]),
#     #                 chamber=int(row["chamber"]),
#     #                 slot=int(row["slot"]),
#     #                 start_datetime=str(
#     #                     row["start_datetime"]
#     #                 ),
#     #                 end_datetime=str(
#     #                     row["end_datetime"]
#     #                 ),
#     #                 fail_qty=int(
#     #                     row["fail_qty"]
#     #                 ),
#     #                 scrap_codes=str(
#     #                     row["scrap_codes"] or ""
#     #                 ),
#     #                 models=str(
#     #                     row["models"] or ""
#     #                 ),
#     #                 lotids=str(
#     #                     row["lotids"] or ""
#     #                 ),
#     #                 status=row["status"],
#     #                 date_complete=row["date_complete"],
#     #                 engineer=row["engineer"],
#     #             )
#     #             for row in rows
#     #         ],
#     #     )
#     def get_alarm_rows(
#             self,
#             date_from: str,
#             date_to: str,
#     ) -> SlotFailAlarmResult:
#         """Lấy toàn bộ alarm trong khoảng ngày, không lọc Model."""
#
#         params = [
#             date_from,
#             date_to,
#         ]
#
#         connection = self._create_read_connection()
#
#         try:
#             rows = connection.execute(
#                 """
#                 SELECT
#                     alarm_date,
#                     eqp,
#                     chamber,
#                     slot,
#                     start_datetime,
#                     end_datetime,
#                     fail_qty,
#                     scrap_codes,
#                     models,
#                     lotids,
#                     status,
#                     date_complete,
#                     engineer
#
#                 FROM slot_fail_alarm
#
#                 WHERE alarm_date BETWEEN ? AND ?
#
#                 ORDER BY
#                     alarm_date DESC,
#                     end_datetime DESC,
#                     eqp,
#                     chamber,
#                     slot
#                 """,
#                 params,
#             ).fetchall()
#
#         finally:
#             connection.close()
#
#         return SlotFailAlarmResult(
#             date_from=date_from,
#             date_to=date_to,
#             rows=[
#                 SlotFailAlarmRow(
#                     alarm_date=str(row["alarm_date"]),
#                     eqp=str(row["eqp"]),
#                     chamber=int(row["chamber"]),
#                     slot=int(row["slot"]),
#                     start_datetime=str(row["start_datetime"]),
#                     end_datetime=str(row["end_datetime"]),
#                     fail_qty=int(row["fail_qty"]),
#                     scrap_codes=str(row["scrap_codes"] or ""),
#                     models=str(row["models"] or ""),
#                     lotids=str(row["lotids"] or ""),
#                     status=row["status"],
#                     date_complete=row["date_complete"],
#                     engineer=row["engineer"],
#                 )
#                 for row in rows
#             ],
#         )
#
#     def update_tracking(self, expected: SlotFailAlarmRow, field: str, value: str):
#         """Return (latest row, conflict). No optimistic UI write or retry."""
#         from services.alarm_engineers import load_engineers
#
#         if field not in ("status", "engineer"):
#             raise ValueError("Cột Alarm không được phép chỉnh sửa.")
#         if field == "status" and value not in (
#             "Chưa tiến hành", "Đang tiến hành", "Đã hoàn thành"
#         ):
#             raise ValueError("Status không hợp lệ.")
#         if field == "engineer" and value and value != expected.engineer:
#             if value not in load_engineers(self.database_path):
#                 raise ValueError("Engineer không còn trong engineers.json. Vui lòng tải lại bảng.")
#         connection = None
#         try:
#             connection = create_connection(self.database_path, busy_timeout_ms=0)
#             connection.execute("BEGIN IMMEDIATE")
#             key = (expected.alarm_date, expected.eqp, expected.chamber, expected.slot)
#             row = connection.execute("""
#                 SELECT * FROM slot_fail_alarm
#                 WHERE alarm_date=? AND eqp=? AND chamber=? AND slot=?
#             """, key).fetchone()
#             if row is None:
#                 raise ValueError("Alarm không còn tồn tại. Vui lòng bấm Apply Filter.")
#             latest = SlotFailAlarmRow(**{
#                 name: row[name] for name in SlotFailAlarmRow.__dataclass_fields__
#             })
#             old_values = (expected.status, expected.date_complete, expected.engineer)
#             if (latest.status, latest.date_complete, latest.engineer) != old_values:
#                 connection.rollback()
#                 return latest, True
#             if getattr(latest, field) != value:
#                 if field == "status":
#                     complete = (datetime.now().strftime("%d/%m/%Y %H:%M:%S")
#                                 if value == "Đã hoàn thành" else "")
#                     latest = replace(latest, status=value, date_complete=complete)
#                 else:
#                     latest = replace(latest, engineer=value)
#                 connection.execute("""
#                     UPDATE slot_fail_alarm
#                     SET status=?, date_complete=?, engineer=?
#                     WHERE alarm_date=? AND eqp=? AND chamber=? AND slot=?
#                       AND status=? AND date_complete=? AND engineer=?
#                 """, (latest.status, latest.date_complete, latest.engineer,
#                       *key, *old_values))
#             connection.commit()
#             return latest, False
#         except sqlite3.OperationalError as error:
#             if (getattr(error, "sqlite_errorcode", 0) & 255) in (
#                 sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED
#             ) or "locked" in str(error).lower():
#                 raise ValueError(
#                     "Không thể lưu thay đổi vì database đang được người dùng khác "
#                     "cập nhật. Vui lòng thử lại sau."
#                 ) from error
#             raise
#         finally:
#             if connection is not None:
#                 if connection.in_transaction:
#                     connection.rollback()
#                 connection.close()
#
#     def get_slot_fail_history(
#             self,
#             eqp: str,
#             chamber: int,
#             slot: int,
#     ) -> SlotFailHistoryResult:
#         """
#         Lấy toàn bộ FAIL của một slot,
#         không phụ thuộc Tier.
#         """
#
#         connection = self._create_read_connection()
#
#         try:
#             rows = connection.execute(
#                 """
#                 SELECT
#                     DATE,
#                     TIME,
#                     MODEL,
#                     LOTNO,
#                     SCRAPCODE,
#                     QTY
#
#                 FROM prime_data
#
#                 WHERE EQP = ?
#                   AND Chamber = ?
#                   AND Slot = ?
#                   AND RESULT = 'FAIL'
#
#                 ORDER BY
#                     DATE DESC,
#                     TIME DESC,
#                     id DESC
#                 """,
#                 (
#                     eqp,
#                     chamber,
#                     slot,
#                 ),
#             ).fetchall()
#
#         finally:
#             connection.close()
#
#         return SlotFailHistoryResult(
#             eqp=eqp,
#             chamber=chamber,
#             slot=slot,
#             rows=[
#                 SlotFailHistoryRow(
#                     date=str(row["DATE"]),
#                     time=str(row["TIME"]),
#                     model=str(
#                         row["MODEL"] or ""
#                     ),
#                     lotid=str(
#                         row["LOTNO"] or ""
#                     ),
#                     scrap=str(
#                         row["SCRAPCODE"] or ""
#                     ),
#                     fail_qty=int(
#                         row["QTY"] or 0
#                     ),
#                 )
#                 for row in rows
#             ],
#         )
#
#     def _create_read_connection(
#             self,
#     ) -> sqlite3.Connection:
#         """Tạo connection cho truy vấn worker."""
#
#         if self.database_path is None:
#             raise ValueError(
#                 "database_path chưa được cấu hình."
#             )
#
#         return create_connection(
#             self.database_path
#         )



from __future__ import annotations

import sqlite3

from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Iterable, Union

from database.connection import create_connection


@dataclass(frozen=True)
class SlotFailAlarmRow:
    """Một dòng hiển thị trong bảng Slot Fail Alarm."""

    alarm_date: str
    eqp: str
    chamber: int
    slot: int
    start_datetime: str
    end_datetime: str
    fail_qty: int
    scrap_codes: str
    models: str
    lotids: str
    status: str = "Chưa tiến hành"
    date_complete: str = ""
    engineer: str = ""


@dataclass(frozen=True)
class SlotFailAlarmResult:
    """Kết quả query của tab Alarm."""

    date_from: str
    date_to: str
    rows: list[SlotFailAlarmRow]

    # Ghi nhận bộ lọc của kết quả để đối chiếu cache.
    # selected_models: tuple[str, ...] | None = None


@dataclass(frozen=True)
class SlotFailHistoryRow:
    """Một dòng FAIL trong lịch sử của một slot."""

    date: str
    time: str
    model: str
    lotid: str
    scrap: str
    fail_qty: int


@dataclass(frozen=True)
class SlotFailHistoryResult:
    """Kết quả lịch sử FAIL của một slot."""

    eqp: str
    chamber: int
    slot: int
    rows: list[SlotFailHistoryRow]


class AlarmRepository:
    """Tạo và truy vấn Slot Fail Alarm từ prime_data."""

    FAIL_THRESHOLD = 2
    INSERT_BATCH_SIZE = 1_000
    DATE_BATCH_SIZE = 500

    def __init__(
            self,
            database_path: Union[str, Path] | None = None,
    ):
        self.database_path = (
            Path(database_path)
            if database_path is not None
            else None
        )

    @staticmethod
    def prepare_affected_slots_for_prime_replace(
            connection: sqlite3.Connection,
    ) -> None:
        """
        Lưu các slot bị tác động bởi dữ liệu PRIME cũ và staging.

        Phải chạy sau khi temp_prime_delete_ids được tạo
        và trước khi dữ liệu PRIME cũ bị xóa.
        """

        AlarmRepository._reset_affected_slot_table(
            connection
        )

        # Slot có trong dữ liệu cũ chuẩn bị bị xóa.
        connection.execute(
            """
            INSERT OR IGNORE INTO temp_alarm_affected_slot (
                eqp,
                chamber,
                slot
            )
            SELECT DISTINCT
                prime.EQP,
                prime.Chamber,
                prime.Slot
            FROM prime_data AS prime
            INNER JOIN temp_prime_delete_ids AS deleted
                ON deleted.id = prime.id
            """
        )

        # Slot có trong dữ liệu staging chuẩn bị insert.
        connection.execute(
            """
            INSERT OR IGNORE INTO temp_alarm_affected_slot (
                eqp,
                chamber,
                slot
            )
            SELECT DISTINCT
                stage.EQP,
                stage.Chamber,
                stage.Slot
            FROM staging_prime.staging_prime_data AS stage
            """
        )

    @staticmethod
    def prepare_affected_slots_for_dates(
            connection: sqlite3.Connection,
            business_dates: Iterable[str],
    ) -> None:
        """Lưu các slot có PRIME thuộc những ngày vừa đổi Tier."""

        dates = sorted(set(business_dates))

        AlarmRepository._reset_affected_slot_table(
            connection
        )

        if not dates:
            return

        for start_index in range(
                0,
                len(dates),
                AlarmRepository.DATE_BATCH_SIZE,
        ):
            date_batch = dates[
                start_index:
                start_index
                + AlarmRepository.DATE_BATCH_SIZE
            ]

            placeholders = ", ".join(
                "?" for _ in date_batch
            )

            connection.execute(
                f"""
                INSERT OR IGNORE INTO temp_alarm_affected_slot (
                    eqp,
                    chamber,
                    slot
                )
                SELECT DISTINCT
                    EQP,
                    Chamber,
                    Slot
                FROM prime_data
                WHERE DATE IN ({placeholders})
                """,
                date_batch,
            )

    @staticmethod
    def _reset_affected_slot_table(
            connection: sqlite3.Connection,
    ) -> None:
        """Tạo lại bảng TEMP chứa khóa slot cần tính alarm."""

        connection.execute(
            """
            DROP TABLE IF EXISTS temp_alarm_affected_slot
            """
        )

        connection.execute(
            """
            CREATE TEMP TABLE temp_alarm_affected_slot (
                eqp TEXT NOT NULL,
                chamber INTEGER NOT NULL,
                slot INTEGER NOT NULL,

                PRIMARY KEY (
                    eqp,
                    chamber,
                    slot
                )
            ) WITHOUT ROWID
            """
        )

    def rebuild_affected_slots(
            self,
            connection: sqlite3.Connection,
            affected_dates: Iterable[str] | None = None,
    ) -> int:
        """
        Build lại alarm của các slot bị ảnh hưởng.

        Nếu affected_dates được truyền vào:
        - Cập nhật alarm thuộc các ngày đó, giữ dữ liệu xử lý.
        - Chỉ tạo alarm có alarm_date thuộc các ngày đó.
        - Chỉ đọc lịch sử từ PASS gần nhất trước ngày đầu
          đến ngày cuối bị ảnh hưởng.

        Nếu affected_dates là None:
        - Dùng cho code cũ như CUM import.
        - Đồng bộ toàn bộ alarm của slot bị ảnh hưởng.
        """

        target_dates: list[str] | None

        if affected_dates is None:
            target_dates = None
            target_date_set = None

        else:
            target_dates = sorted(
                {
                    str(date)
                    for date in affected_dates
                    if str(date).strip()
                }
            )

            if not target_dates:
                return 0

            target_date_set = set(
                target_dates
            )

        # Đồng bộ bằng UPSERT; giữ dữ liệu xử lý của alarm cùng khóa.

        # ========================================================
        # LẤY DỮ LIỆU PRIME
        # ========================================================

        if target_dates is None:
            # Chế độ cũ dành cho CUM hoặc lời gọi chưa truyền ngày.
            cursor = connection.execute(
                """
                SELECT
                    prime.id,
                    prime.DATE,
                    prime.TIME,
                    prime.RESULT,
                    prime.SCRAPCODE,
                    prime.MODEL,
                    prime.LOTNO,
                    prime.QTY,
                    prime.EQP,
                    prime.Chamber,
                    prime.Slot

                FROM temp_alarm_affected_slot AS affected

                CROSS JOIN prime_data AS prime
                    INDEXED BY idx_prime_alarm_event_order

                    ON prime.EQP = affected.eqp
                   AND prime.Chamber = affected.chamber
                   AND prime.Slot = affected.slot

                ORDER BY
                    affected.eqp,
                    affected.chamber,
                    affected.slot,
                    prime.DATE,
                    prime.TIME,
                    prime.id
                """
            )

        else:
            minimum_date = target_dates[0]
            maximum_date = target_dates[-1]
            # Với mỗi slot, tìm PASS hợp lệ gần nhất trước
            # ngày đầu tiên bị ảnh hưởng.
            cursor = connection.execute(
                """
                WITH affected_with_last_pass AS (
                    SELECT
                        affected.eqp,
                        affected.chamber,
                        affected.slot,

                        (
                            SELECT previous.id

                            FROM prime_data AS previous
                                INDEXED BY
                                    idx_prime_alarm_event_order

                            WHERE previous.EQP =
                                    affected.eqp
                              AND previous.Chamber =
                                    affected.chamber
                              AND previous.Slot =
                                    affected.slot

                              AND previous.RESULT = 'PASS'
                              AND previous.DATE < ?

                            ORDER BY
                                previous.DATE DESC,
                                previous.TIME DESC,
                                previous.id DESC

                            LIMIT 1
                        ) AS last_pass_id

                    FROM temp_alarm_affected_slot AS affected
                ),

                affected_boundary AS (
                    SELECT
                        affected.eqp,
                        affected.chamber,
                        affected.slot,
                        affected.last_pass_id,

                        boundary.DATE AS boundary_date,
                        boundary.TIME AS boundary_time,
                        boundary.id AS boundary_id

                    FROM affected_with_last_pass AS affected

                    LEFT JOIN prime_data AS boundary
                        ON boundary.id =
                            affected.last_pass_id
                )

                SELECT
                    prime.id,
                    prime.DATE,
                    prime.TIME,
                    prime.RESULT,
                    prime.SCRAPCODE,
                    prime.MODEL,
                    prime.LOTNO,
                    prime.QTY,
                    prime.EQP,
                    prime.Chamber,
                    prime.Slot

                FROM affected_boundary AS affected

                CROSS JOIN prime_data AS prime
                    INDEXED BY idx_prime_alarm_event_order

                    ON prime.EQP = affected.eqp
                   AND prime.Chamber = affected.chamber
                   AND prime.Slot = affected.slot

                                -- Không đọc dữ liệu sau ngày cuối bị ảnh hưởng.
                WHERE prime.DATE <= ?

                  AND (
                        -- Luôn lấy toàn bộ lần chạy trong
                        -- khoảng ngày đang build.
                        prime.DATE >= ?

                        -- Nếu slot chưa từng PASS thì phải lấy
                        -- toàn bộ chuỗi lịch sử trước đó.
                        OR affected.last_pass_id IS NULL

                        -- Lấy các lần chạy sau PASS gần nhất.
                        OR prime.DATE >
                            affected.boundary_date

                        OR (
                            prime.DATE =
                                affected.boundary_date
                            AND prime.TIME >
                                affected.boundary_time
                        )

                        OR (
                            prime.DATE =
                                affected.boundary_date
                            AND prime.TIME =
                                affected.boundary_time
                            AND prime.id >
                                affected.boundary_id
                        )
                  )

                ORDER BY
                    affected.eqp,
                    affected.chamber,
                    affected.slot,
                    prime.DATE,
                    prime.TIME,
                    prime.id
                """,
                (
                    minimum_date,
                    maximum_date,
                    minimum_date,
                ),
            )

        # ========================================================
        # BUILD THEO TỪNG SLOT
        # ========================================================

        current_slot = None
        slot_events: list[sqlite3.Row] = []

        insert_rows: list[tuple] = []
        inserted_count = 0

        for row in cursor:
            slot_key = (
                str(row["EQP"]),
                int(row["Chamber"]),
                int(row["Slot"]),
            )

            if (
                    current_slot is not None
                    and slot_key != current_slot
            ):
                insert_rows.extend(
                    self._build_slot_alarms(
                        events=slot_events,
                        target_dates=target_date_set,
                    )
                )

                inserted_count += (
                    self._flush_insert_rows(
                        connection=connection,
                        insert_rows=insert_rows,
                        force=False,
                    )
                )

                slot_events = []

            current_slot = slot_key
            slot_events.append(row)

        if slot_events:
            insert_rows.extend(
                self._build_slot_alarms(
                    events=slot_events,
                    target_dates=target_date_set,
                )
            )

        inserted_count += self._flush_insert_rows(
            connection=connection,
            insert_rows=insert_rows,
            force=True,
        )

        return inserted_count

    def _flush_insert_rows(
            self,
            connection: sqlite3.Connection,
            insert_rows: list[tuple],
            force: bool,
    ) -> int:
        """Insert alarm theo batch."""

        if not insert_rows:
            return 0

        if (
                not force
                and len(insert_rows)
                < self.INSERT_BATCH_SIZE
        ):
            return 0

        connection.executemany(
            """
            INSERT INTO slot_fail_alarm (
                alarm_date,
                eqp,
                chamber,
                slot,
                start_prime_id,
                end_prime_id,
                start_datetime,
                end_datetime,
                fail_qty,
                scrap_codes,
                models,
                lotids
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (alarm_date, eqp, chamber, slot) DO UPDATE SET
                start_prime_id = excluded.start_prime_id,
                end_prime_id = excluded.end_prime_id,
                start_datetime = excluded.start_datetime,
                end_datetime = excluded.end_datetime,
                fail_qty = excluded.fail_qty,
                scrap_codes = excluded.scrap_codes,
                models = excluded.models,
                lotids = excluded.lotids
            """,
            insert_rows,
        )

        inserted_count = len(insert_rows)
        insert_rows.clear()

        return inserted_count

    @staticmethod
    def _build_slot_alarms(
            events: list[sqlite3.Row],
            target_dates: set[str] | None = None,
    ) -> list[tuple]:
        """
        Tạo tối đa một alarm cho mỗi slot trong mỗi ngày.

        Hai quy tắc được xét độc lập:

        1. Daily:
           Có từ FAIL_THRESHOLD FAIL trong cùng ngày,
           PASS được phép xen giữa.

        2. Consecutive:
           Có từ FAIL_THRESHOLD lần chạy FAIL liên tiếp.
           Khi đủ ngưỡng, lấy ngược toàn bộ chuỗi cho đến PASS.

        Daily và Consecutive chỉ được hợp nhất khi chúng
        tạo alarm trong cùng một alarm_date.

        Hai alarm khác ngày được phép sử dụng chung
        một dòng PRIME FAIL.
        """

        if not events:
            return []

        threshold = (
            AlarmRepository.FAIL_THRESHOLD
        )

        # Đếm FAIL riêng theo từng ngày và MODEL.
        daily_fail_indexes: dict[
            tuple[str, str],
            list[int],
        ] = {}

        # Các index FAIL thuộc chuỗi cùng MODEL đã đạt ngưỡng,
        # gom theo ngày mà chuỗi đạt/tiếp tục đạt ngưỡng.
        consecutive_indexes_by_date: dict[
            str,
            set[int],
        ] = {}

        # Đếm FAIL riêng theo MODEL trong chuỗi FAIL liên tục của slot.
        # FAIL của MODEL khác không ngắt chuỗi.
        # PASS của bất kỳ MODEL nào reset tất cả bộ đếm.
        run_fail_indexes_by_model: dict[
            str,
            list[int],
        ] = {}

        for index, event in enumerate(events):
            result = str(
                event["RESULT"] or ""
            ).strip().upper()

            event_model = str(
                event["MODEL"] or ""
            ).strip()

            # if result != "FAIL" or not event_model:
            #     # PASS, kết quả khác FAIL hoặc thiếu MODEL
            #     # đều kết thúc chuỗi liên tiếp.
            #     run_start_index = None
            #     run_model = None
            #     continue
            #
            # if (
            #         run_start_index is None
            #         or event_model != run_model
            # ):
            #     # FAIL đầu tiên hoặc đổi MODEL:
            #     # bắt đầu một chuỗi mới tại dòng hiện tại.
            #     run_start_index = index
            #     run_model = event_model
            if not event_model:
                # Không xác định được MODEL nên reset toàn bộ
                # để tránh nối nhầm chuỗi.
                run_fail_indexes_by_model.clear()
                continue

            if result != "FAIL":
                # PASS/kết quả khác FAIL ngắt toàn bộ chuỗi của slot,
                # bất kể MODEL của dòng đó.
                run_fail_indexes_by_model.clear()
                continue

            model_run_indexes = (
                run_fail_indexes_by_model.setdefault(
                    event_model,
                    [],
                )
            )

            model_run_indexes.append(index)

            event_date = str(
                event["DATE"]
            )

            # Nếu chỉ build một số ngày thì những FAIL thuộc
            # ngày khác chỉ đóng vai trò lịch sử cho chuỗi.
            if (
                    target_dates is not None
                    and event_date not in target_dates
            ):
                continue

            # daily_fail_indexes.setdefault(
            #     event_date,
            #     [],
            # ).append(index)
            daily_fail_indexes.setdefault(
                (event_date, event_model),
                [],
            ).append(index)

            if len(model_run_indexes) >= threshold:
                # Chỉ thêm FAIL của đúng MODEL.
                # Không dùng range vì giữa các FAIL có thể có MODEL khác.
                consecutive_indexes_by_date.setdefault(
                    event_date,
                    set(),
                ).update(model_run_indexes)

        # ========================================================
        # GOM ỨNG VIÊN THEO ALARM_DATE
        # ========================================================

        candidate_indexes_by_date: dict[
            str,
            set[int],
        ] = {}

        # Quy tắc Daily:
        # Chỉ lấy FAIL của MODEL tự đạt ngưỡng trong ngày.
        for (
                (alarm_date, _model),
                fail_indexes,
        ) in daily_fail_indexes.items():
            if len(fail_indexes) < threshold:
                continue

            candidate_indexes_by_date.setdefault(
                alarm_date,
                set(),
            ).update(
                fail_indexes
            )

        # Quy tắc Consecutive:
        # Lấy toàn bộ chuỗi FAIL từ run_start đến run_end.
        for (
                alarm_date,
                fail_indexes,
        ) in consecutive_indexes_by_date.items():
            candidate_indexes_by_date.setdefault(
                alarm_date,
                set(),
            ).update(fail_indexes)

        # ========================================================
        # TẠO DÒNG INSERT
        # ========================================================

        alarm_rows: list[tuple] = []

        for alarm_date in sorted(
                candidate_indexes_by_date
        ):
            candidate_indexes = (
                candidate_indexes_by_date[
                    alarm_date
                ]
            )

            if not candidate_indexes:
                continue

            ordered_indexes = sorted(
                candidate_indexes
            )

            group = [
                events[index]
                for index in ordered_indexes
            ]

            # Chỉ giữ dòng FAIL.
            # Về nguyên tắc các index phía trên đã là FAIL,
            # nhưng kiểm tra lại để tránh dữ liệu bất thường.
            group = [
                row
                for row in group
                if (
                        str(
                            row["RESULT"] or ""
                        ).strip().upper()
                        == "FAIL"
                )
            ]

            if len(group) < threshold:
                continue

            start_event = group[0]
            end_event = group[-1]

            alarm_rows.append(
                (
                    alarm_date,
                    str(end_event["EQP"]),
                    int(end_event["Chamber"]),
                    int(end_event["Slot"]),
                    int(start_event["id"]),
                    int(end_event["id"]),
                    (
                        f'{start_event["DATE"]} '
                        f'{start_event["TIME"]}'
                    ),
                    (
                        f'{end_event["DATE"]} '
                        f'{end_event["TIME"]}'
                    ),
                    sum(
                        int(row["QTY"] or 0)
                        for row in group
                    ),
                    AlarmRepository._join_unique(
                        row["SCRAPCODE"]
                        for row in group
                    ),
                    AlarmRepository._join_unique(
                        row["MODEL"]
                        for row in group
                    ),
                    AlarmRepository._join_unique(
                        row["LOTNO"]
                        for row in group
                    ),
                )
            )

        return alarm_rows

    @staticmethod
    def _join_unique(
            values: Iterable[object],
    ) -> str:
        """
        Nối giá trị khác rỗng, không lặp
        và giữ thứ tự xuất hiện.
        """

        seen: set[str] = set()
        result: list[str] = []

        for value in values:
            normalized = str(
                value or ""
            ).strip()

            if (
                    not normalized
                    or normalized in seen
            ):
                continue

            seen.add(normalized)
            result.append(normalized)

        return ", ".join(result)

    # def get_alarm_rows(
    #         self,
    #         date_from: str,
    #         date_to: str,
    #         selected_models: list[str] | None = None,
    # ) -> SlotFailAlarmResult:
    #     """
    #     Lấy alarm theo khoảng ngày và Model.
    #
    #     selected_models=[]:
    #         Người dùng bỏ chọn tất cả -> không có dữ liệu.
    #
    #     selected_models=None:
    #         Nơi gọi không sử dụng bộ lọc Model,
    #         ví dụ luồng gửi mail hiện tại.
    #     """
    #
    #     model_key = (
    #         None
    #         if selected_models is None
    #         else tuple(sorted(set(selected_models)))
    #     )
    #
    #     model_sql = ""
    #     params = [
    #         date_from,
    #         date_to,
    #     ]
    #
    #     if model_key is not None:
    #         # Danh sách rỗng: trả kết quả rỗng ngay,
    #         # không cần mở connection.
    #         if not model_key:
    #             return SlotFailAlarmResult(
    #                 date_from=date_from,
    #                 date_to=date_to,
    #                 rows=[],
    #                 selected_models=(),
    #             )
    #
    #         placeholders = ", ".join(
    #             "?" for _ in model_key
    #         )
    #
    #         # Mỗi alarm có một Model.
    #         # "models" là tên cột hiện có trong database.
    #         model_sql = (
    #             f"AND models IN ({placeholders})"
    #         )
    #
    #         params.extend(model_key)
    #
    #     connection = self._create_read_connection()
    #
    #     try:
    #         rows = connection.execute(
    #             f"""
    #             SELECT
    #                 alarm_date,
    #                 eqp,
    #                 chamber,
    #                 slot,
    #                 start_datetime,
    #                 end_datetime,
    #                 fail_qty,
    #                 scrap_codes,
    #                 models,
    #                 lotids, status, date_complete, engineer
    #
    #             FROM slot_fail_alarm
    #
    #             WHERE alarm_date BETWEEN ? AND ?
    #               {model_sql}
    #
    #             ORDER BY
    #                 alarm_date DESC,
    #                 end_datetime DESC,
    #                 eqp,
    #                 chamber,
    #                 slot
    #             """,
    #             params,
    #         ).fetchall()
    #
    #     finally:
    #         connection.close()
    #
    #     return SlotFailAlarmResult(
    #         date_from=date_from,
    #         date_to=date_to,
    #         selected_models=model_key,
    #         rows=[
    #             SlotFailAlarmRow(
    #                 alarm_date=str(
    #                     row["alarm_date"]
    #                 ),
    #                 eqp=str(row["eqp"]),
    #                 chamber=int(row["chamber"]),
    #                 slot=int(row["slot"]),
    #                 start_datetime=str(
    #                     row["start_datetime"]
    #                 ),
    #                 end_datetime=str(
    #                     row["end_datetime"]
    #                 ),
    #                 fail_qty=int(
    #                     row["fail_qty"]
    #                 ),
    #                 scrap_codes=str(
    #                     row["scrap_codes"] or ""
    #                 ),
    #                 models=str(
    #                     row["models"] or ""
    #                 ),
    #                 lotids=str(
    #                     row["lotids"] or ""
    #                 ),
    #                 status=row["status"],
    #                 date_complete=row["date_complete"],
    #                 engineer=row["engineer"],
    #             )
    #             for row in rows
    #         ],
    #     )
    def get_alarm_rows(
            self,
            date_from: str,
            date_to: str,
    ) -> SlotFailAlarmResult:
        """Lấy toàn bộ alarm trong khoảng ngày, không lọc Model."""

        params = [
            date_from,
            date_to,
        ]

        connection = self._create_read_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    alarm_date,
                    eqp,
                    chamber,
                    slot,
                    start_datetime,
                    end_datetime,
                    fail_qty,
                    scrap_codes,
                    models,
                    lotids,
                    status,
                    date_complete,
                    engineer

                FROM slot_fail_alarm

                WHERE alarm_date BETWEEN ? AND ?

                ORDER BY
                    alarm_date DESC,
                    end_datetime DESC,
                    eqp,
                    chamber,
                    slot
                """,
                params,
            ).fetchall()

        finally:
            connection.close()

        return SlotFailAlarmResult(
            date_from=date_from,
            date_to=date_to,
            rows=[
                SlotFailAlarmRow(
                    alarm_date=str(row["alarm_date"]),
                    eqp=str(row["eqp"]),
                    chamber=int(row["chamber"]),
                    slot=int(row["slot"]),
                    start_datetime=str(row["start_datetime"]),
                    end_datetime=str(row["end_datetime"]),
                    fail_qty=int(row["fail_qty"]),
                    scrap_codes=str(row["scrap_codes"] or ""),
                    models=str(row["models"] or ""),
                    lotids=str(row["lotids"] or ""),
                    status=row["status"],
                    date_complete=row["date_complete"],
                    engineer=row["engineer"],
                )
                for row in rows
            ],
        )

    def update_tracking(self, expected: SlotFailAlarmRow, field: str, value: str):
        """Return (latest row, conflict). No optimistic UI write or retry."""
        if field not in ("status", "engineer"):
            raise ValueError("Cột Alarm không được phép chỉnh sửa.")
        if field == "status" and value not in (
            "Chưa tiến hành", "Đang tiến hành", "Đã hoàn thành"
        ):
            raise ValueError("Status không hợp lệ.")
        connection = None
        try:
            connection = create_connection(self.database_path, busy_timeout_ms=0)
            connection.execute("BEGIN IMMEDIATE")
            key = (expected.alarm_date, expected.eqp, expected.chamber, expected.slot)
            row = connection.execute("""
                SELECT * FROM slot_fail_alarm
                WHERE alarm_date=? AND eqp=? AND chamber=? AND slot=?
            """, key).fetchone()
            if row is None:
                raise ValueError("Alarm không còn tồn tại. Vui lòng bấm Apply Filter.")
            latest = SlotFailAlarmRow(**{
                name: row[name] for name in SlotFailAlarmRow.__dataclass_fields__
            })
            old_values = (expected.status, expected.date_complete, expected.engineer)
            if (latest.status, latest.date_complete, latest.engineer) != old_values:
                connection.rollback()
                return latest, True
            if getattr(latest, field) != value:
                if field == "status":
                    complete = (datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                                if value == "Đã hoàn thành" else "")
                    latest = replace(latest, status=value, date_complete=complete)
                else:
                    latest = replace(latest, engineer=value)
                connection.execute("""
                    UPDATE slot_fail_alarm
                    SET status=?, date_complete=?, engineer=?
                    WHERE alarm_date=? AND eqp=? AND chamber=? AND slot=?
                      AND status=? AND date_complete=? AND engineer=?
                """, (latest.status, latest.date_complete, latest.engineer,
                      *key, *old_values))
            connection.commit()
            return latest, False
        except sqlite3.OperationalError as error:
            if (getattr(error, "sqlite_errorcode", 0) & 255) in (
                sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED
            ) or "locked" in str(error).lower():
                raise ValueError(
                    "Không thể lưu thay đổi vì database đang được người dùng khác "
                    "cập nhật. Vui lòng thử lại sau."
                ) from error
            raise
        finally:
            if connection is not None:
                if connection.in_transaction:
                    connection.rollback()
                connection.close()

    def get_slot_fail_history(
            self,
            eqp: str,
            chamber: int,
            slot: int,
    ) -> SlotFailHistoryResult:
        """
        Lấy toàn bộ FAIL của một slot,
        không phụ thuộc Tier.
        """

        connection = self._create_read_connection()

        try:
            rows = connection.execute(
                """
                SELECT
                    DATE,
                    TIME,
                    MODEL,
                    LOTNO,
                    SCRAPCODE,
                    QTY

                FROM prime_data

                WHERE EQP = ?
                  AND Chamber = ?
                  AND Slot = ?
                  AND RESULT = 'FAIL'

                ORDER BY
                    DATE DESC,
                    TIME DESC,
                    id DESC
                """,
                (
                    eqp,
                    chamber,
                    slot,
                ),
            ).fetchall()

        finally:
            connection.close()

        return SlotFailHistoryResult(
            eqp=eqp,
            chamber=chamber,
            slot=slot,
            rows=[
                SlotFailHistoryRow(
                    date=str(row["DATE"]),
                    time=str(row["TIME"]),
                    model=str(
                        row["MODEL"] or ""
                    ),
                    lotid=str(
                        row["LOTNO"] or ""
                    ),
                    scrap=str(
                        row["SCRAPCODE"] or ""
                    ),
                    fail_qty=int(
                        row["QTY"] or 0
                    ),
                )
                for row in rows
            ],
        )

    def _create_read_connection(
            self,
    ) -> sqlite3.Connection:
        """Tạo connection cho truy vấn worker."""

        if self.database_path is None:
            raise ValueError(
                "database_path chưa được cấu hình."
            )

        return create_connection(
            self.database_path
        )
