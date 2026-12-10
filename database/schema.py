# from datetime import datetime
# from pathlib import Path
# from typing import Union
#
# from database.connection import create_connection
#
#
#
# SCHEMA_VERSION = 14
# AUTO_SEND_MAIL_SCHEMA_VERSION = 12
# FILTER_CACHE_SCHEMA_VERSION = 4
# IMPORT_STATUS_SCHEMA_VERSION = 5
# AUTO_IMPORT_SCHEMA_VERSION = 6
# MAIL_PARTY_SCHEMA_VERSION = 7
# MAIL_CREDENTIAL_SCHEMA_VERSION = 8
# MAIL_TEMPLATE_SCHEMA_VERSION = 9
# MAIL_SEND_SCHEMA_VERSION = 10
# MAIL_HISTORY_SCHEMA_VERSION = 11
# ALARM_TRACKING_SCHEMA_VERSION = 13
# ALARM_STATUS_SCHEMA_VERSION = 14
#
#
# CREATE_SCHEMA_VERSION_TABLE = """
# CREATE TABLE IF NOT EXISTS schema_version (
#     version INTEGER PRIMARY KEY,
#     applied_at TEXT NOT NULL,
#     description TEXT NOT NULL
# )
# """
#
#
# CREATE_PRIME_DATA_TABLE = """
# CREATE TABLE IF NOT EXISTS prime_data (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     DATE TEXT NOT NULL
#         CHECK (
#             length(DATE) = 8
#             AND DATE NOT GLOB '*[^0-9]*'
#         ),
#
#     TIME TEXT NOT NULL
#         CHECK (
#             length(TIME) = 8
#             AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
#             AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
#         ),
#
#     PARTNO TEXT NOT NULL,
#
#     LOTNO TEXT,
#
#     INTERFACE TEXT,
#
#     RESULT TEXT NOT NULL
#         CHECK (RESULT IN ('PASS', 'FAIL')),
#
#     SCRAPCODE TEXT,
#
#     QTY INTEGER NOT NULL DEFAULT 1
#         CHECK (
#             typeof(QTY) = 'integer'
#             AND QTY = 1
#         ),
#
#     EQP TEXT NOT NULL
#         CHECK (length(EQP) = 7),
#
#     Chamber INTEGER NOT NULL
#         CHECK (Chamber IN (1, 2)),
#
#     Slot INTEGER NOT NULL
#         CHECK (
#             typeof(Slot) = 'integer'
#             AND Slot BETWEEN 1 AND 240
#         ),
#
#     MODEL TEXT NOT NULL
#         CHECK (length(MODEL) = 5),
#
#      TIER TEXT,
#
#     CHECK (
#         (
#             Slot BETWEEN 1 AND 120
#             AND Chamber = 1
#         )
#         OR
#         (
#             Slot BETWEEN 121 AND 240
#             AND Chamber = 2
#         )
#     )
# )
# """
#
#
# CREATE_CUM_DATA_TABLE = """
# CREATE TABLE IF NOT EXISTS cum_data (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     DATE TEXT NOT NULL
#         CHECK (
#             length(DATE) = 8
#             AND DATE NOT GLOB '*[^0-9]*'
#         ),
#
#     TIME TEXT NOT NULL
#         CHECK (
#             length(TIME) = 8
#             AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
#             AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
#         ),
#
#     LOTID TEXT,
#
#     PRODUCT TEXT NOT NULL,
#
#     EQPID TEXT NOT NULL,
#
#     INQTY INTEGER NOT NULL
#         CHECK (
#             typeof(INQTY) = 'integer'
#             AND INQTY >= 0
#         ),
#
#     OUTQTY INTEGER NOT NULL
#         CHECK (
#             typeof(OUTQTY) = 'integer'
#             AND OUTQTY >= 0
#         ),
#
#     FAILQTY INTEGER NOT NULL
#         CHECK (
#             typeof(FAILQTY) = 'integer'
#             AND FAILQTY >= 0
#         ),
#
#     YIELD REAL NOT NULL
#         CHECK (
#             typeof(YIELD) IN ('integer', 'real')
#         ),
#
#     SCRAP TEXT NOT NULL DEFAULT '',
#
#     MODEL TEXT NOT NULL
#         CHECK (length(MODEL) = 5),
#
#     TIER TEXT NOT NULL
# )
# """
#
#
# CREATE_CUM_SCRAP_DETAIL_TABLE = """
# CREATE TABLE IF NOT EXISTS cum_scrap_detail (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     cum_data_id INTEGER NOT NULL,
#
#     scrap_code TEXT NOT NULL
#         CHECK (
#             length(scrap_code) = 4
#             AND scrap_code NOT GLOB '*[^0-9]*'
#         ),
#
#     qty INTEGER NOT NULL
#         CHECK (
#             typeof(qty) = 'integer'
#             AND qty BETWEEN 1 AND 99
#         ),
#
#     FOREIGN KEY (cum_data_id)
#         REFERENCES cum_data(id)
#         ON DELETE CASCADE,
#
#     UNIQUE (
#         cum_data_id,
#         scrap_code
#     )
# )
# """
# CREATE_SLOT_FAIL_ALARM_TABLE = """
# CREATE TABLE IF NOT EXISTS slot_fail_alarm (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     alarm_date TEXT NOT NULL
#         CHECK (
#             length(alarm_date) = 8
#             AND alarm_date NOT GLOB '*[^0-9]*'
#         ),
#
#     eqp TEXT NOT NULL,
#
#     chamber INTEGER NOT NULL
#         CHECK (chamber IN (1, 2)),
#
#     slot INTEGER NOT NULL
#         CHECK (slot BETWEEN 1 AND 240),
#
#     start_prime_id INTEGER NOT NULL,
#     end_prime_id INTEGER NOT NULL,
#
#     start_datetime TEXT NOT NULL,
#     end_datetime TEXT NOT NULL,
#
#     fail_qty INTEGER NOT NULL
#         CHECK (fail_qty >= 2),
#
#     scrap_codes TEXT NOT NULL DEFAULT '',
#     models TEXT NOT NULL DEFAULT '',
#     lotids TEXT NOT NULL DEFAULT '',
#
#     UNIQUE (
#         eqp,
#         chamber,
#         slot,
#         start_prime_id,
#         end_prime_id
#     )
# )
# """
# CREATE_IMPORT_LOCK_TABLE = """
# CREATE TABLE IF NOT EXISTS import_lock (
#     lock_name TEXT PRIMARY KEY
#         CHECK (lock_name = 'GLOBAL_IMPORT_LOCK'),
#
#     batch_id TEXT NOT NULL,
#
#     import_type TEXT NOT NULL
#         CHECK (import_type IN ('PRIME', 'CUM')),
#
#     file_name TEXT NOT NULL,
#
#     machine_name TEXT NOT NULL,
#
#     windows_user TEXT NOT NULL,
#
#     process_id INTEGER NOT NULL,
#
#     acquired_at TEXT NOT NULL,
#
#     heartbeat_at TEXT NOT NULL,
#
#     expires_at TEXT NOT NULL
# )
# """
# CREATE_DATA_IMPORT_STATUS_TABLE = """
# CREATE TABLE IF NOT EXISTS data_import_status (
#     data_type TEXT NOT NULL
#         CHECK (data_type IN ('PRIME', 'CUM')),
#
#     data_date TEXT NOT NULL
#         CHECK (
#             length(data_date) = 8
#             AND data_date NOT GLOB '*[^0-9]*'
#         ),
#
#     load_time TEXT NOT NULL,
#
#     PRIMARY KEY (
#         data_type,
#         data_date
#     )
# ) WITHOUT ROWID
# """
# CREATE_AUTO_IMPORT_SCHEDULER_TABLE = """
# CREATE TABLE IF NOT EXISTS auto_import_scheduler (
#     id INTEGER PRIMARY KEY
#         CHECK (id = 1),
#
#     enable_auto_import INTEGER NOT NULL DEFAULT 0
#         CHECK (enable_auto_import IN (0, 1)),
#
#     import_time TEXT NOT NULL DEFAULT '03:00'
#         CHECK (
#             length(import_time) = 5
#             AND import_time GLOB '[0-2][0-9]:[0-5][0-9]'
#             AND CAST(substr(import_time, 1, 2) AS INTEGER)
#                 BETWEEN 0 AND 23
#         ),
#
#     log_folder TEXT NOT NULL DEFAULT '',
#
#     last_import_date TEXT
#         CHECK (
#             last_import_date IS NULL
#             OR (
#                 length(last_import_date) = 8
#                 AND last_import_date NOT GLOB '*[^0-9]*'
#             )
#         )
# )
# """
# CREATE_MAIL_SENDER_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_sender (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     user_id TEXT NOT NULL
#         COLLATE NOCASE,
#
#     display_name TEXT NOT NULL,
#
#     password TEXT NOT NULL,
#
#     enabled INTEGER NOT NULL DEFAULT 0
#         CHECK (enabled IN (0, 1)),
#
#     created_at TEXT NOT NULL,
#     updated_at TEXT NOT NULL,
#
#     UNIQUE (user_id)
# )
# """
#
#
# CREATE_MAIL_RECIPIENT_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_recipient (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     user_id TEXT NOT NULL
#         COLLATE NOCASE,
#
#     display_name TEXT NOT NULL,
#
#     recipient_type TEXT NOT NULL DEFAULT 'NONE'
#         CHECK (
#             recipient_type IN (
#                 'RECEIVER',
#                 'CC',
#                 'NONE'
#             )
#         ),
#
#     created_at TEXT NOT NULL,
#     updated_at TEXT NOT NULL,
#
#     UNIQUE (user_id)
# )
# """
# CREATE_MAIL_TEMPLATE_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_template (
#     id INTEGER PRIMARY KEY
#         CHECK (id = 1),
#
#     subject TEXT NOT NULL
#         CHECK (length(trim(subject)) > 0),
#
#     heading TEXT NOT NULL DEFAULT '',
#
#     closing TEXT NOT NULL DEFAULT ''
# )
# """
# CREATE_MAIL_SLOT_SEND_HISTORY_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_slot_send_history (
#     alarm_date TEXT NOT NULL
#         CHECK (
#             length(alarm_date) = 8
#             AND alarm_date NOT GLOB '*[^0-9]*'
#         ),
#
#     eqp TEXT NOT NULL,
#
#     slot INTEGER NOT NULL
#         CHECK (
#             typeof(slot) = 'integer'
#             AND slot BETWEEN 1 AND 240
#         ),
#
#     sent_at TEXT NOT NULL,
#
#     PRIMARY KEY (
#         alarm_date,
#         eqp,
#         slot
#     )
# ) WITHOUT ROWID
# """
#
#
# CREATE_MAIL_SEND_LOCK_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_send_lock (
#     id INTEGER PRIMARY KEY
#         CHECK (id = 1),
#
#     lock_token TEXT NOT NULL,
#
#     expires_at TEXT NOT NULL
# )
# """
# CREATE_MAIL_SEND_HISTORY_TABLE = """
# CREATE TABLE IF NOT EXISTS mail_send_history (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#     alarm_date TEXT NOT NULL
#         CHECK (
#             length(alarm_date) = 8
#             AND alarm_date NOT GLOB '*[^0-9]*'
#         ),
#
#     sent_at TEXT NOT NULL,
#
#     sender TEXT NOT NULL,
#
#     receivers TEXT NOT NULL,
#
#     cc TEXT NOT NULL DEFAULT '',
#
#     result TEXT NOT NULL DEFAULT 'Success'
#         CHECK (result = 'Success'),
#
#     subject TEXT NOT NULL,
#
#     html_content TEXT NOT NULL
# )
# """
# CREATE_AUTO_SEND_MAIL_SCHEDULER_TABLE = """
# CREATE TABLE IF NOT EXISTS auto_send_mail_scheduler (
#     id INTEGER PRIMARY KEY
#         CHECK (id = 1),
#
#     enable_auto_send INTEGER NOT NULL DEFAULT 0
#         CHECK (enable_auto_send IN (0, 1)),
#
#     send_time TEXT NOT NULL DEFAULT '08:00'
#         CHECK (
#             length(send_time) = 5
#             AND send_time GLOB '[0-2][0-9]:[0-5][0-9]'
#             AND CAST(
#                 substr(send_time, 1, 2)
#                 AS INTEGER
#             ) BETWEEN 0 AND 23
#         )
# )
# """
# CREATE_FILTER_EQP_OPTION_TABLE = """
# CREATE TABLE IF NOT EXISTS filter_eqp_option (
#     eqp TEXT PRIMARY KEY,
#     row_count INTEGER NOT NULL
#         CHECK (row_count >= 0)
# )
# """
#
#
# CREATE_FILTER_CHAMBER_OPTION_TABLE = """
# CREATE TABLE IF NOT EXISTS filter_chamber_option (
#     chamber INTEGER PRIMARY KEY
#         CHECK (chamber IN (1, 2)),
#
#     row_count INTEGER NOT NULL
#         CHECK (row_count >= 0)
# )
# """
#
#
# CREATE_FILTER_SCRAP_CODE_OPTION_TABLE = """
# CREATE TABLE IF NOT EXISTS filter_scrap_code_option (
#     scrap_code TEXT PRIMARY KEY,
#
#     prime_row_count INTEGER NOT NULL DEFAULT 0
#         CHECK (prime_row_count >= 0),
#
#     cum_row_count INTEGER NOT NULL DEFAULT 0
#         CHECK (cum_row_count >= 0)
# )
# """
# CREATE_FILTER_MODEL_OPTION_TABLE = """
# CREATE TABLE IF NOT EXISTS filter_model_option (
#     model TEXT PRIMARY KEY,
#
#     row_count INTEGER NOT NULL
#         CHECK (row_count >= 0)
# )
# """
# CREATE_INDEXES = (
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_date
#     ON prime_data (DATE)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_date
#     ON cum_data (DATE)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_scrap_detail_code
#     ON cum_scrap_detail (
#         scrap_code,
#         cum_data_id
#     )
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_date_tier
#     ON prime_data (DATE, TIER)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_date_lotno
#     ON prime_data (DATE, LOTNO)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_date_tier
#     ON cum_data (DATE, TIER)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_date_lotid_tier
#     ON cum_data (DATE, LOTID, TIER)
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_eqpid_date_tier
#     ON cum_data (
#         EQPID,
#         DATE,
#         TIER
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_eqp_date_tier
#     ON prime_data (
#         EQP,
#         DATE,
#         TIER
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_result
#     ON prime_data (
#         TIER,
#         DATE,
#         EQP,
#         RESULT
#     )
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_scrap_fail
#     ON prime_data (
#         TIER,
#         DATE,
#         EQP,
#         SCRAPCODE
#     )
#     WHERE RESULT = 'FAIL'
#       AND SCRAPCODE <> ''
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_tier_date_eqpid_qty
#     ON cum_data (
#         TIER,
#         DATE,
#         EQPID,
#         INQTY,
#         OUTQTY
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_yield_slot_scrap_cover
#     ON prime_data (
#         EQP,
#         Chamber,
#         TIER,
#         DATE,
#         Slot,
#         RESULT,
#         SCRAPCODE
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_model_result
#     ON prime_data (
#         TIER,
#         DATE,
#         EQP,
#         MODEL,
#         RESULT
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_model_scrap_cover
#     ON prime_data (
#         TIER,
#         DATE,
#         MODEL,
#         SCRAPCODE,
#         RESULT
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_import_match
#     ON prime_data (
#         DATE,
#         EQP,
#         TIME,
#         Slot
#     )
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_date_lotid_tier
#     ON cum_data (DATE, LOTID, TIER)
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_cum_data_lotid_date_tier
#     ON cum_data (LOTID, DATE, TIER)
#     """,
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_alarm_event_order
#     ON prime_data (
#         EQP,
#         Chamber,
#         Slot,
#         DATE,
#         TIME,
#         id
#     )
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_prime_fail_history
#     ON prime_data (
#         EQP,
#         Chamber,
#         Slot,
#         DATE,
#         TIME
#     )
#     WHERE RESULT = 'FAIL'
#       AND TIER IS NOT NULL
#       AND TIER <> '2'
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS idx_slot_fail_alarm_date
#     ON slot_fail_alarm (
#         alarm_date,
#         end_datetime
#     )
#     """,
#     """
#     CREATE UNIQUE INDEX IF NOT EXISTS
#     ux_mail_sender_single_enabled
#     ON mail_sender (enabled)
#     WHERE enabled = 1
#     """,
#
#     """
#     CREATE INDEX IF NOT EXISTS
#     idx_mail_recipient_type
#     ON mail_recipient (
#         recipient_type,
#         display_name
#     )
#     """,
# )
#
#
# def initialize_database(
#     database_path: Union[str, Path],
# ) -> None:
#     """
#     Tạo database và các bảng nếu chưa tồn tại.
#
#     Hàm có thể được gọi lại nhiều lần mà không xóa dữ liệu cũ.
#     """
#
#     connection = create_connection(database_path)
#
#     try:
#         # Khóa ghi trước khi thay đổi schema.
#         connection.execute("BEGIN IMMEDIATE")
#
#         connection.execute(
#             CREATE_SCHEMA_VERSION_TABLE
#         )
#
#         connection.execute(
#             CREATE_PRIME_DATA_TABLE
#         )
#
#         connection.execute(
#             CREATE_CUM_DATA_TABLE
#         )
#
#         connection.execute(
#             CREATE_CUM_SCRAP_DETAIL_TABLE
#         )
#
#         # Phải tạo bảng Alarm trước khi chạy CREATE_INDEXES.
#         connection.execute(
#             CREATE_SLOT_FAIL_ALARM_TABLE
#         )
#
#         connection.execute(
#             CREATE_IMPORT_LOCK_TABLE
#         )
#         connection.execute(
#             CREATE_DATA_IMPORT_STATUS_TABLE
#         )
#         connection.execute(
#             CREATE_AUTO_IMPORT_SCHEDULER_TABLE
#         )
#         connection.execute(
#             CREATE_MAIL_SENDER_TABLE
#         )
#
#         connection.execute(
#             CREATE_MAIL_RECIPIENT_TABLE
#         )
#         connection.execute(
#             CREATE_MAIL_TEMPLATE_TABLE
#         )
#         connection.execute(
#             CREATE_MAIL_SLOT_SEND_HISTORY_TABLE
#         )
#
#         connection.execute(
#             CREATE_MAIL_SEND_LOCK_TABLE
#         )
#         connection.execute(
#             CREATE_MAIL_SEND_HISTORY_TABLE
#         )
#         connection.execute(
#             CREATE_AUTO_SEND_MAIL_SCHEDULER_TABLE
#         )
#
#         connection.execute(
#             """
#             INSERT OR IGNORE INTO mail_template (
#                 id,
#                 subject,
#                 heading,
#                 closing
#             )
#             VALUES (?, ?, ?, ?)
#             """,
#             (
#                 1,
#                 "KTSP SSD gửi bộ phận KTTB",
#                 (
#                     "KTSP SSD nhờ KTTB "
#                     "kiểm tra các slot sau"
#                 ),
#                 "",
#             ),
#         )
#         connection.execute(
#             """
#             INSERT OR IGNORE INTO auto_send_mail_scheduler (
#                 id,
#                 enable_auto_send,
#                 send_time
#             )
#             VALUES (1, 0, '07:00')
#             """
#         )
#
#         connection.execute(
#             """
#             INSERT OR IGNORE INTO auto_import_scheduler (
#                 id,
#                 enable_auto_import,
#                 import_time,
#                 log_folder,
#                 last_import_date
#             )
#             VALUES (1, 0, '03:00', '', NULL)
#             """
#         )
#         connection.execute(
#             CREATE_FILTER_EQP_OPTION_TABLE
#         )
#
#         connection.execute(
#             CREATE_FILTER_CHAMBER_OPTION_TABLE
#         )
#
#         connection.execute(
#             CREATE_FILTER_SCRAP_CODE_OPTION_TABLE
#         )
#         connection.execute(
#             CREATE_FILTER_MODEL_OPTION_TABLE
#         )
#
#         for sql in CREATE_INDEXES:
#             connection.execute(sql)
#
#         # _apply_filter_option_cache_migration(
#         #     connection
#         # )
#         _apply_schema_migrations(
#             connection
#         )
#
#         connection.commit()
#
#     except Exception:
#         connection.rollback()
#         raise
#
#     finally:
#         connection.close()
#
# # def _apply_filter_option_cache_migration(
# #     connection,
# # ) -> None:
# #     """
# #     Migration version 3.
# #
# #     Chỉ rebuild cache một lần khi nâng từ schema cũ.
# #     Các lần mở app sau không quét lại bảng dữ liệu lớn.
# #     """
# #
# #     row = connection.execute(
# #         """
# #         SELECT COALESCE(MAX(version), 0)
# #         FROM schema_version
# #         """
# #     ).fetchone()
# #
# #     current_version = row[0]
# #
# #     if current_version >= SCHEMA_VERSION:
# #         return
# #
# #     _rebuild_filter_option_cache(
# #         connection
# #     )
# #
# #     connection.execute(
# #         """
# #         INSERT INTO schema_version (
# #             version,
# #             applied_at,
# #             description
# #         )
# #         VALUES (?, ?, ?)
# #         """,
# #         (
# #             SCHEMA_VERSION,
# #             datetime.now().strftime(
# #                 "%Y-%m-%d %H:%M:%S"
# #             ),
# #             (
# #                 "Add filter option cache tables "
# #                 "and rebuild existing options"
# #             ),
# #         ),
# #     )
# # def _apply_schema_migrations(
# #     connection,
# # ) -> None:
# #     """
# #     Áp dụng migration còn thiếu theo đúng phiên bản.
# #
# #     Cache filter chỉ được rebuild khi database cũ hơn version 4.
# #     Việc thêm metadata import ở version 5 không quét lại
# #     prime_data hoặc cum_data nên không làm chậm lúc mở app.
# #     """
# #
# #     row = connection.execute(
# #         """
# #         SELECT COALESCE(MAX(version), 0)
# #         FROM schema_version
# #         """
# #     ).fetchone()
# #
# #     current_version = row[0]
# #
# #     if current_version < FILTER_CACHE_SCHEMA_VERSION:
# #         _rebuild_filter_option_cache(
# #             connection
# #         )
# #
# #         connection.execute(
# #             """
# #             INSERT INTO schema_version (
# #                 version,
# #                 applied_at,
# #                 description
# #             )
# #             VALUES (?, ?, ?)
# #             """,
# #             (
# #                 FILTER_CACHE_SCHEMA_VERSION,
# #                 datetime.now().strftime(
# #                     "%Y-%m-%d %H:%M:%S"
# #                 ),
# #                 (
# #                     "Add filter option cache tables "
# #                     "and rebuild existing options"
# #                 ),
# #             ),
# #         )
# #
# #         current_version = FILTER_CACHE_SCHEMA_VERSION
# #
# #     if current_version < SCHEMA_VERSION:
# #         connection.execute(
# #             """
# #             INSERT INTO schema_version (
# #                 version,
# #                 applied_at,
# #                 description
# #             )
# #             VALUES (?, ?, ?)
# #             """,
# #             (
# #                 SCHEMA_VERSION,
# #                 datetime.now().strftime(
# #                     "%Y-%m-%d %H:%M:%S"
# #                 ),
# #                 "Add data import status metadata table",
# #             ),
# #         )
# def _apply_schema_migrations(
#     connection,
# ) -> None:
#     """
#     Áp dụng migration còn thiếu theo đúng phiên bản.
#
#     Cache filter chỉ được rebuild khi database cũ hơn version 4.
#     Version 5 thêm metadata import và version 6 thêm cấu hình
#     Auto Import; cả hai đều không quét bảng dữ liệu lớn.
#     """
#
#     row = connection.execute(
#         """
#         SELECT COALESCE(MAX(version), 0)
#         FROM schema_version
#         """
#     ).fetchone()
#
#     current_version = row[0]
#
#     if current_version < FILTER_CACHE_SCHEMA_VERSION:
#         _rebuild_filter_option_cache(
#             connection
#         )
#
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 FILTER_CACHE_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add filter option cache tables "
#                     "and rebuild existing options"
#                 ),
#             ),
#         )
#
#         current_version = (
#             FILTER_CACHE_SCHEMA_VERSION
#         )
#
#     if current_version < IMPORT_STATUS_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 IMPORT_STATUS_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add data import status "
#                     "metadata table"
#                 ),
#             ),
#         )
#
#         current_version = (
#             IMPORT_STATUS_SCHEMA_VERSION
#         )
#
#     if current_version < AUTO_IMPORT_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 AUTO_IMPORT_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add auto import scheduler "
#                     "configuration table"
#                 ),
#             ),
#         )
#
#         current_version = (
#             AUTO_IMPORT_SCHEMA_VERSION
#         )
#
#     if current_version < MAIL_PARTY_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 MAIL_PARTY_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add mail sender and "
#                     "mail recipient tables"
#                 ),
#             ),
#         )
#
#         current_version = (
#             MAIL_PARTY_SCHEMA_VERSION
#         )
#
#     if (
#             current_version
#             < MAIL_CREDENTIAL_SCHEMA_VERSION
#     ):
#         _migrate_mail_configuration_v8(
#             connection
#         )
#
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 MAIL_CREDENTIAL_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add sender password and remove "
#                     "recipient department"
#                 ),
#             ),
#         )
#
#         current_version = (
#             MAIL_CREDENTIAL_SCHEMA_VERSION
#         )
#
#     if current_version < MAIL_TEMPLATE_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 MAIL_TEMPLATE_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 "Add mail template table",
#             ),
#         )
#
#         current_version = (
#             MAIL_TEMPLATE_SCHEMA_VERSION
#         )
#
#     if current_version < MAIL_SEND_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 MAIL_SEND_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 "Add mail slot send history table",
#             ),
#         )
#
#         current_version = (
#             MAIL_SEND_SCHEMA_VERSION
#         )
#
#     if current_version < MAIL_HISTORY_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 MAIL_HISTORY_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 "Add successful mail history table",
#             ),
#         )
#
#         current_version = (
#             MAIL_HISTORY_SCHEMA_VERSION
#         )
#
#     if current_version < AUTO_SEND_MAIL_SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 AUTO_SEND_MAIL_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 "Add auto send mail scheduler table",
#             ),
#         )
#     if current_version < ALARM_TRACKING_SCHEMA_VERSION:
#         _migrate_alarm_tracking_v13(connection)
#         connection.execute(
#             "INSERT INTO schema_version VALUES (?, ?, ?)",
#             (ALARM_TRACKING_SCHEMA_VERSION,
#              datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#              "Add alarm status, completion datetime and engineer"),
#         )
#
#         current_version = ALARM_TRACKING_SCHEMA_VERSION
#
#     if current_version < ALARM_STATUS_SCHEMA_VERSION:
#         _migrate_alarm_status_v14(connection)
#         connection.execute(
#             "INSERT INTO schema_version VALUES (?, ?, ?)",
#             (ALARM_STATUS_SCHEMA_VERSION,
#              datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#              "Rename completed alarm status"),
#         )
#
#
# def _migrate_alarm_tracking_v13(connection) -> None:
#     duplicate = connection.execute("""
#         SELECT alarm_date, eqp, chamber, slot, COUNT(*) AS qty
#         FROM slot_fail_alarm
#         GROUP BY alarm_date, eqp, chamber, slot
#         HAVING COUNT(*) > 1 LIMIT 1
#     """).fetchone()
#     if duplicate is not None:
#         raise ValueError(
#             "Không thể nâng cấp Alarm: trùng khóa ngày/EQP/chamber/slot: "
#             f"{tuple(duplicate)}. Dữ liệu được giữ nguyên; cần kiểm tra khóa trùng."
#         )
#     columns = {row["name"] for row in connection.execute(
#         "PRAGMA table_info(slot_fail_alarm)"
#     )}
#     additions = {
#         "status": "TEXT NOT NULL DEFAULT 'Chưa tiến hành' "
#                   "CHECK (status IN ('Chưa tiến hành', 'Đang tiến hành', 'Đã hoàn thành'))",
#         "date_complete": "TEXT NOT NULL DEFAULT ''",
#         "engineer": "TEXT NOT NULL DEFAULT ''",
#     }
#     for name, definition in additions.items():
#         if name not in columns:
#             connection.execute(
#                 f"ALTER TABLE slot_fail_alarm ADD COLUMN {name} {definition}"
#             )
#     connection.execute("""
#         CREATE UNIQUE INDEX IF NOT EXISTS ux_alarm_day_slot
#         ON slot_fail_alarm (alarm_date, eqp, chamber, slot)
#     """)
#
#
# def _migrate_alarm_status_v14(connection) -> None:
#     """
#     Đổi status Đã tiến hành thành Đã hoàn thành.
#
#     SQLite không hỗ trợ sửa CHECK constraint trực tiếp nên phải
#     tạo lại bảng. Toàn bộ dữ liệu Alarm và ID hiện có được giữ nguyên.
#     """
#
#     connection.execute("""
#         ALTER TABLE slot_fail_alarm
#         RENAME TO slot_fail_alarm_v13
#     """)
#
#     connection.execute("""
#         CREATE TABLE slot_fail_alarm (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#             alarm_date TEXT NOT NULL
#                 CHECK (
#                     length(alarm_date) = 8
#                     AND alarm_date NOT GLOB '*[^0-9]*'
#                 ),
#
#             eqp TEXT NOT NULL,
#
#             chamber INTEGER NOT NULL
#                 CHECK (chamber IN (1, 2)),
#
#             slot INTEGER NOT NULL
#                 CHECK (slot BETWEEN 1 AND 240),
#
#             start_prime_id INTEGER NOT NULL,
#             end_prime_id INTEGER NOT NULL,
#
#             start_datetime TEXT NOT NULL,
#             end_datetime TEXT NOT NULL,
#
#             fail_qty INTEGER NOT NULL
#                 CHECK (fail_qty >= 2),
#
#             scrap_codes TEXT NOT NULL DEFAULT '',
#             models TEXT NOT NULL DEFAULT '',
#             lotids TEXT NOT NULL DEFAULT '',
#
#             status TEXT NOT NULL DEFAULT 'Chưa tiến hành'
#                 CHECK (
#                     status IN (
#                         'Chưa tiến hành',
#                         'Đang tiến hành',
#                         'Đã hoàn thành'
#                     )
#                 ),
#
#             date_complete TEXT NOT NULL DEFAULT '',
#             engineer TEXT NOT NULL DEFAULT '',
#
#             UNIQUE (
#                 eqp,
#                 chamber,
#                 slot,
#                 start_prime_id,
#                 end_prime_id
#             )
#         )
#     """)
#
#     connection.execute("""
#         INSERT INTO slot_fail_alarm (
#             id,
#             alarm_date,
#             eqp,
#             chamber,
#             slot,
#             start_prime_id,
#             end_prime_id,
#             start_datetime,
#             end_datetime,
#             fail_qty,
#             scrap_codes,
#             models,
#             lotids,
#             status,
#             date_complete,
#             engineer
#         )
#         SELECT
#             id,
#             alarm_date,
#             eqp,
#             chamber,
#             slot,
#             start_prime_id,
#             end_prime_id,
#             start_datetime,
#             end_datetime,
#             fail_qty,
#             scrap_codes,
#             models,
#             lotids,
#             CASE
#                 WHEN status = 'Đã tiến hành'
#                     THEN 'Đã hoàn thành'
#                 ELSE status
#             END,
#             date_complete,
#             engineer
#         FROM slot_fail_alarm_v13
#     """)
#
#     connection.execute("""
#         DROP TABLE slot_fail_alarm_v13
#     """)
#
#     connection.execute("""
#         CREATE INDEX IF NOT EXISTS idx_slot_fail_alarm_date
#         ON slot_fail_alarm (
#             alarm_date,
#             end_datetime
#         )
#     """)
#
#     connection.execute("""
#         CREATE UNIQUE INDEX IF NOT EXISTS ux_alarm_day_slot
#         ON slot_fail_alarm (
#             alarm_date,
#             eqp,
#             chamber,
#             slot
#         )
#     """)
#
#
# def _migrate_mail_configuration_v8(
#     connection,
# ) -> None:
#     """
#     Thêm password cho Sender và loại bỏ
#     department khỏi bảng Receiver.
#
#     Dữ liệu Sender/Receiver hiện tại được giữ lại.
#     """
#
#     sender_columns = {
#         str(row["name"])
#         for row in connection.execute(
#             "PRAGMA table_info(mail_sender)"
#         ).fetchall()
#     }
#
#     if "password" not in sender_columns:
#         connection.execute(
#             """
#             ALTER TABLE mail_sender
#             ADD COLUMN password TEXT
#                 NOT NULL DEFAULT ''
#             """
#         )
#
#     recipient_columns = {
#         str(row["name"])
#         for row in connection.execute(
#             "PRAGMA table_info(mail_recipient)"
#         ).fetchall()
#     }
#
#     if "department" not in recipient_columns:
#         return
#
#     connection.execute(
#         """
#         DROP TABLE IF EXISTS mail_recipient_v8
#         """
#     )
#
#     connection.execute(
#         """
#         CREATE TABLE mail_recipient_v8 (
#             id INTEGER PRIMARY KEY AUTOINCREMENT,
#
#             user_id TEXT NOT NULL
#                 COLLATE NOCASE,
#
#             display_name TEXT NOT NULL,
#
#             recipient_type TEXT NOT NULL
#                 DEFAULT 'NONE'
#                 CHECK (
#                     recipient_type IN (
#                         'RECEIVER',
#                         'CC',
#                         'NONE'
#                     )
#                 ),
#
#             created_at TEXT NOT NULL,
#             updated_at TEXT NOT NULL,
#
#             UNIQUE (user_id)
#         )
#         """
#     )
#
#     connection.execute(
#         """
#         INSERT INTO mail_recipient_v8 (
#             id,
#             user_id,
#             display_name,
#             recipient_type,
#             created_at,
#             updated_at
#         )
#         SELECT
#             id,
#             user_id,
#             display_name,
#             recipient_type,
#             created_at,
#             updated_at
#         FROM mail_recipient
#         """
#     )
#
#     connection.execute(
#         """
#         DROP TABLE mail_recipient
#         """
#     )
#
#     connection.execute(
#         """
#         ALTER TABLE mail_recipient_v8
#         RENAME TO mail_recipient
#         """
#     )
#
#     # Index cũ bị xóa theo bảng cũ,
#     # vì vậy phải tạo lại sau migration.
#     connection.execute(
#         """
#         CREATE INDEX IF NOT EXISTS
#             idx_mail_recipient_type
#         ON mail_recipient (
#             recipient_type,
#             display_name
#         )
#         """
#     )
# def _rebuild_filter_option_cache(
#     connection,
# ) -> None:
#     """
#     Chạy duy nhất khi nâng schema lần đầu.
#
#     Sau migration, cache sẽ được duy trì incremental
#     trong transaction PRIME/CUM import.
#     """
#
#     connection.execute(
#         "DELETE FROM filter_eqp_option"
#     )
#
#     connection.execute(
#         "DELETE FROM filter_chamber_option"
#     )
#
#     connection.execute(
#         "DELETE FROM filter_scrap_code_option"
#     )
#     connection.execute(
#         "DELETE FROM filter_model_option"
#     )
#
#     connection.execute(
#         """
#         INSERT INTO filter_eqp_option (
#             eqp,
#             row_count
#         )
#         SELECT
#             EQP,
#             COUNT(*)
#         FROM prime_data
#         GROUP BY EQP
#         """
#     )
#
#     connection.execute(
#         """
#         INSERT INTO filter_chamber_option (
#             chamber,
#             row_count
#         )
#         SELECT
#             Chamber,
#             COUNT(*)
#         FROM prime_data
#         GROUP BY Chamber
#         """
#     )
#
#     connection.execute(
#         """
#         INSERT INTO filter_scrap_code_option (
#             scrap_code,
#             prime_row_count,
#             cum_row_count
#         )
#         SELECT
#             SCRAPCODE,
#             COUNT(*),
#             0
#         FROM prime_data
#         WHERE TRIM(
#             COALESCE(SCRAPCODE, '')
#         ) != ''
#         GROUP BY SCRAPCODE
#         """
#     )
#
#     connection.execute(
#         """
#         INSERT INTO filter_scrap_code_option (
#             scrap_code,
#             prime_row_count,
#             cum_row_count
#         )
#         SELECT
#             detail.scrap_code,
#             0,
#             COUNT(*)
#         FROM cum_scrap_detail AS detail
#         GROUP BY detail.scrap_code
#
#         ON CONFLICT(scrap_code)
#         DO UPDATE SET
#             cum_row_count = excluded.cum_row_count
#         """
#     )
#     connection.execute(
#         """
#         INSERT INTO filter_model_option (
#             model,
#             row_count
#         )
#         SELECT
#             MODEL,
#             COUNT(*)
#         FROM prime_data
#         GROUP BY MODEL
#         """
#     )
from datetime import datetime
from pathlib import Path
from typing import Union

