"""Source code viewer widget: line numbers, underlined connection lines and hover highlighting."""
import tkinter as tk
from tkinter import ttk

from .i18n import t


class SourceView:
    """A read-only code view. Lines that hold a storyboard connection are underlined.

    ``on_hover(line_or_None)`` is called when the mouse moves over a line, ``on_click(line)`` on a click.
    """

    def __init__(self, parent, font=None, on_hover=None, on_click=None):
        self.on_hover, self.on_click = on_hover, on_click
        self.path = None
        self.marked = set()
        self.frame = tk.Frame(parent, bg="#ffffff")
        self.header = ttk.Label(self.frame, text=t("src.title"), anchor="w", padding=(10, 5))
        self.header.pack(fill="x")
        body = tk.Frame(self.frame, bg="#ffffff")
        body.pack(fill="both", expand=True)
        self.gutter = tk.Text(body, width=5, padx=6, pady=4, bd=0, highlightthickness=0, bg="#f4f4f6",
                              fg="#9a9aa0", font=font, takefocus=0, cursor="arrow", wrap="none")
        self.text = tk.Text(body, wrap="none", padx=8, pady=4, bd=0, highlightthickness=0, bg="#ffffff",
                            font=font, cursor="arrow", undo=False)
        self.vbar = ttk.Scrollbar(body, command=self._yview)
        self.hbar = ttk.Scrollbar(self.frame, orient="horizontal", command=self.text.xview)
        self.text.configure(yscrollcommand=self._yscroll, xscrollcommand=self.hbar.set)
        self.vbar.pack(side="right", fill="y")
        self.gutter.pack(side="left", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.hbar.pack(fill="x")
        self.gutter.tag_configure("num", justify="right")
        self.gutter.tag_configure("mark", foreground="#b25e00")
        self.text.tag_configure("mark", underline=True, background="#fff6d6")
        self.text.tag_configure("cur", background="#d6e8ff")
        self.text.tag_configure("hover", background="#ffd86b")
        self.text.tag_configure("msg", foreground="#8a8a8e")
        self.text.tag_raise("cur")
        self.text.tag_raise("hover")
        self.text.bind("<Motion>", self._motion)
        self.text.bind("<Leave>", lambda e: self._hover(None))
        self.text.bind("<Button-1>", self._click)
        self.show_message(t("src.empty"))

    # ---- scrolling (the gutter follows the code)
    def _yview(self, *args):
        self.text.yview(*args)
        self.gutter.yview(*args)

    def _yscroll(self, lo, hi):
        self.vbar.set(lo, hi)
        self.gutter.yview_moveto(lo)

    # ---- content
    def _set(self, widget, content):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        if content:
            widget.insert("1.0", content)

    def show_message(self, message):
        self.path = None
        self.marked = set()
        self._set(self.gutter, "")
        self._set(self.text, message)
        self.text.tag_add("msg", "1.0", "end")
        self.text.configure(state="disabled")
        self.gutter.configure(state="disabled")
        self.header.config(text=t("src.title"))

    def show(self, path, shown_path, lines, marked, current=None):
        """Display ``lines`` of ``path``; ``marked`` are the line numbers that hold connections."""
        self.path = path
        self.marked = set(marked)
        self._set(self.text, "\n".join(lines))
        self._set(self.gutter, "\n".join(str(i) for i in range(1, len(lines) + 1)))
        self.gutter.tag_add("num", "1.0", "end")
        for ln in sorted(self.marked):
            if 1 <= ln <= len(lines):
                self.text.tag_add("mark", "%d.0" % ln, "%d.end" % ln)
                self.gutter.tag_add("mark", "%d.0" % ln, "%d.end" % ln)
        self.text.tag_remove("cur", "1.0", "end")
        self.text.tag_remove("hover", "1.0", "end")
        if current:
            self.text.tag_add("cur", "%d.0" % current, "%d.end+1c" % current)
            self.text.see("%d.0" % current)
            self.gutter.yview_moveto(self.text.yview()[0])
            self.header.config(text=t("src.header", path=shown_path, line=current))
        else:
            self.header.config(text=t("src.header_plain", path=shown_path))
        self.text.configure(state="disabled")
        self.gutter.configure(state="disabled")

    def set_current(self, line):
        self.text.tag_remove("cur", "1.0", "end")
        if line:
            self.text.tag_add("cur", "%d.0" % line, "%d.end+1c" % line)
            self.text.see("%d.0" % line)

    def set_hover(self, lines):
        """Highlight the given line numbers (empty = clear)."""
        self.text.tag_remove("hover", "1.0", "end")
        for ln in sorted(lines):
            self.text.tag_add("hover", "%d.0" % ln, "%d.end+1c" % ln)

    # ---- mouse
    def line_at(self, event):
        try:
            return int(str(self.text.index("@%d,%d" % (event.x, event.y))).split(".")[0])
        except (ValueError, tk.TclError):
            return None

    def _motion(self, event):
        self._hover(self.line_at(event))

    def _hover(self, line):
        if self.on_hover:
            self.on_hover(line if (self.path and line in self.marked) else None)

    def _click(self, event):
        line = self.line_at(event)
        if self.on_click and self.path and line in self.marked:
            self.on_click(line)
