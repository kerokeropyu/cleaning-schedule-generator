#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
掃除当番表作成ツール
総務部の掃除当番を週単位でローテーション管理し、Excel出力するGUIアプリ
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, date, timedelta
from pathlib import Path
from copy import deepcopy

from tkcalendar import DateEntry  # pip install tkcalendar
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


# ==== 初期デフォルト設定（起動時の初期状態） ================================

DEFAULT_MALE_MEMBERS = [
    {"name": "Aさん", "active": True},
    {"name": "Bさん", "active": True},
    {"name": "Cさん", "active": True},
    {"name": "Dさん", "active": True},
]

DEFAULT_FEMALE_MEMBERS = [
    {"name": "Eさん", "active": True},
    {"name": "Fさん", "active": True},
    {"name": "Gさん", "active": True},
    {"name": "Hさん", "active": True},
    {"name": "Iさん", "active": True},
]

# 掃除場所（起動時デフォルト）
DEFAULT_MALE_PLACES = ["男子トイレ", "サポート", "階段室", "駐車場", "総務室"]
DEFAULT_FEMALE_PLACES = ["女性トイレ", "女性お客様トイレ", "会議室", "花の世話", "ロビー"]

# 男性メンバーが増えたときの階段室分割設定
STAIRS_SPLIT_THRESHOLD = 6  # 6人以上になったら階段室を2つに分割
DEFAULT_MALE_PLACES_EXTENDED = ["男子トイレ", "階段室(1-2F)", "階段室(3-5F)", "駐車場", "総務室"]

ALLOW_MULTIPLE_PLACES_PER_PERSON = True  # 今は未使用（将来拡張用）


# ==== スケジューラロジック ===================================================

class CleaningScheduler:
    """掃除当番スケジュール生成クラス"""

    def __init__(self, male_members, female_members,
                 male_places, female_places,
                 male_place_ng, female_place_ng,
                 stairs_split_threshold=STAIRS_SPLIT_THRESHOLD,
                 male_places_extended=None):
        """
        Args:
            male_members: [{"name": str, "active": bool}, ...]
            female_members: [{"name": str, "active": bool}, ...]
            male_places: [str, ...]  # GUIで管理した男性用掃除場所
            female_places: [str, ...]
            male_place_ng: {member_name: [place1, place2, ...], ...}
            female_place_ng: 同上
        """
        self.male_members = [m for m in male_members if m.get("active")]
        self.female_members = [m for m in female_members if m.get("active")]

        self.male_place_ng = male_place_ng or {}
        self.female_place_ng = female_place_ng or {}

        self.stairs_split_threshold = stairs_split_threshold
        self.male_places_extended = male_places_extended or DEFAULT_MALE_PLACES_EXTENDED

        # 男性側の掃除場所を人数によって調整（階段室分割ロジック）
        if len(self.male_members) >= self.stairs_split_threshold:
            # extended を優先しつつ、GUI側で追加された場所も残したいのでマージする
            base_names = set(DEFAULT_MALE_PLACES_EXTENDED)
            merged = list(self.male_places_extended)
            for p in male_places:
                if p not in merged:
                    merged.append(p)
            self.male_places = merged
        else:
            self.male_places = list(male_places)

        self.female_places = list(female_places)

    @staticmethod
    def normalize_to_monday(d: date) -> date:
        """任意の日付 d を、その週の月曜日に正規化する"""
        return d - timedelta(days=d.weekday())

    def generate_schedule(self, start_date: date, weeks: int):
        """
        当番表を生成する（週はすべて「月〜金」の5日扱い）

        Returns:
            schedule: list[dict]
            first_monday: date
            last_friday: date
        """
        base_monday = self.normalize_to_monday(start_date)

        schedule = []
        for week in range(weeks):
            week_start = base_monday + timedelta(weeks=week)
            week_end = week_start + timedelta(days=4)  # 金曜
            date_range = f"{week_start.strftime('%Y/%m/%d')}-{week_end.strftime('%m/%d')}"

            male_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.male_members],
                places=self.male_places,
                week_index=week,
                date_range=date_range,
                gender="男性",
                place_ng=self.male_place_ng,
            )
            female_week = self._generate_rotation_for_week(
                members=[m["name"] for m in self.female_members],
                places=self.female_places,
                week_index=week,
                date_range=date_range,
                gender="女性",
                place_ng=self.female_place_ng,
            )

            schedule.extend(male_week)
            schedule.extend(female_week)

        first_monday = base_monday
        last_friday = base_monday + timedelta(weeks=weeks - 1, days=4)
        return schedule, first_monday, last_friday

    def _generate_rotation_for_week(self, members, places, week_index, date_range, gender, place_ng):
        """
        1週間分のローテーションを生成（NG場所を考慮）

        NGで全員がその場所を担当できない場合、その場所は空欄（割り当てなし）。
        """
        result = []
        num_members = len(members)
        num_places = len(places)

        if num_members == 0 or num_places == 0:
            return result

        for i, place in enumerate(places):
            # ベースインデックス
            base_index = (week_index + i) % num_members

            assigned_member = None

            for offset in range(num_members):
                idx = (base_index + offset) % num_members
                candidate = members[idx]
                ng_list = place_ng.get(candidate, [])
                if place in ng_list:
                    continue
                assigned_member = candidate
                break

            if assigned_member is None:
                # 全員NGの場合は空欄扱いにする
                continue

            result.append({
                "week": week_index + 1,
                "date": date_range,
                "gender": gender,
                "member": assigned_member,
                "place": place,
            })

        return result


