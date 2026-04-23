# dialogs.py
import tkinter as tk
from tkinter import ttk


def simple_input_dialog(parent, title: str, prompt: str, initial: str = "") -> str | None:
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()

    value: dict[str, str | None] = {"text": None}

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


def place_input_dialog(
    parent,
    title: str,
    initial_name: str = "",
    initial_floor: str = "",
    initial_support: str = "",
) -> dict | None:
    """掃除場所の追加/編集ダイアログ。{"name", "floor", "support"} を返す。"""
    dialog = tk.Toplevel(parent)
    dialog.title(title)
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()

    result: dict = {"value": None}

    def on_ok():
        name = name_entry.get().strip()
        if not name:
            return
        result["value"] = {
            "name": name,
            "floor": floor_entry.get().strip(),
            "support": support_entry.get().strip(),
        }
        dialog.destroy()

    def on_cancel():
        dialog.destroy()

    frame = ttk.Frame(dialog, padding=10)
    frame.grid(row=0, column=0)

    ttk.Label(frame, text="場所名:").grid(row=0, column=0, sticky=tk.W, pady=3)
    name_entry = ttk.Entry(frame, width=28)
    name_entry.insert(0, initial_name)
    name_entry.grid(row=0, column=1, pady=3, padx=5)
    name_entry.focus_set()

    ttk.Label(frame, text="フロア:").grid(row=1, column=0, sticky=tk.W, pady=3)
    floor_entry = ttk.Entry(frame, width=28)
    floor_entry.insert(0, initial_floor)
    floor_entry.grid(row=1, column=1, pady=3, padx=5)

    ttk.Label(frame, text="サポート:").grid(row=2, column=0, sticky=tk.W, pady=3)
    support_entry = ttk.Entry(frame, width=28)
    support_entry.insert(0, initial_support)
    support_entry.grid(row=2, column=1, pady=3, padx=5)

    btn_frame = ttk.Frame(frame)
    btn_frame.grid(row=3, column=0, columnspan=2, pady=(8, 0))
    ttk.Button(btn_frame, text="OK", command=on_ok).grid(row=0, column=0, padx=5)
    ttk.Button(btn_frame, text="キャンセル", command=on_cancel).grid(row=0, column=1, padx=5)

    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    dialog.geometry(f"+{px + 80}+{py + 80}")

    dialog.wait_window()
    return result["value"]
