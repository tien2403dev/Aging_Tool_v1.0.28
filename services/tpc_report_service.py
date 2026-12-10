"""TPC report composition/export; reuses Aging PRIME counting rules."""
from __future__ import annotations

from collections import OrderedDict
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from html import escape
from pathlib import Path
from urllib.parse import quote
import csv
import io
import os
import sqlite3
import tempfile

from repositories.report_repository import ReportRepository

HEADERS = ['Date', 'EQP', 'CB', 'TPC', 'Serial No', 'SLOT', 'IN',
           'OutQty', 'FailQty', 'Scrap Code', 'YLD', 'Note']
WIDTHS = [14, 15, 9, 11, 18, 9, 9, 10, 10, 23, 12, 23]


class TpcRepository(ReportRepository):
    """Read-only connection, including Windows UNC paths; closed after queries."""

    def _connect(self):
        """Open existing database without creating a missing database."""
        uri = 'file:' + quote(str(self.database_path.resolve()), safe='') + '?mode=ro'
        connection = sqlite3.connect(uri, uri=True, timeout=10)
        connection.row_factory = sqlite3.Row
        return closing(connection)

    def get_eqps(self):
        """Read machine options only, independent of chamber and slot availability."""
        with self._connect() as connection:
            return [r[0] for r in connection.execute(
                "SELECT DISTINCT EQP FROM prime_data WHERE COALESCE(EQP, '') <> '' ORDER BY EQP"
            )]


def slots_for_tpc(tpc):
    """Validate fixed TPC range and map to the two physical slots."""
    if isinstance(tpc, bool) or not isinstance(tpc, int) or not 1 <= tpc <= 120:
        raise ValueError('TPC phải là số nguyên từ 1 đến 120.')
    return (2 * tpc - 1, 2 * tpc)


@dataclass(frozen=True)
class TpcGroup:
    date: str
    eqp: str
    chamber: str
    tpc: int
    rows: tuple
    date_from: str = ""
    date_to: str = ""

    @property
    def key(self):
        """Presentation identity includes CB, although SQL ignores it."""
        return self.date, self.eqp, self.chamber, self.tpc


def load_groups(database_path, first, last, eqp, chamber=None, tpcs=()):
    """Query precise date/time bounds; CB comes solely from fixed TPC ranges."""
    first = first + ' 00:00:00' if len(first) == 10 else first
    last = last + ' 23:59:59' if len(last) == 10 else last
    datetime.strptime(first, '%Y-%m-%d %H:%M:%S')
    datetime.strptime(last, '%Y-%m-%d %H:%M:%S')
    if first > last:
        raise ValueError('Thời gian bắt đầu phải nhỏ hơn hoặc bằng thời gian kết thúc.')
    if not eqp or not tpcs:
        return []
    tpcs = list(dict.fromkeys(tpcs))
    slots = [s for tpc in tpcs for s in slots_for_tpc(tpc)]
    rows = TpcRepository(database_path).get_summary(first, last, [eqp], slots)
    lookup = {(row.date, row.slot): row for row in rows}
    dates = list(dict.fromkeys(row.date for row in rows))
    result = []
    for date in dates:
        day = datetime.strptime(date, '%Y%m%d').strftime('%Y-%m-%d')
        start = max(first, day + ' 00:00:00')
        end = min(last, day + ' 23:59:59')
        for tpc in tpcs:
            result.append(TpcGroup(date, eqp, 'CB1' if tpc <= 60 else 'CB2', tpc,
                                   tuple(lookup[date, slot] for slot in slots_for_tpc(tpc)),
                                   start, end))
    return result


def refresh_groups(database_path, groups):
    """Preserve each added group's original time window during refresh."""
    requests = OrderedDict()
    for group in groups:
        day = datetime.strptime(group.date, '%Y%m%d').strftime('%Y-%m-%d')
        start = group.date_from or day + ' 00:00:00'
        end = group.date_to or day + ' 23:59:59'
        requests.setdefault((start, end, group.eqp), set()).add(group.tpc)
    refreshed = {}
    for (start, end, eqp), tpcs in requests.items():
        for group in load_groups(database_path, start, end, eqp, tpcs=sorted(tpcs)):
            refreshed[group.date, eqp, group.tpc] = group
    return [refreshed[g.date, g.eqp, g.tpc] for g in groups]


def slash_separated(value):
    """Keep multiple models/scrap codes on one line in every report output."""
    if value is None:
        return ''
    return ' / '.join(part.strip() for part in str(value).splitlines()
                      if part.strip())