from database.connection import create_connection



SCHEMA_VERSION = 14
AUTO_SEND_MAIL_SCHEMA_VERSION = 12
FILTER_CACHE_SCHEMA_VERSION = 4
IMPORT_STATUS_SCHEMA_VERSION = 5
AUTO_IMPORT_SCHEMA_VERSION = 6
MAIL_PARTY_SCHEMA_VERSION = 7
MAIL_CREDENTIAL_SCHEMA_VERSION = 8
MAIL_TEMPLATE_SCHEMA_VERSION = 9
MAIL_SEND_SCHEMA_VERSION = 10
MAIL_HISTORY_SCHEMA_VERSION = 11
ALARM_TRACKING_SCHEMA_VERSION = 13
ALARM_STATUS_SCHEMA_VERSION = 14


CREATE_SCHEMA_VERSION_TABLE = """
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL,
    description TEXT NOT NULL
)
"""


CREATE_PRIME_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS prime_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    DATE TEXT NOT NULL
        CHECK (
            length(DATE) = 8
            AND DATE NOT GLOB '*[^0-9]*'
        ),

    TIME TEXT NOT NULL
        CHECK (
            length(TIME) = 8
            AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
            AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
        ),

    PARTNO TEXT NOT NULL,

    LOTNO TEXT,

    INTERFACE TEXT,

    RESULT TEXT NOT NULL
        CHECK (RESULT IN ('PASS', 'FAIL')),

    SCRAPCODE TEXT,

    QTY INTEGER NOT NULL DEFAULT 1
        CHECK (
            typeof(QTY) = 'integer'
            AND QTY = 1
        ),

    EQP TEXT NOT NULL
        CHECK (length(EQP) = 7),

    Chamber INTEGER NOT NULL
        CHECK (Chamber IN (1, 2)),

    Slot INTEGER NOT NULL
        CHECK (
            typeof(Slot) = 'integer'
            AND Slot BETWEEN 1 AND 240
        ),

    MODEL TEXT NOT NULL
        CHECK (length(MODEL) = 5),

     TIER TEXT,

    CHECK (
        (
            Slot BETWEEN 1 AND 120
            AND Chamber = 1
        )
        OR
        (
            Slot BETWEEN 121 AND 240
            AND Chamber = 2
        )
    )
)
"""


CREATE_CUM_DATA_TABLE = """
CREATE TABLE IF NOT EXISTS cum_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    DATE TEXT NOT NULL
        CHECK (
            length(DATE) = 8
            AND DATE NOT GLOB '*[^0-9]*'
        ),

    TIME TEXT NOT NULL
        CHECK (
            length(TIME) = 8
            AND TIME GLOB '[0-2][0-9]:[0-5][0-9]:[0-5][0-9]'
            AND CAST(substr(TIME, 1, 2) AS INTEGER) BETWEEN 0 AND 23
        ),

    LOTID TEXT,

    PRODUCT TEXT NOT NULL,

    EQPID TEXT NOT NULL,

    INQTY INTEGER NOT NULL
        CHECK (
            typeof(INQTY) = 'integer'
            AND INQTY >= 0
        ),

    OUTQTY INTEGER NOT NULL
        CHECK (
            typeof(OUTQTY) = 'integer'
            AND OUTQTY >= 0
        ),

    FAILQTY INTEGER NOT NULL
        CHECK (
            typeof(FAILQTY) = 'integer'
            AND FAILQTY >= 0
        ),

    YIELD REAL NOT NULL
        CHECK (
            typeof(YIELD) IN ('integer', 'real')
        ),

    SCRAP TEXT NOT NULL DEFAULT '',

    MODEL TEXT NOT NULL
        CHECK (length(MODEL) = 5),

    TIER TEXT NOT NULL
)
"""


CREATE_CUM_SCRAP_DETAIL_TABLE = """
CREATE TABLE IF NOT EXISTS cum_scrap_detail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    cum_data_id INTEGER NOT NULL,

    scrap_code TEXT NOT NULL
        CHECK (
            length(scrap_code) = 4
            AND scrap_code NOT GLOB '*[^0-9]*'
        ),

    qty INTEGER NOT NULL
        CHECK (
            typeof(qty) = 'integer'
            AND qty BETWEEN 1 AND 99
        ),

    FOREIGN KEY (cum_data_id)
        REFERENCES cum_data(id)
        ON DELETE CASCADE,

    UNIQUE (
        cum_data_id,
        scrap_code
    )
)
"""
CREATE_SLOT_FAIL_ALARM_TABLE = """
CREATE TABLE IF NOT EXISTS slot_fail_alarm (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    alarm_date TEXT NOT NULL
        CHECK (
            length(alarm_date) = 8
            AND alarm_date NOT GLOB '*[^0-9]*'
        ),

    eqp TEXT NOT NULL,

    chamber INTEGER NOT NULL
        CHECK (chamber IN (1, 2)),

    slot INTEGER NOT NULL
        CHECK (slot BETWEEN 1 AND 240),

    start_prime_id INTEGER NOT NULL,
    end_prime_id INTEGER NOT NULL,

    start_datetime TEXT NOT NULL,
    end_datetime TEXT NOT NULL,

    fail_qty INTEGER NOT NULL
        CHECK (fail_qty >= 2),

    scrap_codes TEXT NOT NULL DEFAULT '',
    models TEXT NOT NULL DEFAULT '',
    lotids TEXT NOT NULL DEFAULT '',

    UNIQUE (
        eqp,
        chamber,
        slot,
        start_prime_id,
        end_prime_id
    )
)
"""
CREATE_IMPORT_LOCK_TABLE = """
CREATE TABLE IF NOT EXISTS import_lock (
    lock_name TEXT PRIMARY KEY
        CHECK (lock_name = 'GLOBAL_IMPORT_LOCK'),

    batch_id TEXT NOT NULL,

    import_type TEXT NOT NULL
        CHECK (import_type IN ('PRIME', 'CUM')),

    file_name TEXT NOT NULL,

    machine_name TEXT NOT NULL,

    windows_user TEXT NOT NULL,

    process_id INTEGER NOT NULL,

    acquired_at TEXT NOT NULL,

    heartbeat_at TEXT NOT NULL,

    expires_at TEXT NOT NULL
)
"""
CREATE_DATA_IMPORT_STATUS_TABLE = """
CREATE TABLE IF NOT EXISTS data_import_status (
    data_type TEXT NOT NULL
        CHECK (data_type IN ('PRIME', 'CUM')),

    data_date TEXT NOT NULL
        CHECK (
            length(data_date) = 8
            AND data_date NOT GLOB '*[^0-9]*'
        ),

    load_time TEXT NOT NULL,

    PRIMARY KEY (
        data_type,
        data_date
    )
) WITHOUT ROWID
"""
CREATE_AUTO_IMPORT_SCHEDULER_TABLE = """
CREATE TABLE IF NOT EXISTS auto_import_scheduler (
    id INTEGER PRIMARY KEY
        CHECK (id = 1),

    enable_auto_import INTEGER NOT NULL DEFAULT 0
        CHECK (enable_auto_import IN (0, 1)),

    import_time TEXT NOT NULL DEFAULT '03:00'
        CHECK (
            length(import_time) = 5
            AND import_time GLOB '[0-2][0-9]:[0-5][0-9]'
            AND CAST(substr(import_time, 1, 2) AS INTEGER)
                BETWEEN 0 AND 23
        ),

    log_folder TEXT NOT NULL DEFAULT '',

    last_import_date TEXT
        CHECK (
            last_import_date IS NULL
            OR (
                length(last_import_date) = 8
                AND last_import_date NOT GLOB '*[^0-9]*'
            )
        )
)
"""
CREATE_MAIL_SENDER_TABLE = """
CREATE TABLE IF NOT EXISTS mail_sender (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id TEXT NOT NULL
        COLLATE NOCASE,

    display_name TEXT NOT NULL,

    password TEXT NOT NULL,

    enabled INTEGER NOT NULL DEFAULT 0
        CHECK (enabled IN (0, 1)),

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    UNIQUE (user_id)
)
"""


CREATE_MAIL_RECIPIENT_TABLE = """
CREATE TABLE IF NOT EXISTS mail_recipient (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id TEXT NOT NULL
        COLLATE NOCASE,

    display_name TEXT NOT NULL,

    recipient_type TEXT NOT NULL DEFAULT 'NONE'
        CHECK (
            recipient_type IN (
                'RECEIVER',
                'CC',
                'NONE'
            )
        ),

    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,

    UNIQUE (user_id)
)
"""
CREATE_MAIL_TEMPLATE_TABLE = """
CREATE TABLE IF NOT EXISTS mail_template (
    id INTEGER PRIMARY KEY
        CHECK (id = 1),

    subject TEXT NOT NULL
        CHECK (length(trim(subject)) > 0),

    heading TEXT NOT NULL DEFAULT '',

    closing TEXT NOT NULL DEFAULT ''
)
"""
CREATE_MAIL_SLOT_SEND_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS mail_slot_send_history (
    alarm_date TEXT NOT NULL
        CHECK (
            length(alarm_date) = 8
            AND alarm_date NOT GLOB '*[^0-9]*'
        ),

    eqp TEXT NOT NULL,

    slot INTEGER NOT NULL
        CHECK (
            typeof(slot) = 'integer'
            AND slot BETWEEN 1 AND 240
        ),

    sent_at TEXT NOT NULL,

    PRIMARY KEY (
        alarm_date,
        eqp,
        slot
    )
) WITHOUT ROWID
"""


