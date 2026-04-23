# gui/place_manager.py
import tkinter as tk
from tkinter import ttk, messagebox
from typing import List, Callable

from dialogs import place_input_dialog


class PlaceManagerWindow(tk.Toplevel):
    """
    掃除場所管理ウィンドウ
    - 男性用 / 女性用の場所をタブで切り替え
    - フロア・場所名・サポートを CRUD 編集可能
    """

    def __init__(
        self,
        parent,
        male_places: List[dict],
        female_places: List[dict],
        on_save: Callable[[List[dict], List[dict]], None],
    ):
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
        ttk.Button(bottom, text="保存して閉じる", command=self._save_and_close).grid(row=0, column=0, sticky=tk.E)

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def _setup_place_tab(self, frame, is_male: bool):
        columns = ("floor", "place", "support")
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=10)
        tree.heading("floor",   text="フロア")
        tree.heading("place",   text="掃除場所")
        tree.heading("support", text="サポート")
        tree.column("floor",   width=90,  anchor=tk.CENTER)
        tree.column("place",   width=200, anchor=tk.W)
        tree.column("support", width=100, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscroll=scrollbar.set)

        tree.grid(row=0, column=0, columnspan=4, sticky=(tk.N, tk.S, tk.E, tk.W))
        scrollbar.grid(row=0, column=4, sticky=(tk.N, tk.S))

        if is_male:
            self.male_place_tree = tree
            add_cmd  = self._add_male_place
            edit_cmd = self._edit_male_place
            del_cmd  = self._delete_male_place
        else:
            self.female_place_tree = tree
            add_cmd  = self._add_female_place
            edit_cmd = self._edit_female_place
            del_cmd  = self._delete_female_place

        ttk.Button(frame, text="＋",  width=3, command=add_cmd).grid( row=1, column=0, pady=10, padx=2, sticky=tk.W)
        ttk.Button(frame, text="✎",  width=3, command=edit_cmd).grid(row=1, column=1, pady=10, padx=2, sticky=tk.W)
        ttk.Button(frame, text="🗑", width=3, command=del_cmd).grid( row=1, column=2, pady=10, padx=2, sticky=tk.W)

        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

    def _load_places(self):
        for item in self.male_place_tree.get_children():
            self.male_place_tree.delete(item)
        for p in self.male_places:
            self.male_place_tree.insert("", tk.END, values=(p["floor"], p["name"], p["support"]))

        for item in self.female_place_tree.get_children():
            self.female_place_tree.delete(item)
        for p in self.female_places:
            self.female_place_tree.insert("", tk.END, values=(p["floor"], p["name"], p["support"]))

    @staticmethod
    def _get_selected_index(tree: ttk.Treeview) -> int | None:
        sel = tree.selection()
        if not sel:
            return None
        return tree.index(sel[0])

    # 男性用場所 CRUD
    def _add_male_place(self):
        result = place_input_dialog(self, "男性用掃除場所追加")
        if result:
            self.male_places.append(result)
            self._load_places()

    def _edit_male_place(self):
        idx = self._get_selected_index(self.male_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集する場所を選択してください。", parent=self)
            return
        current = self.male_places[idx]
        result = place_input_dialog(
            self, "男性用掃除場所編集",
            initial_name=current["name"],
            initial_floor=current["floor"],
            initial_support=current["support"],
        )
        if result:
            self.male_places[idx] = result
            self._load_places()

    def _delete_male_place(self):
        idx = self._get_selected_index(self.male_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除する場所を選択してください。", parent=self)
            return
        name = self.male_places[idx]["name"]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.male_places[idx]
            self._load_places()

    # 女性用場所 CRUD
    def _add_female_place(self):
        result = place_input_dialog(self, "女性用掃除場所追加")
        if result:
            self.female_places.append(result)
            self._load_places()

    def _edit_female_place(self):
        idx = self._get_selected_index(self.female_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "編集する場所を選択してください。", parent=self)
            return
        current = self.female_places[idx]
        result = place_input_dialog(
            self, "女性用掃除場所編集",
            initial_name=current["name"],
            initial_floor=current["floor"],
            initial_support=current["support"],
        )
        if result:
            self.female_places[idx] = result
            self._load_places()

    def _delete_female_place(self):
        idx = self._get_selected_index(self.female_place_tree)
        if idx is None:
            messagebox.showwarning("警告", "削除する場所を選択してください。", parent=self)
            return
        name = self.female_places[idx]["name"]
        if messagebox.askyesno("確認", f"{name} を削除しますか？", parent=self):
            del self.female_places[idx]
            self._load_places()

    def _save_and_close(self):
        self.on_save(self.male_places, self.female_places)
        self.destroy()