def report_rows(groups):
    """Flatten groups to typed cell values shared by preview/clipboard/Excel."""
    result = []
    for group in groups:
        date = datetime.strptime(group.date, '%Y%m%d')
        for row in group.rows:
            result.append([date, group.eqp, group.chamber, f'TPC {group.tpc}', '',
                           row.slot, row.in_qty, row.out_qty, row.fail_qty,
                           slash_separated(row.scrap_codes), None if row.yield_percent is None
                           else row.yield_percent / 100, slash_separated(row.models)])
    return result


def display_value(value, column):
    """Format only at presentation boundaries, preserving zero quantities."""
    if value is None:
        return ''
    if column == 0:
        return value.strftime('%d/%m/%Y')
    if column == 10:
        return f'{value:.2%}'
    return str(value)


def merged_spans(groups):
    """Merge adjacent date/EQP blocks and each TPC's own two rows only."""
    for col, key in [(0, lambda g: g.date), (1, lambda g: (g.date, g.eqp))]:
        start = 0
        while start < len(groups):
            end = start + 1
            while end < len(groups) and key(groups[end]) == key(groups[start]):
                end += 1
            yield start * 2, (end - start) * 2, col
            start = end
    for i in range(len(groups)):
        for col in (2, 3, 4):
            yield i * 2, 2, col


def yield_color(value):
    """Report display thresholds: 100% green, >=95% yellow, otherwise orange."""
    if value is None:
        return None
    return '63BE7B' if value >= 1 else 'FFEB84' if value >= .95 else 'F7A16C'


def clipboard_text(groups):
    """Plain TSV repeats group labels, keeping one physical line per slot."""
    stream = io.StringIO(newline='')
    writer = csv.writer(stream, delimiter='\t', lineterminator='\r\n')
    for row in report_rows(groups):
        values = [display_value(v, c).replace('\n', ' / ').replace('\r', '')
                  for c, v in enumerate(row)]
        # Prevent text labels from being interpreted as spreadsheet formulas.
        for c in (1, 2, 3, 4, 9, 11):
            if values[c].startswith(('=', '+', '-', '@')):
                values[c] = "'" + values[c]
        writer.writerow(values)
    return stream.getvalue()


def clipboard_html(groups):
    """HTML with cell merges and colors for rich clipboard consumers."""
    spans = {(r, c): count for r, count, c in merged_spans(groups)}
    covered = {(r + offset, c) for (r, c), count in spans.items()
               for offset in range(1, count)}
    parts = ['<html><body><table style="border-collapse:collapse;text-align:center;">']
    for r, row in enumerate(report_rows(groups)):
        parts.append('<tr>')
        for c, value in enumerate(row):
            if (r, c) in covered:
                continue
            style = 'border:1px solid black;padding:5px;vertical-align:middle;white-space:pre-wrap;'
            if c in (1, 2, 3, 4, 9, 11):
                style += 'mso-number-format:"\\@";'
            color = yield_color(value) if c == 10 else None
            if color:
                style += f'background:#{color};'
            parts.append(f'<td rowspan="{spans.get((r, c), 1)}" style="{escape(style, quote=True)}">'
                         + escape(display_value(value, c)).replace('\n', '<br>') + '</td>')
        parts.append('</tr>')
    return ''.join(parts) + '</table></body></html>'


def export_excel(path, groups):
    """Write formatted report atomically, preserving an existing file on failure."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Side, Font, PatternFill
    from openpyxl.utils import get_column_letter
    wb = Workbook()
    ws = wb.active
    ws.title = 'TPC Report'
    ws.append(HEADERS)
    thin = Side(style='thin', color='000000')
    for r, values in enumerate(report_rows(groups), 2):
        ws.append(values)
        for cell in ws[r]:
            if isinstance(cell.value, str):
                cell.data_type = 's'
        ws.cell(r, 1).number_format = 'dd/mm/yyyy'
        ws.cell(r, 11).number_format = '0.00%'
        color = yield_color(values[10])
        if color:
            ws.cell(r, 11).fill = PatternFill('solid', fgColor=color)
        ws.row_dimensions[r].height = max(26, 16 * max(
            len(str(values[c] or '').splitlines()) for c in (9, 11)))
    for row in ws:
        for cell in row:
            cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            cell.font = Font(name='Calibri', size=11)
    for cell in ws[1]:
        cell.fill = PatternFill('solid', fgColor='B7DEE8')
        cell.font = Font(name='Calibri', bold=True, size=11)
    ws.row_dimensions[1].height = 28
    for start, count, col in merged_spans(groups):
        ws.merge_cells(start_row=start + 2, end_row=start + count + 1,
                       start_column=col + 1, end_column=col + 1)
    for c, width in enumerate(WIDTHS, 1):
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.freeze_panes = 'F2'
    ws.print_title_rows = '1:1'
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.orientation = 'landscape'
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.xlsx', delete=False) as f:
            temporary = f.name
        wb.save(temporary)
        os.replace(temporary, path)
    finally:
        wb.close()
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)
