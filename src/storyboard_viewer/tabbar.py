"""A tab strip for the open documents (one tab per storyboard / xib)."""
import tkinter as tk

BAR_BG = "#e4e4e7"
IDLE_BG = "#d4d4d9"
ACTIVE_BG = "#ffffff"
IDLE_FG = "#5a5a60"
ACTIVE_FG = "#1d1d1f"
CLOSE_HOVER = "#d9534f"


class TabBar:
    """Tabs with a close button. ``on_select(key)`` / ``on_close(key)`` fire on *user* actions only,
    so activating a tab from code never calls them back."""

    def __init__(self, parent, on_select=None, on_close=None, font=None, bold=None):
        self.on_select, self.on_close = on_select, on_close
        self.font, self.bold = font, bold
        self.frame = tk.Frame(parent, bg=BAR_BG)
        self.active = None
        self._order = []
        self._tabs = {}

    # ---- reading
    def keys(self):
        return list(self._order)

    def title(self, key):
        return self._tabs[key]["text"]

    # ---- editing
    def add(self, key, title):
        """Append a tab (a key that is already present is ignored)."""
        if key in self._tabs:
            return
        tab = tk.Frame(self.frame, bg=IDLE_BG)
        label = tk.Label(tab, text=title, bg=IDLE_BG, fg=IDLE_FG, padx=12, pady=5, font=self.font)
        close = tk.Label(tab, text="×", bg=IDLE_BG, fg=IDLE_FG, padx=7, pady=5, cursor="hand2", font=self.font)
        label.pack(side="left")
        close.pack(side="left")
        tab.pack(side="left", padx=(0, 1), pady=(5, 0))
        for widget in (tab, label):
            widget.bind("<Button-1>", lambda e, k=key: self.click(k))
            widget.bind("<Button-2>", lambda e, k=key: self.close(k))        # middle click closes
        close.bind("<Button-1>", lambda e, k=key: self.close(k))
        close.bind("<Enter>", lambda e, w=close: w.configure(fg=CLOSE_HOVER))
        close.bind("<Leave>", lambda e, k=key: self._paint_close(k))
        self._tabs[key] = dict(frame=tab, label=label, close=close, text=title)
        self._order.append(key)
        self._paint(key)

    def remove(self, key):
        tab = self._tabs.pop(key, None)
        if tab is None:
            return
        self._order.remove(key)
        tab["frame"].destroy()
        if self.active == key:
            self.active = None

    def set_title(self, key, title):
        if key in self._tabs:
            self._tabs[key]["text"] = title
            self._tabs[key]["label"].configure(text=title)

    def activate(self, key):
        """Highlight a tab without notifying anybody."""
        if key not in self._tabs:
            return
        self.active = key
        for k in self._order:
            self._paint(k)

    # ---- user actions
    def click(self, key):
        if self.on_select:
            self.on_select(key)

    def close(self, key):
        if self.on_close:
            self.on_close(key)

    # ---- painting
    def _paint(self, key):
        tab = self._tabs[key]
        on = key == self.active
        bg, fg = (ACTIVE_BG, ACTIVE_FG) if on else (IDLE_BG, IDLE_FG)
        for name in ("frame", "label", "close"):
            tab[name].configure(bg=bg)
        tab["label"].configure(fg=fg, font=(self.bold if on and self.bold else self.font))
        tab["close"].configure(fg=fg)

    def _paint_close(self, key):
        if key in self._tabs:
            self._tabs[key]["close"].configure(fg=ACTIVE_FG if key == self.active else IDLE_FG)
