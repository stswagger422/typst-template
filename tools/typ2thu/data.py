"""Read spreadsheet values as literal cells, never as markup."""
import csv
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from . import model as M


def load_table(root, file, sheet, precision, headers, line):
    base = Path(root or ".").resolve()
    path = (base / file).resolve()
    if not path.is_relative_to(base):
        raise ValueError("表格必须位于项目目录内")
    if path.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            ws = book.worksheets[sheet] if isinstance(sheet, int) else book[sheet]
            rows = [["" if v is None else str(v) for v in row] for row in ws.values]
        finally:
            book.close()
    else:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
    if not rows or not rows[0] or not all(len(r) == len(rows[0]) for r in rows):
        raise ValueError("数据表为空或行列不齐")
    if not -1 <= precision <= 12:
        raise ValueError("precision 应为 0 到 12")

    def cell(v, i):
        if i >= headers and precision >= 0 and re.fullmatch(r"[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", v):
            v = format(Decimal(v).quantize(Decimal(1).scaleb(-precision), rounding=ROUND_HALF_UP), "f")
        return M.Cell(content=[M.Text(text=v)])
    return M.Table(rows=[[cell(x,i) for x in row] for i,row in enumerate(rows)],
                   header_rows=headers, line=line)