CREATE_MAIL_SEND_LOCK_TABLE = """
CREATE TABLE IF NOT EXISTS mail_send_lock (
    id INTEGER PRIMARY KEY
        CHECK (id = 1),

    lock_token TEXT NOT NULL,

    expires_at TEXT NOT NULL
)
"""
CREATE_MAIL_SEND_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS mail_send_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    alarm_date TEXT NOT NULL
        CHECK (
            length(alarm_date) = 8
            AND alarm_date NOT GLOB '*[^0-9]*'
        ),

    sent_at TEXT NOT NULL,

    sender TEXT NOT NULL,

    receivers TEXT NOT NULL,

    cc TEXT NOT NULL DEFAULT '',

    result TEXT NOT NULL DEFAULT 'Success'
        CHECK (result = 'Success'),

    subject TEXT NOT NULL,

    html_content TEXT NOT NULL
)
"""
CREATE_AUTO_SEND_MAIL_SCHEDULER_TABLE = """
CREATE TABLE IF NOT EXISTS auto_send_mail_scheduler (
    id INTEGER PRIMARY KEY
        CHECK (id = 1),

    enable_auto_send INTEGER NOT NULL DEFAULT 0
        CHECK (enable_auto_send IN (0, 1)),

    send_time TEXT NOT NULL DEFAULT '08:00'
        CHECK (
            length(send_time) = 5
            AND send_time GLOB '[0-2][0-9]:[0-5][0-9]'
            AND CAST(
                substr(send_time, 1, 2)
                AS INTEGER
            ) BETWEEN 0 AND 23
        )
)
"""
CREATE_FILTER_EQP_OPTION_TABLE = """
CREATE TABLE IF NOT EXISTS filter_eqp_option (
    eqp TEXT PRIMARY KEY,
    row_count INTEGER NOT NULL
        CHECK (row_count >= 0)
)
"""


CREATE_FILTER_CHAMBER_OPTION_TABLE = """
CREATE TABLE IF NOT EXISTS filter_chamber_option (
    chamber INTEGER PRIMARY KEY
        CHECK (chamber IN (1, 2)),

    row_count INTEGER NOT NULL
        CHECK (row_count >= 0)
)
"""


CREATE_FILTER_SCRAP_CODE_OPTION_TABLE = """
CREATE TABLE IF NOT EXISTS filter_scrap_code_option (
    scrap_code TEXT PRIMARY KEY,

    prime_row_count INTEGER NOT NULL DEFAULT 0
        CHECK (prime_row_count >= 0),

    cum_row_count INTEGER NOT NULL DEFAULT 0
        CHECK (cum_row_count >= 0)
)
"""
CREATE_FILTER_MODEL_OPTION_TABLE = """
CREATE TABLE IF NOT EXISTS filter_model_option (
    model TEXT PRIMARY KEY,

    row_count INTEGER NOT NULL
        CHECK (row_count >= 0)
)
"""
CREATE_INDEXES = (
    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_date
    ON prime_data (DATE)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_date
    ON cum_data (DATE)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_scrap_detail_code
    ON cum_scrap_detail (
        scrap_code,
        cum_data_id
    )
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_date_tier
    ON prime_data (DATE, TIER)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_date_lotno
    ON prime_data (DATE, LOTNO)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_date_tier
    ON cum_data (DATE, TIER)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_date_lotid_tier
    ON cum_data (DATE, LOTID, TIER)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_eqpid_date_tier
    ON cum_data (
        EQPID,
        DATE,
        TIER
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_eqp_date_tier
    ON prime_data (
        EQP,
        DATE,
        TIER
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_result
    ON prime_data (
        TIER,
        DATE,
        EQP,
        RESULT
    )
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_scrap_fail
    ON prime_data (
        TIER,
        DATE,
        EQP,
        SCRAPCODE
    )
    WHERE RESULT = 'FAIL'
      AND SCRAPCODE <> ''
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_tier_date_eqpid_qty
    ON cum_data (
        TIER,
        DATE,
        EQPID,
        INQTY,
        OUTQTY
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_yield_slot_scrap_cover
    ON prime_data (
        EQP,
        Chamber,
        TIER,
        DATE,
        Slot,
        RESULT,
        SCRAPCODE
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_data_tier_date_eqp_model_result
    ON prime_data (
        TIER,
        DATE,
        EQP,
        MODEL,
        RESULT
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_model_scrap_cover
    ON prime_data (
        TIER,
        DATE,
        MODEL,
        SCRAPCODE,
        RESULT
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_import_match
    ON prime_data (
        DATE,
        EQP,
        TIME,
        Slot
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_date_lotid_tier
    ON cum_data (DATE, LOTID, TIER)
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_cum_data_lotid_date_tier
    ON cum_data (LOTID, DATE, TIER)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_prime_alarm_event_order
    ON prime_data (
        EQP,
        Chamber,
        Slot,
        DATE,
        TIME,
        id
    )
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_prime_fail_history
    ON prime_data (
        EQP,
        Chamber,
        Slot,
        DATE,
        TIME
    )
    WHERE RESULT = 'FAIL'
      AND TIER IS NOT NULL
      AND TIER <> '2'
    """,

    """
    CREATE INDEX IF NOT EXISTS idx_slot_fail_alarm_date
    ON slot_fail_alarm (
        alarm_date,
        end_datetime
    )
    """,
    """
    CREATE UNIQUE INDEX IF NOT EXISTS
    ux_mail_sender_single_enabled
    ON mail_sender (enabled)
    WHERE enabled = 1
    """,

    """
    CREATE INDEX IF NOT EXISTS
    idx_mail_recipient_type
    ON mail_recipient (
        recipient_type,
        display_name
    )
    """,
)


