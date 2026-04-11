from __future__ import annotations

import copy
from pathlib import Path
from typing import Dict, List

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def create_schedule_excel(filename: str, schedule_data: List[Dict]) -> None:
    """
    テンプレートなしで従来通り新規作成するExcel出力関数。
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


# テンプレート内の掃除場所列（C列相当）の値とシート行番号のマッピングを構築するヘルパー
# "26年2月"シートの形式基準：
#   行1: "掃除担当表"
#   行2: 日付ヘッダ（D列以降）
#   行3: ヘッダ行（フロア、掃除場所、担当者…）
#   行4～: 掃除場所データ行。C列=場所名、D列以降=担当者

DATUM_ROW = 2    # 日付ヘッダ行
HEADER_ROW = 3   # 列ヘッダ行（フロア、掃除場所、担当者）
DATA_START_ROW = 4  # データ開始行
PLACE_COL = 3    # 掃除場所列（C列）
ASSIGN_START_COL = 4  # 担当者開始列（D列）


def create_schedule_excel_from_template(
    filename: str,
    schedule_data: List[Dict],
    template_path: str | Path | None = None,
) -> bool:
    """
    テンプレートxlsxをベースに、掃除当番表を生成する。

    テンプレートの構造（　26年2月」シート基準）：
      - A1: "掃除担当表"タイトル
      - 2行目: D列以降に週の日付
      - 3行目: ヘッダ（フロア、掃除場所、担当者…）
      - 4行目以降: 掃除場所のデータ行、C列=場所名
      - 下部: 注意書きやメンバーリストはテンプレートからそのまま引き継ぎ

    成功時は True、テンプレートが見つからない場合は False。
    """
    from openpyxl import load_workbook

    # テンプレートパスの解決
    if template_path is None:
        template_path = _get_template_path()
    if template_path is None:
        return False

    template_path = Path(template_path)
    if not template_path.exists():
        return False

    # テンプレートを読み込み、最新シートを複製して使用
    wb_tmpl = load_workbook(template_path)

    # "最新"のシートを展開：末尾からデータ行のあるシートを探す
    # ユーザー指定なしの場合は　26年2月」シートを優先使用
    PREFERRED_SHEET = "26年2月"
    if PREFERRED_SHEET in wb_tmpl.sheetnames:
        ws_tmpl = wb_tmpl[PREFERRED_SHEET]
    else:
        # フォールバック: 最後のシート
        ws_tmpl = wb_tmpl.worksheets[-1]

    # スケジュールデータを整理
    if not schedule_data:
        wb_tmpl.save(filename)
        return True

    week_dates: Dict[int, str] = {}
    for entry in schedule_data:
        week_dates[entry["week"]] = entry["date"]
    weeks_sorted = sorted(week_dates.keys())
    num_weeks = len(weeks_sorted)

    # テンプレートの掃除場所行を読み取る（個人名は一切参照しない）
    # C列（PLACE_COL=3）に場所名が入っている行を探す
    place_rows: Dict[str, int] = {}  # 場所名 -> 行番号
    data_end_row = DATA_START_ROW
    for row in ws_tmpl.iter_rows(min_row=DATA_START_ROW):
        place_cell = row[PLACE_COL - 1]  # 0インデックス
        val = place_cell.value
        if val and isinstance(val, str) and val.strip():
            # 注意書き文か場所名かを判別：先頭が「・」や「※」ならノートかぎ
            if val.strip().startswith("・") or val.strip().startswith("※"):
                break
            place_rows[val.strip()] = place_cell.row
            data_end_row = place_cell.row

    # --- テンプレートの日付セルを書き換え（DATUM_ROW, D列以降） ---
    for i, week in enumerate(weeks_sorted):
        col = ASSIGN_START_COL + i
        ws_tmpl.cell(row=DATUM_ROW, column=col, value=week_dates[week])

    # 余分な日付セルをクリア（テンプレートが上辺スロットより少ない週数の場合）
    max_tmpl_col = ws_tmpl.max_column
    for col in range(ASSIGN_START_COL + num_weeks, max_tmpl_col + 1):
        for row in range(DATUM_ROW, data_end_row + 1):
            ws_tmpl.cell(row=row, column=col, value=None)

    # --- 掃除場所行の担当者セルをクリア（未記入状態に戻す） ---
    for place, row_num in place_rows.items():
        for i in range(num_weeks):
            col = ASSIGN_START_COL + i
            cell = ws_tmpl.cell(row=row_num, column=col)
            cell.value = None

    # --- スケジュールデータを書き込む ---
    # テンプレート内の場所名とスケジュールの場所名をマッチング
    for entry in schedule_data:
        week = entry["week"]
        place = entry["place"]
        member = entry["member"]

        if week not in week_dates:
            continue

        # 場所名の完全一致をまず試みる
        matched_row = place_rows.get(place)

        # 完全一致しない場合は部分一致を試みる
        if matched_row is None:
            for tmpl_place, row_num in place_rows.items():
                if place in tmpl_place or tmpl_place in place:
                    matched_row = row_num
                    break

        if matched_row is None:
            continue

        week_idx = weeks_sorted.index(week)
        col = ASSIGN_START_COL + week_idx
        cell = ws_tmpl.cell(row=matched_row, column=col)
        cell.value = member

    wb_tmpl.save(filename)
    return True
