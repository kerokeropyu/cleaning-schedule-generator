# gui/member_manager.py
import tkinter as tk
from tkinter import ttk, messagebox
from copy import deepcopy
from typing import List, Dict, Callable, Set

from dialogs import simple_input_dialog


class MemberManagerWindow(tk.Toplevel):
    """
    メンバー管理用ウィンドウ
    - ttk.Notebook で「男性」「女性」タブを切り替え
    - 各タブで CRUD + 有効/無効切替 + NG場所設定
    """

    def __init__(
        self,
        parent,
        male_members: List[dict],
        female_members: List[dict],
        male_places: List[str],
        female_places: List[str],
        male_place_ng: Dict[str, List[str]],
        female_place_ng: Dict[str, List[str]],
        on_save: Callable[[List[dict], List[dict], Dict[str, List[str]], Dict[str, List[str]]], None],
    ):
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
        for item in self.male_tree.get_children():
            self.male_tree.delete(item)
        for m in self.male_members:
            self.male_tree.insert("", tk.END, values=(m["name"], "○" if m.get("active") else "×"))

        for item in self.female_tree.get_children():
            self.female_tree.delete(item)
        for m in self.female_members:
            self.female_tree.insert("", tk.END, values=(m["name"], "○" if m.get("active") else "×"))

    @staticmethod
    def _get_selected_index(tree: ttk.Treeview) -> int | None:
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
        current_ng: Set[str] = set(self.male_place_ng.get(member_name, []))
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
        current_ng: Set[str] = set(self.female_place_ng.get(member_name, []))
        selected = self._multi_select_places(
            title=f"{member_name} のNG場所（女性用）",
            places=self.female_places,
            current_selection=current_ng,
        )
        if selected is not None:
            self.female_place_ng[member_name] = list(selected)

    # ---- NG場所選択ダイアログ ----------------------------------------------

    def _multi_select_places(self, title: str, places: List[str], current_selection: Set[str]) -> Set[str] | None:
        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        result: dict[str, Set[str] | None] = {"selection": None}

        frame = ttk.Frame(dialog, padding=10)
        frame.grid(row=0, column=0)

        ttk.Label(frame, text="NGにしたい場所を選択してください（複数可）").grid(
            row=0, column=0, columnspan=2, sticky=tk.W
        )

        listbox = tk.Listbox(frame, selectmode=tk.EXTENDED, width=30, height=10)
        listbox.grid(row=1, column=0, columnspan=2, pady=5)

        for p in places:
            listbox.insert(tk.END, p)

        for i, p in enumerate(places):
            if p in current_selection:
                listbox.selection_set(i)

        def on_ok():
            sel_indices = listbox.curselection()
            sel_places = {places[i] for i in sel_indices}
            result["selection"] = sel_places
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

    def _save_and_close(self):
        self.on_save(self.male_members, self.female_members, self.male_place_ng, self.female_place_ng)
        self.destroy()
