# excel_exporter.py
from typing import List, Dict

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


def create_schedule_excel(filename: str, schedule_data: List[Dict]) -> None:
    """
    Excelファイルを作成
      - A列: 掃除場所（男性→女性の順）
      - 1行目: 期間(YYYY/MM/DD-MM/DD)
      - セル: メンバー名（複数ならカンマ区切り）
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "掃除当番"

    if not schedule_data:
        wb.save(filename)
        return

    header_font = Font(bold=True, size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")

    border_side = Side(style="thin", color="000000")
    border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

    # 週ごとの期間（列ヘッダ）
    week_dates: Dict[int, str] = {}
    for entry in schedule_data:
        week = entry["week"]
        date_range = entry["date"]
        week_dates[week] = date_range
    weeks_sorted = sorted(week_dates.keys())

    ws.cell(row=1, column=1, value="掃除場所")
    ws["A1"].font = header_font
    ws["A1"].fill = header_fill
    ws["A1"].alignment = header_alignment
    ws["A1"].border = border

    for idx, week in enumerate(weeks_sorted, start=2):
        col = idx
        label = week_dates[week]
        cell = ws.cell(row=1, column=col, value=label)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = border

    # 掃除場所（男性→女性）の順で並べる（実際にスケジュールに出てきた順ベース）
    def ordered_places(gender: str) -> List[str]:
        seen = set()
        result: List[str] = []
        for e in schedule_data:
            if e["gender"] != gender:
                continue
            p = e["place"]
            if p not in seen:
                seen.add(p)
                result.append(p)
        return result

    male_places_ordered = ordered_places("男性")
    female_places_ordered = ordered_places("女性")
    all_places = male_places_ordered + female_places_ordered

    place_to_row: Dict[str, int] = {}
    for idx, place in enumerate(all_places, start=2):
        row = idx
        place_to_row[place] = row
        cell = ws.cell(row=row, column=1, value=place)
        cell.border = border
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for entry in schedule_data:
        week = entry["week"]
        place = entry["place"]
        member = entry["member"]

        if week not in weeks_sorted:
            continue
        if place not in place_to_row:
            continue

        col = weeks_sorted.index(week) + 2
        row = place_to_row[place]

        cell = ws.cell(row=row, column=col)
        existing = cell.value
        if existing:
            cell.value = f"{existing}, {member}"
        else:
            cell.value = member
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.column_dimensions["A"].width = 20
    for col in range(2, 2 + len(weeks_sorted)):
        ws.column_dimensions[get_column_letter(col)].width = 22

    wb.save(filename)
