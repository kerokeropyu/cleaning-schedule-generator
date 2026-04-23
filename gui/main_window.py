# gui/main_window.py
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, date
from pathlib import Path
from copy import deepcopy
from typing import List, Dict

from tkcalendar import DateEntry

from config import load_config, save_members_and_ng, save_places
from scheduler import CleaningScheduler
from excel_exporter import create_schedule_excel, create_schedule_excel_from_template
from gui.member_manager import MemberManagerWindow
from gui.place_manager import PlaceManagerWindow



class CleaningSchedulerGUI:
    """掃除当番表作成ツールのGUI"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("掃除当番表作成ツール")
        self.root.geometry("1100x750")

        self._set_window_icon()

        # config.yaml 読み込み
        cfg = load_config()

        # メンバー状態（activeフラグ付きの dict のまま使う）
        self.male_members: List[dict] = deepcopy(cfg.male_members)
        self.female_members: List[dict] = deepcopy(cfg.female_members)

        # 掃除場所状態
        self.male_places: List[dict] = list(cfg.male_places)
        self.female_places: List[dict] = list(cfg.female_places)

        # NG場所設定
        self.male_place_ng: Dict[str, List[str]] = deepcopy(cfg.male_place_ng)
        self.female_place_ng: Dict[str, List[str]] = deepcopy(cfg.female_place_ng)

        # スケジュールと期間
        self.schedule_data: List[dict] = []
        self.current_first_monday: date | None = None
        self.current_last_friday: date | None = None

        self._setup_ui()

    def _set_window_icon(self):
        try:
            base_dir = Path(__file__).resolve().parent.parent
            icon_path = base_dir / "icon.png"
            if icon_path.exists():
                self._icon_img = tk.PhotoImage(file=str(icon_path))
                self.root.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _setup_ui(self):
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))

        # 上部コントロール
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))

        ttk.Label(control_frame, text="開始日:").grid(row=0, column=0, padx=5, sticky=tk.W)
        today = date.today()
        self.start_date_entry = DateEntry(
            control_frame,
            date_pattern="yyyy-mm-dd",
            width=12,
        )
        self.start_date_entry.set_date(today)
        self.start_date_entry.grid(row=0, column=1, padx=5, sticky=tk.W)

        ttk.Label(control_frame, text="週数:").grid(row=0, column=2, padx=5, sticky=tk.W)
        self.weeks_var = tk.IntVar(value=4)
        weeks_spin = ttk.Spinbox(
            control_frame,
            from_=1,
            to=52,
            textvariable=self.weeks_var,
            width=5,
        )
        weeks_spin.grid(row=0, column=3, padx=5, sticky=tk.W)

        generate_btn = ttk.Button(control_frame, text="当番表を作成", command=self._generate_schedule)
        generate_btn.grid(row=0, column=4, padx=10, sticky=tk.W)

        export_btn = ttk.Button(control_frame, text="Excelに出力", command=self._export_to_excel)
        export_btn.grid(row=0, column=5, padx=10, sticky=tk.W)

        manage_member_btn = ttk.Button(
            control_frame,
            text="メンバー管理",
            command=self._open_member_manager,
        )
        manage_member_btn.grid(row=0, column=6, padx=10, sticky=tk.W)

        manage_place_btn = ttk.Button(
            control_frame,
            text="掃除場所管理",
            command=self._open_place_manager,
        )
        manage_place_btn.grid(row=0, column=7, padx=10, sticky=tk.W)

        # 当番表プレビュー
        result_frame = ttk.LabelFrame(main_frame, text="当番表プレビュー", padding=10)
        result_frame.grid(row=1, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))

        columns = ("week", "date", "gender", "member", "place")
        self.tree = ttk.Treeview(result_frame, columns=columns, show="headings", height=22)

        self.tree.heading("week", text="週")
        self.tree.heading("date", text="期間")
        self.tree.heading("gender", text="性別")
        self.tree.heading("member", text="担当者")
        self.tree.heading("place", text="掃除場所")

        self.tree.column("week", width=50, anchor=tk.CENTER)
        self.tree.column("date", width=200, anchor=tk.CENTER)
        self.tree.column("gender", width=60, anchor=tk.CENTER)
        self.tree.column("member", width=120, anchor=tk.CENTER)
        self.tree.column("place", width=260, anchor=tk.W)

        scrollbar = ttk.Scrollbar(result_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)

        self.tree.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))

        # 下部終了ボタン
        bottom_frame = ttk.Frame(main_frame)
        bottom_frame.grid(row=2, column=0, sticky=(tk.E, tk.S), pady=(10, 0))
        exit_btn = ttk.Button(bottom_frame, text="終了", command=self.root.destroy)
        exit_btn.grid(row=0, column=0, sticky=tk.E)

        # レイアウト
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(1, weight=1)
        result_frame.columnconfigure(0, weight=1)
        result_frame.rowconfigure(0, weight=1)

    # --- メンバー・場所管理 -------------------------------------------------

    def _open_member_manager(self):
        male_place_names = [p["name"] for p in self.male_places]
        female_place_names = [p["name"] for p in self.female_places]
        MemberManagerWindow(
            self.root,
            self.male_members,
            self.female_members,
            male_place_names,
            female_place_names,
            self.male_place_ng,
            self.female_place_ng,
            on_save=self._update_members_and_ng,
        )

    def _update_members_and_ng(
        self,
        male_members: List[dict],
        female_members: List[dict],
        male_place_ng: Dict[str, List[str]],
        female_place_ng: Dict[str, List[str]],
    ):
        self.male_members = deepcopy(male_members)
        self.female_members = deepcopy(female_members)
        self.male_place_ng = deepcopy(male_place_ng)
        self.female_place_ng = deepcopy(female_place_ng)

        # ここで config.yaml にも反映
        try:
            save_members_and_ng(
                male_members=self.male_members,
                female_members=self.female_members,
                male_place_ng=self.male_place_ng,
                female_place_ng=self.female_place_ng,
            )
        except Exception as e:
            messagebox.showerror("エラー", f"config.yaml への保存に失敗しました:\n{e}")

    def _open_place_manager(self):
        PlaceManagerWindow(
            self.root,
            self.male_places,
            self.female_places,
            on_save=self._update_places,
        )

    def _update_places(self, male_places: List[dict], female_places: List[dict]):
        self.male_places = list(male_places)
        self.female_places = list(female_places)

        # config.yaml にも反映
        try:
            save_places(
                male_places=self.male_places,
                female_places=self.female_places,
            )
        except Exception as e:
            messagebox.showerror("エラー", f"config.yaml への保存に失敗しました:\n{e}")

    # --- スケジュール生成 ----------------------------------------------------

    def _generate_schedule(self):
        try:
            start_date = self.start_date_entry.get_date()
            if isinstance(start_date, datetime):
                start_date = start_date.date()

            weeks = self.weeks_var.get()
            if weeks <= 0:
                raise ValueError("週数は1以上を指定してください。")

            scheduler = CleaningScheduler(
                self.male_members,
                self.female_members,
                self.male_places,
                self.female_places,
                self.male_place_ng,
                self.female_place_ng,
            )
            schedule, first_monday, last_friday = scheduler.generate_schedule(start_date, weeks)

            self.schedule_data = schedule
            self.current_first_monday = first_monday
            self.current_last_friday = last_friday

            for item in self.tree.get_children():
                self.tree.delete(item)

            for entry in self.schedule_data:
                self.tree.insert(
                    "",
                    tk.END,
                    values=(
                        entry["week"],
                        entry["date"],
                        entry["gender"],
                        entry["member"],
                        entry["place"],
                    ),
                )

            messagebox.showinfo(
                "成功",
                f"{weeks}週分の当番表を生成しました\n"
                f"期間: {first_monday.strftime('%Y/%m/%d')} ～ {last_friday.strftime('%Y/%m/%d')}",
            )

        except Exception as e:
            messagebox.showerror("エラー", f"当番表の生成に失敗しました:\n{e}")

    # --- Excel出力 -----------------------------------------------------------

    def _export_to_excel(self):
        if not self.schedule_data:
            messagebox.showwarning("警告", "先に当番表を生成してください")
            return

        if self.current_first_monday and self.current_last_friday:
            default_name = (
                f"掃除当番表_"
                f"{self.current_first_monday.strftime('%Y%m%d')}"
                f"-{self.current_last_friday.strftime('%Y%m%d')}.xlsx"
            )
        else:
            default_name = "掃除当番表.xlsx"

        filename = filedialog.asksaveasfilename(
            title="Excelファイルを保存",
            initialfile=default_name,
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
        )
        if not filename:
            return

        try:
            # まずテンプレートベース出力を試みる
            used_template = create_schedule_excel_from_template(filename, self.schedule_data)
            if used_template:
                messagebox.showinfo(
                    "成功",
                    f"テンプレートを使ってExcelファイルを保存しました:\n{filename}",
                )
            else:
                # template/ フォルダがない場合は従来の形式で出力
                create_schedule_excel(filename, self.schedule_data)
                messagebox.showinfo(
                    "成功",
                    f"Excelファイルを保存しました（テンプレートなし）:\n{filename}\n\n"
                    f"ヒント: template/ フォルダにテンプレートファイルを置くと自動で使用されます。",
                )
        except Exception as e:
            messagebox.showerror("エラー", f"Excelファイルの保存に失敗しました:\n{e}")
