"""Regression tests: python -m unittest discover -s tests -p test_tpc_report.py."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from openpyxl import load_workbook
from services.tpc_report_service import (
    load_groups, refresh_groups, slots_for_tpc, export_excel,
    clipboard_text, clipboard_html,
)


class TpcReportTests(unittest.TestCase):
    def setUp(self):
        """Use synthetic log data with deliberate QTY/chamber differences."""
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / 'sample.db'
        with sqlite3.connect(self.db) as c:
            c.execute('''CREATE TABLE prime_data (
                id INTEGER PRIMARY KEY, DATE TEXT, TIME TEXT, EQP TEXT, Slot INTEGER,
                RESULT TEXT, SCRAPCODE TEXT, MODEL TEXT, Chamber INTEGER, QTY INTEGER,
                PARTNO TEXT, LOTNO TEXT, INTERFACE TEXT, TIER TEXT)''')
            c.executemany('INSERT INTO prime_data(DATE,TIME,EQP,Slot,RESULT,SCRAPCODE,MODEL,Chamber,QTY) '
                          'VALUES (?,?,?,?,?,?,?,?,?)', [
                ('20260919', '00:00:00', 'AT-H905', 129, 'PASS', '', 'MZWLO', 1, 99),
                ('20260919', '23:59:59', 'AT-H905', 129, 'FAIL', '1234', 'MZWLR', 2, 99),
                ('20260919', '12:00:00', 'AT-H905', 130, 'PASS', '', 'MZWLO', 2, 1),
                ('20260920', '00:00:00', 'AT-H905', 130, 'FAIL', '4321', 'MZWLO', 2, 1),
                ('20260919', '12:00:00', 'OTHER', 129, 'FAIL', '9999', 'OTHER', 1, 1),
            ])

    def tearDown(self):
        """Release temporary files after connections/workers have closed."""
        self.tmp.cleanup()

    def groups(self, chamber='CB1', tpcs=None):
        """Build a one-day report with a fixed requested TPC order."""
        return load_groups(self.db, '2026-09-19', '2026-09-19', 'AT-H905', chamber, tpcs or [65])

    def test_mapping_counts_and_no_chamber_filter(self):
        """Check boundaries, count-not-QTY and no accidental CB filtering."""
        self.assertEqual(slots_for_tpc(1), (1, 2))
        self.assertEqual(slots_for_tpc(120), (239, 240))
        for invalid in (0, 121, 1.5, True):
            with self.assertRaises(ValueError):
                slots_for_tpc(invalid)
        a, b = self.groups(), self.groups('CB2')
        self.assertEqual(a[0].rows, b[0].rows)
        row = a[0].rows[0]
        self.assertEqual((row.in_qty, row.out_qty, row.fail_qty, row.yield_percent), (2, 1, 1, 50))
        self.assertEqual(row.scrap_codes, '1234*1')
        self.assertEqual(set(row.models.splitlines()), {'MZWLO', 'MZWLR'})
        self.assertEqual(a[0].rows[1].fail_qty, 0)

    def test_order_missing_and_refresh(self):
        """Ensure two rows always exist and refresh retains presentation order."""
        groups = self.groups(tpcs=[120, 65, 1])
        self.assertEqual([g.tpc for g in groups], [120, 65, 1])
        self.assertTrue(all(r.in_qty is None for r in groups[0].rows))
        with sqlite3.connect(self.db) as c:
            c.execute("INSERT INTO prime_data(DATE,TIME,EQP,Slot,RESULT,MODEL) VALUES"
                      "('20260919','13:00:00','AT-H905',129,'PASS','MZWLO')")
        fresh = refresh_groups(self.db, groups)
        self.assertEqual([g.key for g in fresh], [g.key for g in groups])
        self.assertEqual(fresh[1].rows[0].in_qty, 3)
        multiple = load_groups(self.db, '2026-09-19', '2026-09-20', 'AT-H905', 'CB2', [65])
        self.assertEqual(len(multiple), 2)
        self.assertIsNone(multiple[1].rows[0].in_qty)
        self.assertEqual(multiple[1].rows[1].fail_qty, 1)
        missing = Path(self.tmp.name) / 'missing.db'
        with self.assertRaises(sqlite3.OperationalError):
            load_groups(missing, '2026-09-19', '2026-09-19', 'AT-H905', 'CB1', [65])
        self.assertFalse(missing.exists())

    def test_excel_and_clipboard(self):
        """Verify numeric types, blank serial, zero, merges and multiline notes."""
        groups = self.groups(tpcs=[65, 120])
        path = Path(self.tmp.name) / 'report.xlsx'
        export_excel(path, groups)
        wb = load_workbook(path)
        ws = wb.active
        self.assertEqual(ws['G2'].value, 2)
        self.assertEqual(ws['I3'].value, 0)
        self.assertEqual(ws['K2'].value, .5)
        self.assertEqual(ws['K2'].number_format, '0.00%')
        self.assertIsNone(ws['E2'].value)
        self.assertIsNone(ws['G4'].value)
        self.assertIn('D2:D3', {str(r) for r in ws.merged_cells.ranges})
        self.assertIn('A2:A5', {str(r) for r in ws.merged_cells.ranges})
        self.assertEqual(ws['K3'].fill.fgColor.rgb, '0063BE7B')
        wb.close()
        text = clipboard_text(groups)
        self.assertEqual(len(text.splitlines()), 5)
        self.assertIn('\t0\t', text)
        self.assertIn('rowspan="4"', clipboard_html(groups))

    def test_gui_workflow(self):
        """Exercise async preview, duplicate add, reorder, refresh, export and legacy page."""
        from PyQt5.QtWidgets import QApplication
        from PyQt5.QtCore import QDate
        from ui.tabs.report_tab import ReportTab
        from ui.widgets.tpc_report_builder import TpcPicker
        app = QApplication.instance() or QApplication([])
        widget = ReportTab(self.db)
        widget.resize(1450, 820)
        widget.show()
        ui = widget.builder

        def settle():
            """Pump real Qt signals until pending background work has finished."""
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline:
                app.processEvents()
                if not widget.is_busy() and not ui.timer.isActive() and not ui.pending_preview:
                    return
                time.sleep(.01)
            self.fail('Qt worker did not finish')

        try:
            settle()
            picker = TpcPicker([65], ui)
            self.assertEqual(len(picker.boxes), 120)
            picker._set_all(True)
            self.assertEqual(len(picker.order), 120)
            picker.close()
            ui.first.setDate(QDate(2026, 9, 19))
            ui.last.setDate(QDate(2026, 9, 19))
            ui.eqp.setCurrentText('AT-H905')
            ui.tpcs = [65, 120]
            ui._selection_changed()
            settle()
            self.assertEqual(len(ui.preview_groups), 2)
            self.assertTrue(ui.add_button.isEnabled())
            ui.chamber.setCurrentText('CB2')
            self.assertIsNone(ui.thread)
            self.assertEqual(ui.preview_groups[0].chamber, 'CB2')
            ui._add()
            ui._add()
            self.assertEqual(len(ui.groups), 2)
            ui.order_list.setCurrentRow(1)
            ui._move(-1)
            self.assertEqual(ui.groups[0].tpc, 120)
            ui._refresh()
            settle()
            self.assertEqual(ui.groups[0].tpc, 120)
            ui._copy_groups(ui.groups, True)
            self.assertTrue(app.clipboard().mimeData().hasHtml())
            output = Path(self.tmp.name) / 'async.xlsx'
            ui._start('export', dict(path=str(output), groups=list(ui.groups)))
            settle()
            self.assertTrue(output.exists())
            widget.grab().save(str(Path(os.environ.get('TPC_SCREENSHOT', self.tmp.name + '/ui.png'))))
            widget.pages.setCurrentIndex(1)
            settle()
            self.assertIsNotNone(widget.legacy)
        finally:
            settle()
            widget.close()
            app.processEvents()


if __name__ == '__main__':
    unittest.main()