def initialize_database(
    database_path: Union[str, Path],
) -> None:
    """
    Tạo database và các bảng nếu chưa tồn tại.

    Hàm có thể được gọi lại nhiều lần mà không xóa dữ liệu cũ.
    """

    # Bảo đảm database luôn dùng DELETE journal mode (phù hợp database LAN).
    # Việc này chỉ chạy trong startup initialization, không lặp lại ở mỗi
    # connection đọc filter hoặc truy vấn thông thường.
    connection = create_connection(
        database_path,
        journal_mode="DELETE",
    )

    try:
        # Khóa ghi trước khi thay đổi schema.
        connection.execute("BEGIN IMMEDIATE")

        connection.execute(
            CREATE_SCHEMA_VERSION_TABLE
        )

        connection.execute(
            CREATE_PRIME_DATA_TABLE
        )

        connection.execute(
            CREATE_CUM_DATA_TABLE
        )

        connection.execute(
            CREATE_CUM_SCRAP_DETAIL_TABLE
        )

        # Phải tạo bảng Alarm trước khi chạy CREATE_INDEXES.
        connection.execute(
            CREATE_SLOT_FAIL_ALARM_TABLE
        )

        connection.execute(
            CREATE_IMPORT_LOCK_TABLE
        )
        connection.execute(
            CREATE_DATA_IMPORT_STATUS_TABLE
        )
        connection.execute(
            CREATE_AUTO_IMPORT_SCHEDULER_TABLE
        )
        connection.execute(
            CREATE_MAIL_SENDER_TABLE
        )

        connection.execute(
            CREATE_MAIL_RECIPIENT_TABLE
        )
        connection.execute(
            CREATE_MAIL_TEMPLATE_TABLE
        )
        connection.execute(
            CREATE_MAIL_SLOT_SEND_HISTORY_TABLE
        )

        connection.execute(
            CREATE_MAIL_SEND_LOCK_TABLE
        )
        connection.execute(
            CREATE_MAIL_SEND_HISTORY_TABLE
        )
        connection.execute(
            CREATE_AUTO_SEND_MAIL_SCHEDULER_TABLE
        )

        connection.execute(
            """
            INSERT OR IGNORE INTO mail_template (
                id,
                subject,
                heading,
                closing
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                1,
                "KTSP SSD gửi bộ phận KTTB",
                (
                    "KTSP SSD nhờ KTTB "
                    "kiểm tra các slot sau"
                ),
                "",
            ),
        )
        connection.execute(
            """
            INSERT OR IGNORE INTO auto_send_mail_scheduler (
                id,
                enable_auto_send,
                send_time
            )
            VALUES (1, 0, '07:00')
            """
        )

        connection.execute(
            """
            INSERT OR IGNORE INTO auto_import_scheduler (
                id,
                enable_auto_import,
                import_time,
                log_folder,
                last_import_date
            )
            VALUES (1, 0, '03:00', '', NULL)
            """
        )
        connection.execute(
            CREATE_FILTER_EQP_OPTION_TABLE
        )

        connection.execute(
            CREATE_FILTER_CHAMBER_OPTION_TABLE
        )

        connection.execute(
            CREATE_FILTER_SCRAP_CODE_OPTION_TABLE
        )
        connection.execute(
            CREATE_FILTER_MODEL_OPTION_TABLE
        )

        for sql in CREATE_INDEXES:
            connection.execute(sql)

        # _apply_filter_option_cache_migration(
        #     connection
        # )
        _apply_schema_migrations(
            connection
        )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

# def _apply_filter_option_cache_migration(
#     connection,
# ) -> None:
#     """
#     Migration version 3.
#
#     Chỉ rebuild cache một lần khi nâng từ schema cũ.
#     Các lần mở app sau không quét lại bảng dữ liệu lớn.
#     """
#
#     row = connection.execute(
#         """
#         SELECT COALESCE(MAX(version), 0)
#         FROM schema_version
#         """
#     ).fetchone()
#
#     current_version = row[0]
#
#     if current_version >= SCHEMA_VERSION:
#         return
#
#     _rebuild_filter_option_cache(
#         connection
#     )
#
#     connection.execute(
#         """
#         INSERT INTO schema_version (
#             version,
#             applied_at,
#             description
#         )
#         VALUES (?, ?, ?)
#         """,
#         (
#             SCHEMA_VERSION,
#             datetime.now().strftime(
#                 "%Y-%m-%d %H:%M:%S"
#             ),
#             (
#                 "Add filter option cache tables "
#                 "and rebuild existing options"
#             ),
#         ),
#     )
# def _apply_schema_migrations(
#     connection,
# ) -> None:
#     """
#     Áp dụng migration còn thiếu theo đúng phiên bản.
#
#     Cache filter chỉ được rebuild khi database cũ hơn version 4.
#     Việc thêm metadata import ở version 5 không quét lại
#     prime_data hoặc cum_data nên không làm chậm lúc mở app.
#     """
#
#     row = connection.execute(
#         """
#         SELECT COALESCE(MAX(version), 0)
#         FROM schema_version
#         """
#     ).fetchone()
#
#     current_version = row[0]
#
#     if current_version < FILTER_CACHE_SCHEMA_VERSION:
#         _rebuild_filter_option_cache(
#             connection
#         )
#
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 FILTER_CACHE_SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 (
#                     "Add filter option cache tables "
#                     "and rebuild existing options"
#                 ),
#             ),
#         )
#
#         current_version = FILTER_CACHE_SCHEMA_VERSION
#
#     if current_version < SCHEMA_VERSION:
#         connection.execute(
#             """
#             INSERT INTO schema_version (
#                 version,
#                 applied_at,
#                 description
#             )
#             VALUES (?, ?, ?)
#             """,
#             (
#                 SCHEMA_VERSION,
#                 datetime.now().strftime(
#                     "%Y-%m-%d %H:%M:%S"
#                 ),
#                 "Add data import status metadata table",
#             ),
#         )
def _apply_schema_migrations(
    connection,
) -> None:
    """
    Áp dụng migration còn thiếu theo đúng phiên bản.

    Cache filter chỉ được rebuild khi database cũ hơn version 4.
    Version 5 thêm metadata import và version 6 thêm cấu hình
    Auto Import; cả hai đều không quét bảng dữ liệu lớn.
    """

    row = connection.execute(
        """
        SELECT COALESCE(MAX(version), 0)
        FROM schema_version
        """
    ).fetchone()

    current_version = row[0]

    if current_version < FILTER_CACHE_SCHEMA_VERSION:
        _rebuild_filter_option_cache(
            connection
        )

        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                FILTER_CACHE_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Add filter option cache tables "
                    "and rebuild existing options"
                ),
            ),
        )

        current_version = (
            FILTER_CACHE_SCHEMA_VERSION
        )

    if current_version < IMPORT_STATUS_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                IMPORT_STATUS_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Add data import status "
                    "metadata table"
                ),
            ),
        )

        current_version = (
            IMPORT_STATUS_SCHEMA_VERSION
        )

    if current_version < AUTO_IMPORT_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                AUTO_IMPORT_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Add auto import scheduler "
                    "configuration table"
                ),
            ),
        )

        current_version = (
            AUTO_IMPORT_SCHEMA_VERSION
        )

    if current_version < MAIL_PARTY_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                MAIL_PARTY_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Add mail sender and "
                    "mail recipient tables"
                ),
            ),
        )

        current_version = (
            MAIL_PARTY_SCHEMA_VERSION
        )

    if (
            current_version
            < MAIL_CREDENTIAL_SCHEMA_VERSION
    ):
        _migrate_mail_configuration_v8(
            connection
        )

        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                MAIL_CREDENTIAL_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                (
                    "Add sender password and remove "
                    "recipient department"
                ),
            ),
        )

        current_version = (
            MAIL_CREDENTIAL_SCHEMA_VERSION
        )

    if current_version < MAIL_TEMPLATE_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                MAIL_TEMPLATE_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "Add mail template table",
            ),
        )

        current_version = (
            MAIL_TEMPLATE_SCHEMA_VERSION
        )

    if current_version < MAIL_SEND_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                MAIL_SEND_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "Add mail slot send history table",
            ),
        )

        current_version = (
            MAIL_SEND_SCHEMA_VERSION
        )

    if current_version < MAIL_HISTORY_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                MAIL_HISTORY_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "Add successful mail history table",
            ),
        )

        current_version = (
            MAIL_HISTORY_SCHEMA_VERSION
        )

    if current_version < AUTO_SEND_MAIL_SCHEMA_VERSION:
        connection.execute(
            """
            INSERT INTO schema_version (
                version,
                applied_at,
                description
            )
            VALUES (?, ?, ?)
            """,
            (
                AUTO_SEND_MAIL_SCHEMA_VERSION,
                datetime.now().strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "Add auto send mail scheduler table",
            ),
        )
    if current_version < ALARM_TRACKING_SCHEMA_VERSION:
        _migrate_alarm_tracking_v13(connection)
        connection.execute(
            "INSERT INTO schema_version VALUES (?, ?, ?)",
            (ALARM_TRACKING_SCHEMA_VERSION,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "Add alarm status, completion datetime and engineer"),
        )

        current_version = ALARM_TRACKING_SCHEMA_VERSION

    if current_version < ALARM_STATUS_SCHEMA_VERSION:
        _migrate_alarm_status_v14(connection)
        connection.execute(
            "INSERT INTO schema_version VALUES (?, ?, ?)",
            (ALARM_STATUS_SCHEMA_VERSION,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
             "Rename completed alarm status"),
        )


