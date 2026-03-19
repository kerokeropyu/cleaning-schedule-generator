# main.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk

from gui.main_window import CleaningSchedulerGUI


def main():
    root = tk.Tk()
    app = CleaningSchedulerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
