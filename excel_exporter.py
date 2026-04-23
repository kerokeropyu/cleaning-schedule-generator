from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def create_schedule_excel(filename: str, schedule_data: List[Dict]) -> None:
    """
    テンプレートなしで新規作成するExcel出力関数。
    template/フォルダにテンプレートがない場合のフォールバック。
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
    border = Border(
        left=border_side, right=border_side, top=border_side, bottom=border_side
    )

    week_dates: Dict[int, str] = {}
    for entry in schedule_data:
        week = entry["week"]
        week_dates[week] = entry["date"]
    weeks_sorted = sorted(week_dates.keys())

    ws.cell(row=1, column=1, value="掃除場所")
    ws["A1"].font = header_font
    ws["A1"].fill = header_fill
    ws["A1"].alignment = header_alignment
    ws["A1"].border = border

    for idx, week in enumerate(weeks_sorted, start=2):
        cell = ws.cell(row=1, column=idx, value=week_dates[week])
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
        cell.border = border

    def ordered_places(gender: str) -> List[str]:
        seen: set = set()
        result: List[str] = []
        for e in schedule_data:
            if e["gender"] != gender:
                continue
            p = e["place"]
            if p not in seen:
                seen.add(p)
                result.append(p)
        return result

    all_places = ordered_places("男性") + ordered_places("女性")

    place_to_row: Dict[str, int] = {}
    for idx, place in enumerate(all_places, start=2):
        place_to_row[place] = idx
        cell = ws.cell(row=idx, column=1, value=place)
        cell.border = border
        cell.alignment = Alignment(horizontal="left", vertical="center")

    for entry in schedule_data:
        week = entry["week"]
        place = entry["place"]
        member = entry["member"]
        if week not in weeks_sorted or place not in place_to_row:
            continue
        col = weeks_sorted.index(week) + 2
        row = place_to_row[place]
        cell = ws.cell(row=row, column=col)
        cell.value = f"{cell.value}, {member}" if cell.value else member
        cell.border = border
        cell.alignment = Alignment(horizontal="center", vertical="center")

    ws.column_dimensions["A"].width = 20
    for col in range(2, 2 + len(weeks_sorted)):
        ws.column_dimensions[get_column_letter(col)].width = 22

    wb.save(filename)


def _get_template_path() -> Path | None:
    """テンプレートファイルのパスを返す。見つからなければ None。"""
    template_dir = Path(__file__).resolve().parent / "template"
    if not template_dir.exists():
        return None
    for pattern in ("*.xlsx", "*.xlsm"):
        files = sorted(template_dir.glob(pattern))
        if files:
            return files[0]
    return None


def _detect_template_columns(ws) -> Tuple[int, int, int, int]:
    """
    テンプレートのヘッダー行を走査して列番号を動的に検出する。

    「掃除場所」という文字を含むセルを探し、
    その行を header_row、同行の「サポート」or「ｻﾎﾟｰﾄ」列の次を assign_start_col とする。
    日付ヘッダー行（datum_row）は header_row の1行上（header_row が1行目の場合は同行）。

    Returns:
        (header_row, data_start_row, place_col, assign_start_col)
    """
    for row_idx in range(1, min(ws.max_row + 1, 15)):
        row_cells = list(ws.iter_rows(min_row=row_idx, max_row=row_idx))[0]
        for cell in row_cells:
            if cell.value and "掃除場所" in str(cell.value):
                header_row = row_idx
                place_col = cell.column

                # 「サポート」or「ｻﾎﾟｰﾄ」列を探して、その次が担当者開始列
                assign_start_col = place_col + 1
                for c in row_cells:
                    if c.column <= place_col:
                        continue
                    val = str(c.value or "")
                    if "サポート" in val or "ｻﾎﾟｰﾄ" in val:
                        assign_start_col = c.column + 1
                        break

                return header_row, header_row + 1, place_col, assign_start_col

    # フォールバック（旧テンプレート互換）
    return 3, 4, 3, 5


def _datum_row(header_row: int) -> int:
    """日付ヘッダーを書き込む行番号。ヘッダー行の1行上（最小1行目）。"""
    return max(1, header_row - 1)


def create_schedule_excel_from_template(
    filename: str,
    schedule_data: List[Dict],
    template_path: str | Path | None = None,
) -> bool:
    """
    テンプレートxlsxをベースに、掃除当番表を生成する。

    テンプレートの構造を自動検出して使用:
      - 「掃除場所」を含むセルがあるヘッダー行を検出
      - 同行の「サポート」or「ｻﾎﾟｰﾄ」列の次から担当者列が始まる
      - ヘッダー行＋1行目以降がデータ行（C列=場所名）

    成功時は True、テンプレートが見つからない場合は False。
    """
    from openpyxl import load_workbook

    if template_path is None:
        template_path = _get_template_path()
    if template_path is None:
        return False

    template_path = Path(template_path)
    if not template_path.exists():
        return False

    wb_tmpl = load_workbook(template_path)

    # 最新シートを選択（"26年2月"シートがあれば優先）
    PREFERRED_SHEET = "26年2月"
    if PREFERRED_SHEET in wb_tmpl.sheetnames:
        ws_tmpl = wb_tmpl[PREFERRED_SHEET]
    else:
        ws_tmpl = wb_tmpl.worksheets[-1]

    if not schedule_data:
        wb_tmpl.save(filename)
        return True

    # スケジュールデータを整理
    week_dates: Dict[int, str] = {}
    for entry in schedule_data:
        week_dates[entry["week"]] = entry["date"]
    weeks_sorted = sorted(week_dates.keys())
    num_weeks = len(weeks_sorted)

    # テンプレート列構造を自動検出
    header_row, data_start_row, place_col, assign_start_col = _detect_template_columns(ws_tmpl)

    # テンプレートの掃除場所行を読み取る（注意書き行は除外）
    place_rows: Dict[str, int] = {}  # 場所名 -> 行番号
    data_end_row = data_start_row
    for row in ws_tmpl.iter_rows(min_row=data_start_row):
        place_cell = row[place_col - 1]  # 0インデックス
        val = place_cell.value
        if val and isinstance(val, str) and val.strip():
            if val.strip().startswith("・") or val.strip().startswith("※"):
                break
            place_rows[val.strip()] = place_cell.row
            data_end_row = place_cell.row

    # 日付ヘッダー行（ヘッダー行の1行上）に週の日付を書き込む
    d_row = _datum_row(header_row)
    for i, week in enumerate(weeks_sorted):
        col = assign_start_col + i
        ws_tmpl.cell(row=d_row, column=col, value=week_dates[week])

    # 余分な日付セルをクリア
    max_tmpl_col = ws_tmpl.max_column
    for col in range(assign_start_col + num_weeks, max_tmpl_col + 1):
        for row in range(d_row, data_end_row + 1):
            ws_tmpl.cell(row=row, column=col, value=None)

    # 掃除場所行の担当者セルをクリア（未記入状態に戻す）
    for row_num in place_rows.values():
        for i in range(num_weeks):
            ws_tmpl.cell(row=row_num, column=assign_start_col + i, value=None)

    # スケジュールデータを書き込む
    for entry in schedule_data:
        week = entry["week"]
        place = entry["place"]
        member = entry["member"]

        if week not in week_dates:
            continue

        # 場所名の完全一致をまず試みる
        matched_row = place_rows.get(place)

        # 完全一致しない場合は部分一致
        if matched_row is None:
            for tmpl_place, row_num in place_rows.items():
                if place in tmpl_place or tmpl_place in place:
                    matched_row = row_num
                    break

        if matched_row is None:
            continue

        week_idx = weeks_sorted.index(week)
        col = assign_start_col + week_idx
        ws_tmpl.cell(row=matched_row, column=col, value=member)

    wb_tmpl.save(filename)
    return True
