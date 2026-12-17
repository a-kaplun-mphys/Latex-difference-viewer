"""Tkinter GUI: two LaTeX files side by side with highlighted differences.

Part of TeX Diff Viewer. Copyright (c) 2026 Aleksandr Kaplun, MIT License.
"""

import json
import os
from pathlib import Path
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import tkinter.font
import webbrowser

from . import (
    __app_name__, __author__, __author_url__, __description__, __license__, __url__,
    __version__,
)
from .diff_engine import compare, read_text, to_html
from .latexdiff_runner import MATH_MARKUP, find_tool, run_latexdiff

APP_NAME = __app_name__
USER_GUIDE_URL = f"{__url__}/blob/main/docs/USER_GUIDE.md"
ISSUES_URL = f"{__url__}/issues"
SHORTCUTS = (
    ("F7", "Next change"),
    ("Shift+F7", "Previous change"),
    ("F5", "Reload both files (after editing them elsewhere)"),
    ("Ctrl+O", "Open the left (old) file"),
    ("Ctrl+Shift+O", "Open the right (new) file"),
    ("Ctrl+C", "Copy selected text"),
    ("Mouse wheel", "Scroll both columns together"),
    ("Shift+mouse wheel", "Scroll both columns sideways"),
)
COLORS = {
    "replace": "#fff4c2",   # modified line
    "delete": "#ffe0e0",    # line only in the left (old) file
    "insert": "#e1f5e1",    # line only in the right (new) file
    "filler": "#ececec",    # empty row opposite an added/deleted line
    "word_del": "#ff9f9f",  # changed text in the left line
    "word_ins": "#87d687",  # changed text in the right line
    "current": "#3b78d8",   # line numbers of the selected change
}


def settings_path():
    if os.name == "nt" and os.environ.get("APPDATA"):
        base = Path(os.environ["APPDATA"])
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "TeXDiffViewer" / "settings.json"