# ==== シンプル入力ダイアログ ================================================

def simple_input_dialog(parent, title, prompt, initial=""):
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()

    value = {"text": None}

    def on_ok():
        value["text"] = entry.get().strip()
        dialog.destroy()

    def on_cancel():
        dialog.destroy()

    frame = ttk.Frame(dialog, padding=10)
    frame.grid(row=0, column=0)

    ttk.Label(frame, text=prompt).grid(row=0, column=0, columnspan=2, sticky=tk.W)
    entry = ttk.Entry(frame, width=30)
    entry.insert(0, initial)
    entry.grid(row=1, column=0, columnspan=2, pady=5)
    entry.focus_set()

    ok_btn = ttk.Button(frame, text="OK", command=on_ok)
    cancel_btn = ttk.Button(frame, text="キャンセル", command=on_cancel)
    ok_btn.grid(row=2, column=0, pady=5, padx=5, sticky=tk.E)
    cancel_btn.grid(row=2, column=1, pady=5, padx=5, sticky=tk.W)

    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    dialog.geometry(f"+{px + 80}+{py + 80}")

    dialog.wait_window()
    return value["text"]


# ==== メンバー管理 + NG場所設定 ==============================================

class MemberManagerWindow(tk.Toplevel):
    """
    メンバー管理用ウィンドウ
    - ttk.Notebook で「男性」「女性」タブを切り替え
    - 各タブで CRUD + 有効/無効切替 + NG場所設定
    """

    def __init__(self, parent,
                 male_members, female_members,
                 male_places, female_places,
                 male_place_ng, female_place_ng,
                 on_save):
        """
        Args:
            male_members / female_members: [{"name": str, "active": bool}, ...]
            male_places / female_places: [str, ...]
            male_place_ng / female_place_ng: {member_name: [place1, place2], ...}
            on_save: (male_members, female_members, male_place_ng, female_place_ng) -> None
        """
        super().__init__(parent)
        self.title("メンバー管理")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.male_members = deepcopy(male_members)
        self.female_members = deepcopy(female_members)
        self.male_places = list(male_places)
        self.female_places = list(female_places)
        self.male_place_ng = deepcopy(male_place_ng)
        self.female_place_ng = deepcopy(female_place_ng)
        self.on_save = on_save

        self._setup_ui()
        self._load_members()

        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        self.geometry(f"+{px + 80}+{py + 80}")

    def _setup_ui(self):
        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), padx=10, pady=10)

        self.male_frame = ttk.Frame(notebook, padding=10)
        self.female_frame = ttk.Frame(notebook, padding=10)
        notebook.add(self.male_frame, text="男性")
        notebook.add(self.female_frame, text="女性")

        self._setup_member_tab(self.male_frame, is_male=True)
        self._setup_member_tab(self.female_frame, is_male=False)

        bottom = ttk.Frame(self)
        bottom.grid(row=1, column=0, sticky=(tk.E, tk.S), padx=10, pady=(0, 10))
        close_btn = ttk.Button(bottom, text="保存して閉じる", command=self._save_and_close)
        close_btn.grid(row=0, column=0, sticky=tk.E)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def _setup_member_tab(self, frame, is_male: bool):
        columns = ("name", "active")
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        tree.heading("name", text="名前")
        tree.heading("active", text="有効")
        tree.column("name", width=150, anchor=tk.W)
        tree.column("active", width=60, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.grid(row=0, column=0, columnspan=5, sticky=(tk.N, tk.S, tk.E, tk.W))
        scrollbar.grid(row=0, column=5, sticky=(tk.N, tk.S))

        add_text = "＋"
        edit_text = "✎"
        delete_text = "🗑"

        if is_male:
            self.male_tree = tree
            add_cmd = self._add_male
            edit_cmd = self._edit_male
            del_cmd = self._delete_male
            toggle_cmd = self._toggle_male_active
            ng_cmd = self._set_male_ng
        else:
            self.female_tree = tree
            add_cmd = self._add_female
            edit_cmd = self._edit_female
            del_cmd = self._delete_female
            toggle_cmd = self._toggle_female_active
            ng_cmd = self._set_female_ng

        add_btn = ttk.Button(frame, text=add_text, width=3, command=add_cmd)
        edit_btn = ttk.Button(frame, text=edit_text, width=3, command=edit_cmd)
        delete_btn = ttk.Button(frame, text=delete_text, width=3, command=del_cmd)
        toggle_btn = ttk.Button(frame, text="有効/無効", command=toggle_cmd)
        ng_btn = ttk.Button(frame, text="NG場所設定", command=ng_cmd)

        add_btn.grid(row=1, column=0, pady=10, padx=2, sticky=tk.W)
        edit_btn.grid(row=1, column=1, pady=10, padx=2, sticky=tk.W)
        delete_btn.grid(row=1, column=2, pady=10, padx=2, sticky=tk.W)
        toggle_btn.grid(row=1, column=3, pady=10, padx=2, sticky=tk.W)
        ng_btn.grid(row=1, column=4, pady=10, padx=2, sticky=tk.W)

        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

    def _load_members(self):
        # 男性
        for item in self.male_tree.get_children():
            self.male_tree.delete(item)
        for m in self.male_members:
            self.male_tree.insert("", tk.END, values=(m["name"], "○" if m.get("active") else "×"))

        # 女性
        for item in self.female_tree.get_children():
            self.female_tree.delete(item)
        for m in self.female_members:
            self.female_tree.insert("", tk.END, values=(m["name"], "○" if m.get("active") else "×"))

    @staticmethod
    def _get_selected_index(tree):
        sel = tree.selection()
        if not sel:
            return None
        item_id = sel[0]
        return tree.index(item_id)

    # ---- 男性 CRUD ----

    def _add_male(self):
        name = simple_input_dialog(self, "男性メンバー追加", "名前を入力してください:")
        if name:
            self.male_members.append({"name": name, "active": True})
            self._load_members()

    def _edit_male(self):
        idx = self._get_selected_index(self.male_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集するメンバーを選択してください。", parent=self)
            return
        current_name = self.male_members[idx]["name"]
        name = simple_input_dialog(self, "男性メンバー編集", "名前を入力してください:", initial=current_name)
        if name:
            # NG設定のキーもリネーム
            old_name = self.male_members[idx]["name"]
            self.male_members[idx]["name"] = name
            if old_name in self.male_place_ng:
                self.male_place_ng[name] = self.male_place_ng.pop(old_name)
            self._load_members()

    def _delete_male(self):
        idx = self._get_selected_index(self.male_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除するメンバーを選択してください。", parent=self)
            return
        name = self.male_members[idx]["name"]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.male_members[idx]
            self.male_place_ng.pop(name, None)
            self._load_members()

    def _toggle_male_active(self):
        idx = self._get_selected_index(self.male_tree)
        if idx is None:
            messagebox.showwarning("警告", "対象のメンバーを選択してください。", parent=self)
            return
        self.male_members[idx]["active"] = not self.male_members[idx]["active"]
        self._load_members()

    def _set_male_ng(self):
        idx = self._get_selected_index(self.male_tree)
        if idx is None:
            messagebox.showwarning("警告", "NG場所を設定するメンバーを選択してください。", parent=self)
            return
        member_name = self.male_members[idx]["name"]
        current_ng = set(self.male_place_ng.get(member_name, []))
        selected = self._multi_select_places(
            title=f"{member_name} のNG場所（男性用）",
            places=self.male_places,
            current_selection=current_ng,
        )
        if selected is not None:
            self.male_place_ng[member_name] = list(selected)

    # ---- 女性 CRUD ----

    def _add_female(self):
        name = simple_input_dialog(self, "女性メンバー追加", "名前を入力してください:")
        if name:
            self.female_members.append({"name": name, "active": True})
            self._load_members()

    def _edit_female(self):
        idx = self._get_selected_index(self.female_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集するメンバーを選択してください。", parent=self)
            return
        current_name = self.female_members[idx]["name"]
        name = simple_input_dialog(self, "女性メンバー編集", "名前を入力してください:", initial=current_name)
        if name:
            old_name = self.female_members[idx]["name"]
            self.female_members[idx]["name"] = name
            if old_name in self.female_place_ng:
                self.female_place_ng[name] = self.female_place_ng.pop(old_name)
            self._load_members()

    def _delete_female(self):
        idx = self._get_selected_index(self.female_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除するメンバーを選択してください。", parent=self)
            return
        name = self.female_members[idx]["name"]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.female_members[idx]
            self.female_place_ng.pop(name, None)
            self._load_members()

    def _toggle_female_active(self):
        idx = self._get_selected_index(self.female_tree)
        if idx is None:
            messagebox.showwarning("警告", "対象のメンバーを選択してください。", parent=self)
            return
        self.female_members[idx]["active"] = not self.female_members[idx]["active"]
        self._load_members()

    def _set_female_ng(self):
        idx = self._get_selected_index(self.female_tree)
        if idx is None:
            messagebox.showwarning("警告", "NG場所を設定するメンバーを選択してください。", parent=self)
            return
        member_name = self.female_members[idx]["name"]
        current_ng = set(self.female_place_ng.get(member_name, []))
        selected = self._multi_select_places(
            title=f"{member_name} のNG場所（女性用）",
            places=self.female_places,
            current_selection=current_ng,
        )
        if selected is not None:
            self.female_place_ng[member_name] = list(selected)

    # ---- NG場所選択ダイアログ ----------------------------------------------

    def _multi_select_places(self, title, places, current_selection):
        """
        Listbox(extended) で複数選択する簡易ダイアログ
        """
        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        result = {"selection": None}

        frame = ttk.Frame(dialog, padding=10)
        frame.grid(row=0, column=0)

        ttk.Label(frame, text="NGにしたい場所を選択してください（複数可）").grid(
            row=0, column=0, columnspan=2, sticky=tk.W
        )

        listbox = tk.Listbox(frame, selectmode=tk.EXTENDED, width=30, height=10)
        listbox.grid(row=1, column=0, columnspan=2, pady=5)

        for p in places:
            listbox.insert(tk.END, p)

        # 既存選択を反映
        for i, p in enumerate(places):
            if p in current_selection:
                listbox.selection_set(i)

        def on_ok():
            sel_indices = listbox.curselection()
            sel_places = [places[i] for i in sel_indices]
            result["selection"] = set(sel_places)
            dialog.destroy()

        def on_cancel():
            dialog.destroy()

        ok_btn = ttk.Button(frame, text="OK", command=on_ok)
        cancel_btn = ttk.Button(frame, text="キャンセル", command=on_cancel)
        ok_btn.grid(row=2, column=0, pady=5, padx=5, sticky=tk.E)
        cancel_btn.grid(row=2, column=1, pady=5, padx=5, sticky=tk.W)

        px = self.winfo_rootx()
        py = self.winfo_rooty()
        dialog.geometry(f"+{px + 80}+{py + 80}")

        dialog.wait_window()
        return result["selection"]

    # ---- 保存 --------------------------------------------------------------

    def _save_and_close(self):
        self.on_save(self.male_members, self.female_members,
                     self.male_place_ng, self.female_place_ng)
        self.destroy()


# ==== 掃除場所管理画面 =======================================================

class PlaceManagerWindow(tk.Toplevel):
    """
    掃除場所管理ウィンドウ
    - 男性用 / 女性用の場所をタブで切り替え
    - CRUD で場所名を編集可能
    """

    def __init__(self, parent, male_places, female_places, on_save):
        super().__init__(parent)
        self.title("掃除場所管理")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.male_places = list(male_places)
        self.female_places = list(female_places)
        self.on_save = on_save

        self._setup_ui()
        self._load_places()

        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        self.geometry(f"+{px + 80}+{py + 80}")

    def _setup_ui(self):
        notebook = ttk.Notebook(self)
        notebook.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), padx=10, pady=10)

        self.male_frame = ttk.Frame(notebook, padding=10)
        self.female_frame = ttk.Frame(notebook, padding=10)
        notebook.add(self.male_frame, text="男性用")
        notebook.add(self.female_frame, text="女性用")

        self._setup_place_tab(self.male_frame, is_male=True)
        self._setup_place_tab(self.female_frame, is_male=False)

        bottom = ttk.Frame(self)
        bottom.grid(row=1, column=0, sticky=(tk.E, tk.S), padx=10, pady=(0, 10))
        close_btn = ttk.Button(bottom, text="保存して閉じる", command=self._save_and_close)
        close_btn.grid(row=0, column=0, sticky=tk.E)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def _setup_place_tab(self, frame, is_male: bool):
        columns = ("place",)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        tree.heading("place", text="掃除場所")
        tree.column("place", width=200, anchor=tk.W)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.grid(row=0, column=0, columnspan=4, sticky=(tk.N, tk.S, tk.E, tk.W))
        scrollbar.grid(row=0, column=4, sticky=(tk.N, tk.S))

        add_text = "＋"
        edit_text = "✎"
        delete_text = "🗑"

        if is_male:
            self.male_place_tree = tree
            add_cmd = self._add_male_place
            edit_cmd = self._edit_male_place
            del_cmd = self._delete_male_place
        else:
            self.female_place_tree = tree
            add_cmd = self._add_female_place
            edit_cmd = self._edit_female_place
            del_cmd = self._delete_female_place

        add_btn = ttk.Button(frame, text=add_text, width=3, command=add_cmd)
        edit_btn = ttk.Button(frame, text=edit_text, width=3, command=edit_cmd)
        delete_btn = ttk.Button(frame, text=delete_text, width=3, command=del_cmd)

        add_btn.grid(row=1, column=0, pady=10, padx=2, sticky=tk.W)
        edit_btn.grid(row=1, column=1, pady=10, padx=2, sticky=tk.W)
        delete_btn.grid(row=1, column=2, pady=10, padx=2, sticky=tk.W)

        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

    def _load_places(self):
        for item in self.male_place_tree.get_children():
            self.male_place_tree.delete(item)
        for p in self.male_places:
            self.male_place_tree.insert("", tk.END, values=(p,))

        for item in self.female_place_tree.get_children():
            self.female_place_tree.delete(item)
        for p in self.female_places:
            self.female_place_tree.insert("", tk.END, values=(p,))

    @staticmethod
    def _get_selected_index(tree):
        sel = tree.selection()
        if not sel:
            return None
        item_id = sel[0]
        return tree.index(item_id)

    # 男性用場所 CRUD
    def _add_male_place(self):
        name = simple_input_dialog(self, "男性用掃除場所追加", "場所名を入力してください:")
        if name:
            self.male_places.append(name)
            self._load_places()

    def _edit_male_place(self):
        idx = self._get_selected_index(self.male_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集する場所を選択してください。", parent=self)
            return
        current = self.male_places[idx]
        name = simple_input_dialog(self, "男性用掃除場所編集", "場所名を入力してください:", initial=current)
        if name:
            self.male_places[idx] = name
            self._load_places()

    def _delete_male_place(self):
        idx = self._get_selected_index(self.male_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除する場所を選択してください。", parent=self)
            return
        name = self.male_places[idx]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.male_places[idx]
            self._load_places()

    # 女性用場所 CRUD
    def _add_female_place(self):
        name = simple_input_dialog(self, "女性用掃除場所追加", "場所名を入力してください:")
        if name:
            self.female_places.append(name)
            self._load_places()

    def _edit_female_place(self):
        idx = self._get_selected_index(self.female_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集する場所を選択してください。", parent=self)
            return
        current = self.female_places[idx]
        name = simple_input_dialog(self, "女性用掃除場所編集", "場所名を入力してください:", initial=current)
        if name:
            self.female_places[idx] = name
            self._load_places()

    def _delete_female_place(self):
        idx = self._get_selected_index(self.female_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除する場所を選択してください。", parent=self)
            return
        name = self.female_places[idx]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.female_places[idx]
            self._load_places()

    def _save_and_close(self):
        self.on_save(self.male_places, self.female_places)
        self.destroy()


# ==== メインGUI ===============================================================

class CleaningSchedulerGUI:
    """掃除当番表作成ツールのGUI"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("掃除当番表作成ツール")
        self.root.geometry("1100x750")

        self._set_window_icon()

        # メンバー状態
        self.male_members = deepcopy(DEFAULT_MALE_MEMBERS)
        self.female_members = deepcopy(DEFAULT_FEMALE_MEMBERS)

        # 掃除場所状態
        self.male_places = list(DEFAULT_MALE_PLACES)
        self.female_places = list(DEFAULT_FEMALE_PLACES)

        # NG場所設定: {name: [place1, place2], ...}
        self.male_place_ng = {}
        self.female_place_ng = {}

        # スケジュールと期間
        self.schedule_data = []
        self.current_first_monday: date | None = None
        self.current_last_friday: date | None = None

        self._setup_ui()

    def _set_window_icon(self):
        try:
            base_dir = Path(__file__).resolve().parent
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
        MemberManagerWindow(
            self.root,
            self.male_members,
            self.female_members,
            self.male_places,
            self.female_places,
            self.male_place_ng,
            self.female_place_ng,
            on_save=self._update_members_and_ng,
        )

    def _update_members_and_ng(self, male_members, female_members,
                               male_place_ng, female_place_ng):
        self.male_members = deepcopy(male_members)
        self.female_members = deepcopy(female_members)
        self.male_place_ng = deepcopy(male_place_ng)
        self.female_place_ng = deepcopy(female_place_ng)

    def _open_place_manager(self):
        PlaceManagerWindow(
            self.root,
            self.male_places,
            self.female_places,
            on_save=self._update_places,
        )

    def _update_places(self, male_places, female_places):
        self.male_places = list(male_places)
        self.female_places = list(female_places)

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
            self._create_excel(filename)
            messagebox.showinfo("成功", f"Excelファイルを保存しました:\n{filename}")
        except Exception as e:
            messagebox.showerror("エラー", f"Excelファイルの保存に失敗しました:\n{e}")

    def _create_excel(self, filename: str):
        """
        Excelファイルを作成
          - A列: 掃除場所（男性→女性の順）
          - 1行目: 期間(YYYY/MM/DD-MM/DD)
          - セル: メンバー名（複数ならカンマ区切り）
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "掃除当番"

        if not self.schedule_data:
            wb.save(filename)
            return

        header_font = Font(bold=True, size=11)
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        border_side = Side(style="thin", color="000000")
        border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

        # 週ごとの期間（列ヘッダ）
        week_dates = {}
        for entry in self.schedule_data:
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
        def ordered_places(gender: str):
            seen = set()
            result = []
            for e in self.schedule_data:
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

        place_to_row = {}
        for idx, place in enumerate(all_places, start=2):
            row = idx
            place_to_row[place] = row
            cell = ws.cell(row=row, column=1, value=place)
            cell.border = border
            cell.alignment = Alignment(horizontal="left", vertical="center")

        for entry in self.schedule_data:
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


def main():
    root = tk.Tk()
    app = CleaningSchedulerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