def _migrate_alarm_tracking_v13(connection) -> None:
    duplicate = connection.execute("""
        SELECT alarm_date, eqp, chamber, slot, COUNT(*) AS qty
        FROM slot_fail_alarm
        GROUP BY alarm_date, eqp, chamber, slot
        HAVING COUNT(*) > 1 LIMIT 1
    """).fetchone()
    if duplicate is not None:
        raise ValueError(
            "Không thể nâng cấp Alarm: trùng khóa ngày/EQP/chamber/slot: "
            f"{tuple(duplicate)}. Dữ liệu được giữ nguyên; cần kiểm tra khóa trùng."
        )
    columns = {row["name"] for row in connection.execute(
        "PRAGMA table_info(slot_fail_alarm)"
    )}
    additions = {
        "status": "TEXT NOT NULL DEFAULT 'Chưa tiến hành' "
                  "CHECK (status IN ('Chưa tiến hành', 'Đang tiến hành', 'Đã hoàn thành'))",
        "date_complete": "TEXT NOT NULL DEFAULT ''",
        "engineer": "TEXT NOT NULL DEFAULT ''",
    }
    for name, definition in additions.items():
        if name not in columns:
            connection.execute(
                f"ALTER TABLE slot_fail_alarm ADD COLUMN {name} {definition}"
            )
    connection.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_alarm_day_slot
        ON slot_fail_alarm (alarm_date, eqp, chamber, slot)
    """)


def _migrate_alarm_status_v14(connection) -> None:
    """
    Đổi status Đã tiến hành thành Đã hoàn thành.

    SQLite không hỗ trợ sửa CHECK constraint trực tiếp nên phải
    tạo lại bảng. Toàn bộ dữ liệu Alarm và ID hiện có được giữ nguyên.
    """

    connection.execute("""
        ALTER TABLE slot_fail_alarm
        RENAME TO slot_fail_alarm_v13
    """)

    connection.execute("""
        CREATE TABLE slot_fail_alarm (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            alarm_date TEXT NOT NULL
                CHECK (
                    length(alarm_date) = 8
                    AND alarm_date NOT GLOB '*[^0-9]*'
                ),

            eqp TEXT NOT NULL,

            chamber INTEGER NOT NULL
                CHECK (chamber IN (1, 2)),

            slot INTEGER NOT NULL
                CHECK (slot BETWEEN 1 AND 240),

            start_prime_id INTEGER NOT NULL,
            end_prime_id INTEGER NOT NULL,

            start_datetime TEXT NOT NULL,
            end_datetime TEXT NOT NULL,

            fail_qty INTEGER NOT NULL
                CHECK (fail_qty >= 2),

            scrap_codes TEXT NOT NULL DEFAULT '',
            models TEXT NOT NULL DEFAULT '',
            lotids TEXT NOT NULL DEFAULT '',

            status TEXT NOT NULL DEFAULT 'Chưa tiến hành'
                CHECK (
                    status IN (
                        'Chưa tiến hành',
                        'Đang tiến hành',
                        'Đã hoàn thành'
                    )
                ),

            date_complete TEXT NOT NULL DEFAULT '',
            engineer TEXT NOT NULL DEFAULT '',

            UNIQUE (
                eqp,
                chamber,
                slot,
                start_prime_id,
                end_prime_id
            )
        )
    """)

    connection.execute("""
        INSERT INTO slot_fail_alarm (
            id,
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
            lotids,
            status,
            date_complete,
            engineer
        )
        SELECT
            id,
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
            lotids,
            CASE
                WHEN status = 'Đã tiến hành'
                    THEN 'Đã hoàn thành'
                ELSE status
            END,
            date_complete,
            engineer
        FROM slot_fail_alarm_v13
    """)

    connection.execute("""
        DROP TABLE slot_fail_alarm_v13
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_slot_fail_alarm_date
        ON slot_fail_alarm (
            alarm_date,
            end_datetime
        )
    """)

    connection.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS ux_alarm_day_slot
        ON slot_fail_alarm (
            alarm_date,
            eqp,
            chamber,
            slot
        )
    """)


