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