def load_settings():
    try:
        return json.loads(settings_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_settings(data):
    try:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass


def resource_path(name):
    """Path of a file shipped with the program (LICENSE, CREDITS.md, docs/...).

    Works both from the source tree and inside the PyInstaller executable,
    which unpacks bundled data files to ``sys._MEIPASS``.
    """
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = Path(__file__).resolve().parent.parent
    return Path(base) / name


def open_path(path):
    """Open a file or folder with the system's default application."""
    path = Path(path)
    if sys.platform == "win32":
        os.startfile(path)  # noqa: S606 - user-requested file
    else:
        webbrowser.open(path.resolve().as_uri())


class TexDiffApp:
    def __init__(self, root, left=None, right=None):
        self.root = root
        self.root.title(f"{APP_NAME} {__version__}")
        self.root.geometry("1400x850")
        self.settings = load_settings()
        self.paths = {"left": None, "right": None}
        self.result = None
        self.current_change = None
        self._syncing = False

        self.ignore_whitespace = tk.BooleanVar(value=self.settings.get("ignore_whitespace", False))
        self.ignore_comments = tk.BooleanVar(value=self.settings.get("ignore_comments", False))
        self.only_changes = tk.BooleanVar(value=False)
        self.status = tk.StringVar(value="Open two .tex files to compare them.")

        self._build_ui()
        self._bind_keys()
        left = left or self.settings.get("left")
        right = right or self.settings.get("right")
        if left and Path(left).is_file():
            self.paths["left"] = Path(left)
        if right and Path(right).is_file():
            self.paths["right"] = Path(right)
        self.root.after_idle(self.refresh)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        if sys.platform == "win32":
            self.code_font = ("Consolas", 10)
        else:
            self.code_font = ("DejaVu Sans Mono", 10)
        self._build_menu()

        toolbar = ttk.Frame(self.root, padding=(6, 6, 6, 2))
        toolbar.pack(fill=tk.X)
        ttk.Button(toolbar, text="Open left (old)...",
                   command=lambda: self.choose_file("left")).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="Open right (new)...",
                   command=lambda: self.choose_file("right")).pack(side=tk.LEFT, padx=(4, 0))
        ttk.Button(toolbar, text="Swap", command=self.swap).pack(side=tk.LEFT, padx=(4, 0))
        ttk.Button(toolbar, text="Reload", command=self.refresh).pack(side=tk.LEFT, padx=(4, 0))
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        ttk.Button(toolbar, text="▲ Previous",
                   command=lambda: self.goto_change(-1)).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="▼ Next",
                   command=lambda: self.goto_change(+1)).pack(side=tk.LEFT, padx=(4, 0))
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=8)
        for text, variable in (("Ignore whitespace", self.ignore_whitespace),
                               ("Ignore % comments", self.ignore_comments),
                               ("Only changes", self.only_changes)):
            ttk.Checkbutton(toolbar, text=text, variable=variable,
                            command=self.refresh).pack(side=tk.LEFT, padx=(0, 8))
        ttk.Button(toolbar, text="latexdiff PDF...",
                   command=self.open_latexdiff_dialog).pack(side=tk.RIGHT)
        ttk.Button(toolbar, text="Export HTML...",
                   command=self.export_html).pack(side=tk.RIGHT, padx=(0, 4))

        vertical = ttk.PanedWindow(self.root, orient=tk.VERTICAL)
        vertical.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)
        panes = ttk.PanedWindow(vertical, orient=tk.HORIZONTAL)
        vertical.add(panes, weight=4)

        # Change list
        list_frame = ttk.Frame(panes)
        ttk.Label(list_frame, text="Changes", font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W)
        self.change_list = tk.Listbox(list_frame, font=self.code_font, activestyle="none",
                                      exportselection=False, width=44)
        list_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.change_list.yview)
        self.change_list.configure(yscrollcommand=list_scroll.set)
        self.change_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        list_scroll.pack(side=tk.LEFT, fill=tk.Y)
        self.change_list.bind("<<ListboxSelect>>", self._on_list_select)
        panes.add(list_frame, weight=0)

        # Side-by-side text
        diff_frame = ttk.Frame(panes)
        panes.add(diff_frame, weight=1)
        self.header = {}
        self.numbers = {}
        self.texts = {}
        self.hscroll = {}
        for column, side in ((0, "left"), (2, "right")):
            header = ttk.Label(diff_frame, text="", anchor=tk.W, padding=(2, 2),
                               font=("TkDefaultFont", 10, "bold"))
            header.grid(row=0, column=column, columnspan=2, sticky=tk.EW)
            numbers = tk.Text(diff_frame, width=6, font=self.code_font, wrap=tk.NONE,
                              background="#f4f4f4", foreground="#888888",
                              borderwidth=0, padx=4, takefocus=0, cursor="arrow")
            text = tk.Text(diff_frame, font=self.code_font, wrap=tk.NONE,
                           borderwidth=0, padx=4, undo=False)
            numbers.grid(row=1, column=column, sticky=tk.NS)
            text.grid(row=1, column=column + 1, sticky=tk.NSEW)
            hscroll = ttk.Scrollbar(diff_frame, orient=tk.HORIZONTAL, command=text.xview)
            hscroll.grid(row=2, column=column + 1, sticky=tk.EW)
            text.configure(xscrollcommand=hscroll.set)
            self.header[side], self.numbers[side], self.texts[side] = header, numbers, text
            self.hscroll[side] = hscroll
            diff_frame.columnconfigure(column + 1, weight=1, uniform="sides")
            self._configure_tags(text, numbers)
        self.vscroll = ttk.Scrollbar(diff_frame, orient=tk.VERTICAL, command=self._yview_all)
        self.vscroll.grid(row=1, column=4, sticky=tk.NS)
        diff_frame.rowconfigure(1, weight=1)

        # Detail of the selected change, wrapped so long LaTeX paragraphs are readable.
        detail_frame = ttk.Frame(vertical)
        vertical.add(detail_frame, weight=1)
        ttk.Label(detail_frame, text="Selected change (lines wrapped: - old, + new)",
                  font=("TkDefaultFont", 10, "bold")).pack(anchor=tk.W)
        self.detail = tk.Text(detail_frame, height=9, wrap=tk.WORD, font=self.code_font,
                              borderwidth=1, relief=tk.SOLID, padx=6, pady=4)
        detail_scroll = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=self.detail.yview)
        self.detail.configure(yscrollcommand=detail_scroll.set)
        self.detail.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        detail_scroll.pack(side=tk.LEFT, fill=tk.Y)
        self.detail.tag_configure("old", background=COLORS["delete"], lmargin1=4, lmargin2=22)
        self.detail.tag_configure("new", background=COLORS["insert"], lmargin1=4, lmargin2=22)
        self.detail.tag_configure("word_del", background=COLORS["word_del"])
        self.detail.tag_configure("word_ins", background=COLORS["word_ins"])
        self.detail.tag_configure("meta", foreground="#4a6a96")
        self.detail.bind("<Key>", self._readonly_key)
        for widget in self._scroll_widgets():
            widget.configure(yscrollcommand=self._on_scroll)
            widget.bind("<MouseWheel>", self._on_wheel)
            widget.bind("<Button-4>", lambda e: self._scroll_units(-3))
            widget.bind("<Button-5>", lambda e: self._scroll_units(3))
            # Read-only but selectable/copyable text
            widget.bind("<Key>", self._readonly_key)

        legend = ttk.Frame(self.root, padding=(6, 0, 6, 0))
        legend.pack(fill=tk.X)
        for label, color in (("modified", COLORS["replace"]), ("deleted (left only)", COLORS["delete"]),
                             ("added (right only)", COLORS["insert"]),
                             ("changed text", COLORS["word_del"]), ("new text", COLORS["word_ins"])):
            tk.Label(legend, text="  ", background=color, borderwidth=1,
                     relief=tk.SOLID).pack(side=tk.LEFT, padx=(0, 3))
            ttk.Label(legend, text=label).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Label(self.root, textvariable=self.status, anchor=tk.W, relief=tk.SUNKEN,
                  padding=(6, 2)).pack(fill=tk.X, side=tk.BOTTOM)

    def _build_menu(self):
        menubar = tk.Menu(self.root)
        file_menu = tk.Menu(menubar, tearoff=False)
        file_menu.add_command(label="Open left (old)...", accelerator="Ctrl+O",
                              command=lambda: self.choose_file("left"))
        file_menu.add_command(label="Open right (new)...", accelerator="Ctrl+Shift+O",
                              command=lambda: self.choose_file("right"))
        file_menu.add_command(label="Swap left and right", command=self.swap)
        file_menu.add_command(label="Reload", accelerator="F5", command=self.refresh)
        file_menu.add_separator()
        file_menu.add_command(label="Export HTML...", command=self.export_html)
        file_menu.add_command(label="latexdiff PDF...", command=self.open_latexdiff_dialog)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)
        menubar.add_cascade(label="File", menu=file_menu)

        view_menu = tk.Menu(menubar, tearoff=False)
        view_menu.add_checkbutton(label="Ignore whitespace", variable=self.ignore_whitespace,
                                  command=self.refresh)
        view_menu.add_checkbutton(label="Ignore % comments", variable=self.ignore_comments,
                                  command=self.refresh)
        view_menu.add_checkbutton(label="Only changes", variable=self.only_changes,
                                  command=self.refresh)
        view_menu.add_separator()
        view_menu.add_command(label="Next change", accelerator="F7",
                              command=lambda: self.goto_change(+1))
        view_menu.add_command(label="Previous change", accelerator="Shift+F7",
                              command=lambda: self.goto_change(-1))
        menubar.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label="User guide", command=self.open_user_guide)
        help_menu.add_command(label="Keyboard shortcuts", command=self.show_shortcuts)
        help_menu.add_command(label="Report an issue...",
                              command=lambda: webbrowser.open(ISSUES_URL))
        help_menu.add_separator()
        help_menu.add_command(label="Licenses and credits", command=self.show_credits)
        help_menu.add_command(label=f"About {APP_NAME}", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)
        self.root.configure(menu=menubar)

    # ------------------------------------------------------------------ help
    def open_user_guide(self):
        """Open the bundled user guide, or the online one if it is not bundled."""
        local = resource_path("docs/USER_GUIDE.md")
        if local.is_file():
            self._show_text_window("User guide", local.read_text(encoding="utf-8"),
                                   link=USER_GUIDE_URL)
        else:
            webbrowser.open(USER_GUIDE_URL)

    def show_shortcuts(self):
        text = "\n".join(f"{keys:<20}{action}" for keys, action in SHORTCUTS)
        self._show_text_window("Keyboard shortcuts", text, height=10, width=70)

    def show_credits(self):
        parts = []
        for name in ("CREDITS.md", "LICENSE"):
            path = resource_path(name)
            if path.is_file():
                parts.append(path.read_text(encoding="utf-8"))
        if not parts:
            parts.append(f"See {__url__} for the license and credits.")
        self._show_text_window("Licenses and credits",
                               ("\n\n" + "=" * 78 + "\n\n").join(parts), link=__url__)

    def show_about(self):
        window = tk.Toplevel(self.root)
        window.title(f"About {APP_NAME}")
        window.transient(self.root)
        window.resizable(False, False)
        frame = ttk.Frame(window, padding=16)
        frame.pack(fill=tk.BOTH, expand=True)
        ttk.Label(frame, text=APP_NAME, font=("TkDefaultFont", 16, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text=f"Version {__version__}").pack(anchor=tk.W, pady=(0, 8))
        ttk.Label(frame, text=__description__, wraplength=420,
                  justify=tk.LEFT).pack(anchor=tk.W, pady=(0, 8))
        ttk.Label(frame, text=f"\u00a9 2026 {__author__}. Released under the {__license__} License.",
                  wraplength=420, justify=tk.LEFT).pack(anchor=tk.W)
        for text, url in ((__author_url__, __author_url__), (__url__, __url__)):
            link = tk.Label(frame, text=text, fg="#0563c1", cursor="hand2",
                            font=("TkDefaultFont", 10, "underline"))
            link.pack(anchor=tk.W)
            link.bind("<Button-1>", lambda _event, target=url: webbrowser.open(target))
        ttk.Label(frame, wraplength=420, justify=tk.LEFT, text=(
            "Built with Python, Tkinter and difflib. The optional PDF output uses "
            "latexdiff by Frederik Tilmann (GPL-3.0), which is run as a separate "
            "program and is not included."
        )).pack(anchor=tk.W, pady=(8, 8))
        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X)
        ttk.Button(buttons, text="Close", command=window.destroy).pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Licenses and credits",
                   command=self.show_credits).pack(side=tk.RIGHT, padx=4)

    def _show_text_window(self, title, text, height=30, width=96, link=None):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.transient(self.root)
        frame = ttk.Frame(window, padding=8)
        frame.pack(fill=tk.BOTH, expand=True)
        body = tk.Text(frame, wrap=tk.WORD, height=height, width=width, font=self.code_font,
                       padx=8, pady=6)
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=body.yview)
        body.configure(yscrollcommand=scroll.set)
        body.insert("1.0", text)
        body.configure(state=tk.DISABLED)
        buttons = ttk.Frame(frame)
        buttons.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        ttk.Button(buttons, text="Close", command=window.destroy).pack(side=tk.RIGHT)
        if link:
            ttk.Button(buttons, text="Open online",
                       command=lambda: webbrowser.open(link)).pack(side=tk.RIGHT, padx=4)
        body.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.LEFT, fill=tk.Y)

    @staticmethod
    def _configure_tags(text, numbers):
        for tag in ("replace", "delete", "insert", "filler"):
            text.tag_configure(tag, background=COLORS[tag])
        text.tag_configure("word_del", background=COLORS["word_del"])
        text.tag_configure("word_ins", background=COLORS["word_ins"])
        text.tag_raise("word_del")
        text.tag_raise("word_ins")
        text.tag_raise("sel")
        numbers.tag_configure("changed", foreground="#555555")
        numbers.tag_configure("current", background=COLORS["current"], foreground="white")
        numbers.tag_configure("gap", foreground="#4a6a96", justify=tk.CENTER)
        text.tag_configure("gap", background="#dde3ea", foreground="#4a6a96")

    def _bind_keys(self):
        self.root.bind("<F7>", lambda e: self.goto_change(+1))
        self.root.bind("<Shift-F7>", lambda e: self.goto_change(-1))
        self.root.bind("<F5>", lambda e: self.refresh())
        self.root.bind("<Control-o>", lambda e: self.choose_file("left"))
        self.root.bind("<Control-O>", lambda e: self.choose_file("right"))

    @staticmethod
    def _readonly_key(event):
        # Allow copying and navigation keys, block editing.
        if event.state & 0x4 and event.keysym.lower() in ("c", "a"):
            return None
        if event.keysym in ("Left", "Right", "Up", "Down", "Prior", "Next", "Home", "End"):
            return None
        return "break"

    # ------------------------------------------------------------- scrolling
    def _scroll_widgets(self):
        return [self.numbers["left"], self.texts["left"], self.numbers["right"], self.texts["right"]]

    def _yview_all(self, *args):
        for widget in self._scroll_widgets():
            widget.yview(*args)

    def _on_scroll(self, first, last):
        self.vscroll.set(first, last)
        if self._syncing:
            return
        self._syncing = True
        try:
            for widget in self._scroll_widgets():
                widget.yview_moveto(first)
        finally:
            self._syncing = False

    def _scroll_units(self, units):
        for widget in self._scroll_widgets():
            widget.yview_scroll(units, "units")
        return "break"

    def _on_wheel(self, event):
        if event.state & 0x1:  # Shift + wheel: horizontal scrolling
            for side in ("left", "right"):
                self.texts[side].xview_scroll(int(-event.delta / 40) or -1, "units")
            return "break"
        return self._scroll_units(int(-event.delta / 40) or (-1 if event.delta > 0 else 1))

    # ----------------------------------------------------------------- files
    def choose_file(self, side):
        initial = self.paths[side] or self.paths["right" if side == "left" else "left"]
        filename = filedialog.askopenfilename(
            parent=self.root,
            title=f"Open {'left (old)' if side == 'left' else 'right (new)'} LaTeX file",
            initialdir=str(initial.parent) if initial else None,
            filetypes=[("LaTeX files", "*.tex *.sty *.cls *.bib"), ("All files", "*.*")],
        )
        if filename:
            self.paths[side] = Path(filename)
            self.refresh()

    def swap(self):
        self.paths["left"], self.paths["right"] = self.paths["right"], self.paths["left"]
        self.refresh()

    def close(self):
        self.settings.update({
            "left": str(self.paths["left"]) if self.paths["left"] else None,
            "right": str(self.paths["right"]) if self.paths["right"] else None,
            "ignore_whitespace": self.ignore_whitespace.get(),
            "ignore_comments": self.ignore_comments.get(),
        })
        save_settings(self.settings)
        self.root.destroy()

    # ------------------------------------------------------------- comparing
    def refresh(self):
        for side in ("left", "right"):
            path = self.paths[side]
            label = "Left (old)" if side == "left" else "Right (new)"
            self.header[side].configure(
                text=f"{label}: {path.name}   ({path.parent})" if path else f"{label}: (no file)"
            )
        if not (self.paths["left"] and self.paths["right"]):
            self._show_rows([])
            self.status.set("Open two .tex files to compare them (left = old, right = new).")
            return
        try:
            left_text = read_text(self.paths["left"])
            right_text = read_text(self.paths["right"])
        except OSError as exc:
            messagebox.showerror("Unable to read file", str(exc), parent=self.root)
            return
        self.result = compare(left_text, right_text,
                              ignore_whitespace=self.ignore_whitespace.get(),
                              ignore_comments=self.ignore_comments.get())
        self._show_rows(self.result.rows)
        self.change_list.delete(0, tk.END)
        for change in self.result.changes:
            self.change_list.insert(tk.END, change.label())
            color = COLORS[change.tag]
            self.change_list.itemconfigure(tk.END, background=color)
        stats = self.result.stats
        if self.result.identical:
            summary = "The files are identical"
            if self.ignore_whitespace.get() or self.ignore_comments.get():
                summary += " (with the selected ignore options)"
        else:
            summary = (f"{stats['changes']} changes: {stats['modified']} modified, "
                       f"{stats['deleted']} deleted, {stats['added']} added lines")
        self.status.set(f"{summary}   |   left {self.result.left_line_count} lines, "
                        f"right {self.result.right_line_count} lines")
        self.current_change = None
        if self.result.changes:
            self.goto_change(+1)

    def _visible_rows(self, rows, context=3):
        """Rows to display; with 'show only changes' keep a few lines of context."""
        if not self.only_changes.get() or not self.result:
            return list(range(len(rows)))
        keep = set()
        for change in self.result.changes:
            keep.update(range(max(0, change.first_row - context),
                              min(len(rows), change.last_row + context + 1)))
        return sorted(keep)

    def _show_rows(self, rows):
        visible = self._visible_rows(rows)
        self.display_line = {}  # row index -> displayed line number (1-based)
        for widget in self._scroll_widgets():
            widget.configure(state=tk.NORMAL)
            widget.delete("1.0", tk.END)
        line = 0
        previous = None
        for index in visible:
            if previous is not None and index != previous + 1:
                line += 1
                for side in ("left", "right"):
                    self.numbers[side].insert(tk.END, "⋮\n", ("gap",))
                    self.texts[side].insert(tk.END, f"  ... {index - previous - 1} unchanged lines ...\n",
                                            ("gap",))
            previous = index
            row = rows[index]
            line += 1
            self.display_line[index] = line
            for side, number, text, spans, word_tag in (
                ("left", row.left_no, row.left, row.left_spans, "word_del"),
                ("right", row.right_no, row.right, row.right_spans, "word_ins"),
            ):
                if text is None:
                    line_tags = ("filler",)
                    text = ""
                else:
                    line_tags = (row.tag,) if row.tag != "equal" else ()
                self.numbers[side].insert(tk.END, f"{number if number else '':>5}\n",
                                          ("changed",) if row.tag != "equal" else ())
                self.texts[side].insert(tk.END, text + "\n", line_tags)
                for start, end in spans:
                    if end > start:
                        self.texts[side].tag_add(word_tag, f"{line}.{start}", f"{line}.{end}")
        for widget in self._scroll_widgets():
            # Remove the final newline so both sides end on the same line.
            widget.delete("end-1c", tk.END)
        self.root.update_idletasks()

    # ------------------------------------------------------------ navigation
    def goto_change(self, step):
        if not self.result or not self.result.changes:
            return "break"
        count = len(self.result.changes)
        if self.current_change is None:
            index = 0 if step > 0 else count - 1
        else:
            index = (self.current_change + step) % count
        self.select_change(index)
        return "break"

    def _on_list_select(self, _event):
        selection = self.change_list.curselection()
        if selection and selection[0] != self.current_change:
            self.select_change(selection[0])

    def select_change(self, index):
        change = self.result.changes[index]
        self.current_change = index
        self.change_list.selection_clear(0, tk.END)
        self.change_list.selection_set(index)
        self.change_list.see(index)
        first = self.display_line.get(change.first_row)
        last = self.display_line.get(change.last_row, first)
        for side in ("left", "right"):
            self.numbers[side].tag_remove("current", "1.0", tk.END)
            if first:
                self.numbers[side].tag_add("current", f"{first}.0", f"{last}.end")
        if first:
            total = int(self.texts["left"].index("end-1c").split(".")[0])
            # Put the change about a quarter down from the top of the view.
            visible = max(1, int(self.texts["left"].winfo_height()
                                 / max(1, self._line_height())))
            top = max(1, first - visible // 4)
            self._yview_all("moveto", (top - 1) / max(1, total))
        self._scroll_to_first_word(change)
        self._show_detail(change)
        self.status.set(self.status.get().split("   >>")[0]
                        + f"   >>  change {index + 1}/{len(self.result.changes)}"
                        + (f" in § {change.section}" if change.section else ""))

    def _scroll_to_first_word(self, change):
        """Scroll both columns sideways (together) to the first changed text."""
        columns = []
        for spans_name in ("left_spans", "right_spans"):
            for row_index in range(change.first_row, change.last_row + 1):
                spans = getattr(self.result.rows[row_index], spans_name)
                if spans:
                    columns.append(spans[0][0])
                    break
        column = min(columns) if columns else 0
        for side in ("left", "right"):
            text = self.texts[side]
            visible_chars = max(20, text.winfo_width() // max(1, self._char_width()))
            if column < visible_chars - 10:
                # The change is visible without scrolling sideways.
                text.xview_moveto(0)
                continue
            first, last = text.xview()
            total_chars = visible_chars / max(1e-6, last - first)
            # Keep as much of the line start as possible: the change ends up
            # about 60% of the way across the column.
            text.xview_moveto(max(0.0, (column - int(visible_chars * 0.6)) / total_chars))

    def _char_width(self):
        try:
            return tkinter.font.Font(font=self.code_font).measure("0") or 8
        except tk.TclError:
            return 8

    def _show_detail(self, change):
        self.detail.delete("1.0", tk.END)
        left_lines = (f"{change.left_lines[0]}-{change.left_lines[1]}"
                      if change.left_lines else "-")
        right_lines = (f"{change.right_lines[0]}-{change.right_lines[1]}"
                       if change.right_lines else "-")
        self.detail.insert(tk.END, f"Change {change.index + 1}: {change.kind}, left lines "
                           f"{left_lines}, right lines {right_lines}"
                           + (f", section: {change.section}" if change.section else "") + "\n",
                           ("meta",))
        rows = self.result.rows[change.first_row:change.last_row + 1]
        for prefix, text_name, spans_name, line_tag, word_tag in (
            ("- ", "left", "left_spans", "old", "word_del"),
            ("+ ", "right", "right_spans", "new", "word_ins"),
        ):
            for row in rows:
                text = getattr(row, text_name)
                if text is None:
                    continue
                line = int(self.detail.index("end-1c").split(".")[0])
                self.detail.insert(tk.END, prefix + text + "\n", (line_tag,))
                for start, end in getattr(row, spans_name):
                    if end > start:
                        self.detail.tag_add(word_tag, f"{line}.{start + 2}", f"{line}.{end + 2}")

    def _line_height(self):
        try:
            info = self.texts["left"].dlineinfo("@0,0")
            return info[3] if info else 16
        except tk.TclError:
            return 16

    # --------------------------------------------------------------- exports
    def export_html(self):
        if not self.result:
            messagebox.showinfo(APP_NAME, "Open two files first.", parent=self.root)
            return
        left, right = self.paths["left"], self.paths["right"]
        filename = filedialog.asksaveasfilename(
            parent=self.root, title="Export comparison as HTML",
            defaultextension=".html", initialdir=str(right.parent),
            initialfile=f"{left.stem}_vs_{right.stem}.html",
            filetypes=[("HTML", "*.html")],
        )
        if not filename:
            return
        page = to_html(self.result, str(left), str(right),
                       context=3 if self.only_changes.get() else None)
        Path(filename).write_text(page, encoding="utf-8")
        if messagebox.askyesno(APP_NAME, f"Saved {filename}.\n\nOpen it in the browser?",
                               parent=self.root):
            open_path(filename)

    def open_latexdiff_dialog(self):
        if not (self.paths["left"] and self.paths["right"]):
            messagebox.showinfo(APP_NAME, "Open two files first.", parent=self.root)
            return
        window = tk.Toplevel(self.root)
        window.title("latexdiff PDF")
        window.transient(self.root)
        frame = ttk.Frame(window, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)
        found = find_tool("latexdiff")
        ttk.Label(frame, wraplength=620, text=(
            "latexdiff writes a LaTeX file that marks deleted text in red and new "
            "text in blue, and pdflatex compiles it into one PDF. The file "
            f"'{self.paths['right'].stem}_diff.tex' is created next to the right (new) "
            "file so that figures and the bibliography are found.\n\n"
            + (f"latexdiff: {found}" if found else
               "latexdiff was not found on PATH (it comes with MiKTeX or TeX Live; "
               "on Windows it also needs Perl, e.g. Strawberry Perl).")
        )).pack(anchor=tk.W)
        options = ttk.Frame(frame)
        options.pack(anchor=tk.W, pady=6)
        ttk.Label(options, text="Math markup").pack(side=tk.LEFT)
        markup = tk.StringVar(value="whole")
        ttk.Combobox(options, textvariable=markup, values=MATH_MARKUP, width=8,
                     state="readonly").pack(side=tk.LEFT, padx=4)
        compile_pdf = tk.BooleanVar(value=True)
        ttk.Checkbutton(options, text="Compile PDF", variable=compile_pdf).pack(side=tk.LEFT, padx=8)
        log = tk.Text(frame, height=16, width=90, font=self.code_font)
        log.pack(fill=tk.BOTH, expand=True)
        buttons = ttk.Frame(frame)
        buttons.pack(fill=tk.X, pady=(6, 0))
        run_button = ttk.Button(buttons, text="Run latexdiff")
        run_button.pack(side=tk.RIGHT)
        ttk.Button(buttons, text="Close", command=window.destroy).pack(side=tk.RIGHT, padx=4)

        def append(text):
            self.root.after(0, lambda: (log.insert(tk.END, text), log.see(tk.END)))

        def worker():
            try:
                output = run_latexdiff(self.paths["left"], self.paths["right"],
                                       markup.get(), compile_pdf.get(), log=append)
            except Exception as exc:  # report every failure in the log
                append(f"\nERROR: {exc}\n")
                self.root.after(0, lambda: run_button.configure(state=tk.NORMAL))
                return

            def done():
                run_button.configure(state=tk.NORMAL)
                append(f"\nDone: {output}\n")
                if messagebox.askyesno(APP_NAME, f"Created {output}.\n\nOpen it?", parent=window):
                    open_path(output)
            self.root.after(0, done)

        def start():
            run_button.configure(state=tk.DISABLED)
            log.delete("1.0", tk.END)
            threading.Thread(target=worker, daemon=True).start()

        run_button.configure(command=start)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("vista" if sys.platform == "win32" else "clam")
    except tk.TclError:
        pass
    TexDiffApp(root, *(argv[:2]))
    root.mainloop()


__all__ = ["TexDiffApp", "main", "__version__"]