def _migrate_mail_configuration_v8(
    connection,
) -> None:
    """
    Thêm password cho Sender và loại bỏ
    department khỏi bảng Receiver.

    Dữ liệu Sender/Receiver hiện tại được giữ lại.
    """

    sender_columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(mail_sender)"
        ).fetchall()
    }

    if "password" not in sender_columns:
        connection.execute(
            """
            ALTER TABLE mail_sender
            ADD COLUMN password TEXT
                NOT NULL DEFAULT ''
            """
        )

    recipient_columns = {
        str(row["name"])
        for row in connection.execute(
            "PRAGMA table_info(mail_recipient)"
        ).fetchall()
    }

    if "department" not in recipient_columns:
        return

    connection.execute(
        """
        DROP TABLE IF EXISTS mail_recipient_v8
        """
    )

    connection.execute(
        """
        CREATE TABLE mail_recipient_v8 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id TEXT NOT NULL
                COLLATE NOCASE,

            display_name TEXT NOT NULL,

            recipient_type TEXT NOT NULL
                DEFAULT 'NONE'
                CHECK (
                    recipient_type IN (
                        'RECEIVER',
                        'CC',
                        'NONE'
                    )
                ),

            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,

            UNIQUE (user_id)
        )
        """
    )

    connection.execute(
        """
        INSERT INTO mail_recipient_v8 (
            id,
            user_id,
            display_name,
            recipient_type,
            created_at,
            updated_at
        )
        SELECT
            id,
            user_id,
            display_name,
            recipient_type,
            created_at,
            updated_at
        FROM mail_recipient
        """
    )

    connection.execute(
        """
        DROP TABLE mail_recipient
        """
    )

    connection.execute(
        """
        ALTER TABLE mail_recipient_v8
        RENAME TO mail_recipient
        """
    )

    # Index cũ bị xóa theo bảng cũ,
    # vì vậy phải tạo lại sau migration.
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS
            idx_mail_recipient_type
        ON mail_recipient (
            recipient_type,
            display_name
        )
        """
    )
def _rebuild_filter_option_cache(
    connection,
) -> None:
    """
    Chạy duy nhất khi nâng schema lần đầu.

    Sau migration, cache sẽ được duy trì incremental
    trong transaction PRIME/CUM import.
    """

    connection.execute(
        "DELETE FROM filter_eqp_option"
    )

    connection.execute(
        "DELETE FROM filter_chamber_option"
    )

    connection.execute(
        "DELETE FROM filter_scrap_code_option"
    )
    connection.execute(
        "DELETE FROM filter_model_option"
    )

    connection.execute(
        """
        INSERT INTO filter_eqp_option (
            eqp,
            row_count
        )
        SELECT
            EQP,
            COUNT(*)
        FROM prime_data
        GROUP BY EQP
        """
    )

    connection.execute(
        """
        INSERT INTO filter_chamber_option (
            chamber,
            row_count
        )
        SELECT
            Chamber,
            COUNT(*)
        FROM prime_data
        GROUP BY Chamber
        """
    )

    connection.execute(
        """
        INSERT INTO filter_scrap_code_option (
            scrap_code,
            prime_row_count,
            cum_row_count
        )
        SELECT
            SCRAPCODE,
            COUNT(*),
            0
        FROM prime_data
        WHERE TRIM(
            COALESCE(SCRAPCODE, '')
        ) != ''
        GROUP BY SCRAPCODE
        """
    )

    connection.execute(
        """
        INSERT INTO filter_scrap_code_option (
            scrap_code,
            prime_row_count,
            cum_row_count
        )
        SELECT
            detail.scrap_code,
            0,
            COUNT(*)
        FROM cum_scrap_detail AS detail
        GROUP BY detail.scrap_code

        ON CONFLICT(scrap_code)
        DO UPDATE SET
            cum_row_count = excluded.cum_row_count
        """
    )
    connection.execute(
        """
        INSERT INTO filter_model_option (
            model,
            row_count
        )
        SELECT
            MODEL,
            COUNT(*)
        FROM prime_data
        GROUP BY MODEL
        """
    )
