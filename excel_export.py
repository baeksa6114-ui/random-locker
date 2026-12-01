import csv
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from locker import locker_key

FIELDS = ['이름', '학번', '사물함 번호']
WAITING_FIELDS = ['학번', '이름', '전화번호']

def save_excel(path, assigned, waiting, empty):
    wb = Workbook()
    wb.remove(wb.active)
    for title, fields, rows in [('배정자', FIELDS, sorted(assigned, key=lambda x: locker_key(x['사물함 번호']))), ('대기자', WAITING_FIELDS, waiting), ('빈 사물함', ['사물함 번호'], [{'사물함 번호': x} for x in empty])]:
        ws = wb.create_sheet(title)
        ws.append(fields)
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='305A78')
        for item in rows:
            ws.append([str(item.get(field, '')) for field in fields])
        for column in ws.columns:
            for cell in list(column)[1:]: cell.number_format = '@'
            ws.column_dimensions[get_column_letter(column[0].column)].width = min(40, max(14, max(len(str(c.value or '')) * 2 for c in column) + 2))
        ws.freeze_panes = 'A2'
    wb.save(path)

def save_csvs(directory, assigned, waiting):
    for filename, fields, rows in [('사물함 배정결과.csv', FIELDS, sorted(assigned, key=lambda x: locker_key(x['사물함 번호']))), ('사물함 대기자.csv', WAITING_FIELDS, waiting)]:
        with (Path(directory) / filename).open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(rows)
