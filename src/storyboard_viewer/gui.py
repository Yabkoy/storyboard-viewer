"""Okno aplikacji (tkinter): drzewo scen, podglad, panel polaczen."""
import base64
import io
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from . import settings as cfg
from .images import ImageIndex
from .model import Storyboard
from .renderer import HAVE_PIL, Renderer
from .settings import Settings
from .style import Pal
from .themes import ACCENTS, THEMES, get_theme


UI = dict(bg="#ececec", bar="#e4e4e7", side="#f5f5f7", line="#cfcfd2", sel="#0a64d8", text="#262626")


class App:
    def __init__(self, root, path=None, assets=None, settings=None, settings_path=None):
        self.root = root
        self.settings_path = settings_path
        self.settings = settings if isinstance(settings, Settings) else cfg.load(settings_path)
        root.title("Storyboard Viewer")
        root.geometry("1500x900")
        self.sb = None
        self.scene = None
        self.selected = None
        self.zoom = self.settings.zoom
        self.images = ImageIndex()
        self.assets = assets
        self.boxes, self.drawn, self.iid2node = {}, [], {}
        self.photo = None
        self._busy = False
        self.showconn = tk.BooleanVar(value=self.settings.show_connections)
        self._style()
        self._build_ui()
        if path:
            self.open(path)

    # ---- wyglad aplikacji (macOS-like)
    def _style(self):
        fams = set(tkfont.families())
        fam = next((f for f in ["SF Pro Text", "Inter", "Helvetica Neue", "Cantarell", "Noto Sans", "Ubuntu",
                                "Open Sans", "Roboto", "DejaVu Sans"] if f in fams), "TkDefaultFont")
        self.fam = fam
        for nm in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            try:
                tkfont.nametofont(nm).configure(family=fam, size=10)
            except tk.TclError:
                pass
        self.f_bold = tkfont.Font(family=fam, size=11, weight="bold")
        self.f_small = tkfont.Font(family=fam, size=9)
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=UI["bg"], foreground=UI["text"], font=(fam, 10))
        st.configure("Bar.TFrame", background=UI["bar"])
        st.configure("Bar.TLabel", background=UI["bar"])
        st.configure("Bar.TCheckbutton", background=UI["bar"])
        st.map("Bar.TCheckbutton", background=[("active", UI["bar"])])
        st.configure("TButton", padding=(10, 3), background="#ffffff", bordercolor="#c9c9cd",
                     lightcolor="#ffffff", darkcolor="#ffffff", relief="solid", focuscolor="#ffffff")
        st.map("TButton", background=[("active", "#f0f0f2"), ("pressed", "#e2e2e6")])
        st.configure("Tool.TButton", padding=(8, 3), width=3)
        st.configure("Treeview", background=UI["side"], fieldbackground=UI["side"], borderwidth=0,
                     rowheight=24, relief="flat")
        st.map("Treeview", background=[("selected", UI["sel"])], foreground=[("selected", "#ffffff")])
        st.configure("Treeview.Heading", background="#f0f0f2", relief="flat", padding=(6, 4),
                     font=(fam, 9, "bold"), bordercolor=UI["line"])
        st.map("Treeview.Heading", background=[("active", "#e8e8ea")])
        st.configure("TNotebook", background=UI["bg"], borderwidth=0, tabmargins=(8, 6, 8, 0))
        st.configure("TNotebook.Tab", padding=(14, 5), background="#dcdce0", borderwidth=0)
        st.map("TNotebook.Tab", background=[("selected", "#ffffff")])
        st.configure("Vertical.TScrollbar", background="#d0d0d4", troughcolor=UI["side"], borderwidth=0,
                     arrowsize=0, width=10)
        st.configure("Horizontal.TScrollbar", background="#d0d0d4", troughcolor=UI["side"], borderwidth=0,
                     arrowsize=0, width=10)

    def _build_ui(self):
        bar = ttk.Frame(self.root, style="Bar.TFrame")
        bar.pack(fill="x")
        inner = ttk.Frame(bar, style="Bar.TFrame")
        inner.pack(fill="x", padx=10, pady=7)
        ttk.Button(inner, text="Otwórz…", command=self.ask_open).pack(side="left")
        ttk.Button(inner, text="Zasoby…", command=self.ask_assets).pack(side="left", padx=(6, 0))
        ttk.Frame(inner, width=14, style="Bar.TFrame").pack(side="left")
        ttk.Button(inner, text="−", style="Tool.TButton", command=lambda: self.set_zoom(self.zoom / 1.25)).pack(side="left")
        self.zlabel = ttk.Label(inner, text="100%", style="Bar.TLabel", width=6, anchor="center")
        self.zlabel.pack(side="left")
        ttk.Button(inner, text="+", style="Tool.TButton", command=lambda: self.set_zoom(self.zoom * 1.25)).pack(side="left")
        ttk.Frame(inner, width=14, style="Bar.TFrame").pack(side="left")
        ttk.Checkbutton(inner, text="Połączenia", variable=self.showconn, command=self.toggle_conn,
                        style="Bar.TCheckbutton").pack(side="left", padx=6)
        ttk.Button(inner, text="Ustawienia…", command=self.open_settings).pack(side="left", padx=(10, 0))
        self.theme_label = ttk.Label(inner, text="", style="Bar.TLabel")
        self.theme_label.pack(side="left", padx=10)
        self.status = ttk.Label(inner, text="", style="Bar.TLabel")
        self.status.pack(side="right")
        tk.Frame(self.root, height=1, bg=UI["line"]).pack(fill="x")

        pw = tk.PanedWindow(self.root, orient="horizontal", sashwidth=5, sashrelief="flat", bg=UI["line"], bd=0)
        pw.pack(fill="both", expand=True)

        lf = tk.Frame(pw, bg=UI["side"])
        self.tree = ttk.Treeview(lf, show="tree", selectmode="browse")
        sy = ttk.Scrollbar(lf, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        pw.add(lf, minsize=200, width=300, stretch="never")

        cf = tk.Frame(pw)
        self.canvas = tk.Canvas(cf, bg=Pal(self.settings.dark, self.settings.theme).hex(Pal(self.settings.dark, self.settings.theme).canvas), highlightthickness=0)
        hs = ttk.Scrollbar(cf, orient="horizontal", command=self.canvas.xview)
        vs = ttk.Scrollbar(cf, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hs.set, yscrollcommand=vs.set)
        hs.pack(side="bottom", fill="x")
        vs.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.canvas.bind("<Control-Button-4>", lambda e: self.set_zoom(self.zoom * 1.1))
        self.canvas.bind("<Control-Button-5>", lambda e: self.set_zoom(self.zoom / 1.1))
        self.root.bind("<Control-o>", lambda e: self.ask_open())
        self.root.bind("<Control-comma>", lambda e: self.open_settings())
        self.root.bind("<Control-plus>", lambda e: self.set_zoom(self.zoom * 1.25))
        self.root.bind("<Control-equal>", lambda e: self.set_zoom(self.zoom * 1.25))
        self.root.bind("<Control-minus>", lambda e: self.set_zoom(self.zoom / 1.25))
        pw.add(cf, minsize=300, stretch="always")

        nb = ttk.Notebook(pw)
        t1 = tk.Frame(nb, bg="#ffffff")
        self.info = tk.Text(t1, height=12, wrap="word", bd=0, highlightthickness=0, bg="#ffffff",
                            padx=12, pady=10, font=(self.fam, 10), cursor="arrow")
        self.info.tag_configure("h", font=self.f_bold, spacing3=4)
        self.info.tag_configure("k", foreground="#8a8a8e")
        self.info.tag_configure("img_ok", foreground="#1b7f3b")
        self.info.tag_configure("img_no", foreground="#c0392b")
        self.info.pack(fill="x")
        fr, self.conn_tree = self.make_tree(
            t1, ("dir", "type", "detail", "target"),
            ("Kierunek", "Typ", "Właściwość / event", "Cel / źródło"), (90, 90, 130, 300))
        fr.pack(fill="both", expand=True)
        nb.add(t1, text="Wybrany element")
        t2 = tk.Frame(nb)
        fr2, self.scene_tree = self.make_tree(
            t2, ("owner", "type", "detail", "target"),
            ("Element", "Typ", "Właściwość / event", "Cel"), (200, 90, 120, 260))
        fr2.pack(fill="both", expand=True)
        nb.add(t2, text="Wszystkie połączenia sceny")
        pw.add(nb, minsize=300, width=520, stretch="never")

    def make_tree(self, parent, cols, heads, widths):
        fr = tk.Frame(parent)
        tr = ttk.Treeview(fr, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            tr.heading(c, text=h)
            tr.column(c, width=w, anchor="w", stretch=(c == "target"))
        sy = ttk.Scrollbar(fr, command=tr.yview)
        tr.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        tr.pack(fill="both", expand=True)
        tr.tag_configure("out", foreground="#1b7f3b")
        tr.tag_configure("in", foreground="#7a3db3")
        tr._targets = {}
        tr.bind("<Double-1>", self.on_conn_dbl)
        return fr, tr

    @staticmethod
    def fill_conn_tree(tr, rows):
        tr.delete(*tr.get_children())
        tr._targets = {}
        for i, (vals, target, tag) in enumerate(rows):
            iid = "r%d" % i
            tr.insert("", "end", iid=iid, values=vals, tags=(tag,))
            tr._targets[iid] = target

    # ---- ladowanie
    def ask_open(self):
        p = filedialog.askopenfilename(title="Wybierz plik .storyboard lub .xib",
                                       filetypes=[("Interface Builder", "*.storyboard *.xib"), ("Wszystkie", "*.*")])
        if p:
            self.open(p)

    def ask_assets(self):
        d = filedialog.askdirectory(title="Katalog z obrazkami / Assets.xcassets")
        if d:
            self.assets = d
            self.scan_images()
            self.render()
            if self.selected:
                self.show_info(self.selected)

    def scan_images(self):
        root = self.assets or (ImageIndex.guess_root(self.sb.path) if self.sb else None)
        if root:
            self.root.config(cursor="watch")
            self.root.update_idletasks()
            self.images.scan(root)
            self.root.config(cursor="")
            self.status.config(text="Obrazki: %d  (%s)" % (len(self.images.best), os.path.basename(root) or root))

    def open(self, path):
        try:
            self.sb = Storyboard(path)
        except Exception as e:
            messagebox.showerror("Błąd", "Nie udało się wczytać pliku:\n%s" % e)
            return
        self.root.title("Storyboard Viewer — %s" % os.path.basename(path))
        self.scene = None
        self.scan_images()
        self.fill_tree()
        if self.sb.scenes:
            sc = self.sb.scenes[0]
            self.select(sc.children[0] if sc.children else sc)

    def fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.iid2node = {}

        def ins(parent_iid, n):
            iid = "n%d" % len(self.iid2node)
            n.iid = iid
            self.iid2node[iid] = n
            mark = "   ↔" if (n.out or n.inc) else ""
            self.tree.insert(parent_iid, "end", iid=iid, text=n.title() + mark, open=True)
            for ch in n.children:
                ins(iid, ch)

        for sc in self.sb.scenes:
            ins("", sc)

    # ---- rysowanie
    def set_zoom(self, z):
        self.zoom = max(0.25, min(4.0, z))
        self.settings.zoom = self.zoom
        self.zlabel.config(text="%d%%" % round(self.zoom * 100))
        self.render()
        self.save_settings()

    # ---- ustawienia wygladu
    def save_settings(self):
        try:
            cfg.save(self.settings, self.settings_path)
        except OSError:
            pass  # brak mozliwosci zapisu nie powinien psuc podgladu

    def apply_settings(self, new):
        """Zastosuj nowe ustawienia (z okna dialogowego): przerysuj scene i zapisz je na dysku."""
        self.settings = new.validated()
        self.zoom = self.settings.zoom
        self.showconn.set(self.settings.show_connections)
        self.zlabel.config(text="%d%%" % round(self.zoom * 100))
        self.save_settings()
        self.render()

    def open_settings(self):
        SettingsDialog(self)

    def _update_theme_label(self):
        th = get_theme(self.settings.theme)
        self.theme_label.config(text="%s · %s" % (th.name, "ciemny" if self.settings.dark else "jasny"))

    def toggle_conn(self):
        self.settings.show_connections = bool(self.showconn.get())
        self.canvas.itemconfigure("conn", state="normal" if self.showconn.get() else "hidden")

    def render(self):
        if self.scene is None or self.sb is None:
            return
        if not HAVE_PIL:
            messagebox.showerror("Brak Pillow", "Zainstaluj Pillow:\n  sudo apt install python3-pil\nlub  pip install pillow")
            return
        c = self.canvas
        self.root.config(cursor="watch")
        self.root.update_idletasks()
        try:
            st = self.settings
            r = Renderer(self.sb, self.images, self.zoom, st.dark, st.resolved_chrome(self.sb.is_mac),
                         theme=st.theme, accent=st.accent)
            img = r.render(self.scene)
        except Exception as e:
            self.root.config(cursor="")
            messagebox.showerror("Błąd renderowania", str(e))
            return
        self.root.config(cursor="")
        pal = Pal(self.settings.dark, self.settings.theme, self.settings.accent)
        self._update_theme_label()
        c.delete("all")
        c.configure(bg=pal.hex(pal.canvas))
        self.boxes, self.drawn = {}, []
        if img is None:
            c.create_text(40, 40, anchor="nw", fill=pal.hex(pal.text2), font=(self.fam, 12),
                          text="Ta scena nie ma widoków do narysowania\n(np. UINavigationController).\n"
                               "Połączenia zobaczysz w panelu po prawej.")
            self.rows_scene()
            return
        buf = io.BytesIO()
        img.save(buf, "PNG", compress_level=1)
        self.photo = tk.PhotoImage(data=base64.b64encode(buf.getvalue()).decode("ascii"))
        c.create_image(0, 0, anchor="nw", image=self.photo)
        c.configure(scrollregion=(0, 0, img.width, img.height))
        self.drawn = r.boxes
        self.boxes = {n: b for n, b in r.boxes}
        for n, b in self.drawn:
            if n.out or n.inc:
                c.create_rectangle(*b, outline="#ff9f0a", width=1, dash=(3, 2), tags="conn")
        self.toggle_conn()
        self.rows_scene()
        if self.selected is not None and self.selected.scene is self.scene:
            self.highlight(self.selected)

    def rows_scene(self):
        rows = []
        for n in Storyboard.iter_nodes(self.scene):
            for cn in n.out:
                rows.append(((n.title(), cn.type_name(), cn.detail(), cn.target()), n, "out"))
        self.fill_conn_tree(self.scene_tree, rows)

    def highlight(self, n):
        c = self.canvas
        c.delete("hl")
        b = self.boxes.get(n)

        def center(bx):
            return (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2

        if b:
            c.create_rectangle(*b, outline="#0a84ff", width=2, tags="hl")
            for hx in (b[0], (b[0] + b[2]) / 2, b[2]):
                for hy in (b[1], (b[1] + b[3]) / 2, b[3]):
                    if hx == (b[0] + b[2]) / 2 and hy == (b[1] + b[3]) / 2:
                        continue
                    c.create_rectangle(hx - 3, hy - 3, hx + 3, hy + 3, fill="#ffffff", outline="#0a84ff", tags="hl")
        for cn in n.out:
            d = cn.dest
            if d is not None and d is not n and d in self.boxes:
                c.create_rectangle(*self.boxes[d], outline="#30d158", width=3, tags="hl")
                if b:
                    x0, y0 = center(b)
                    x1, y1 = center(self.boxes[d])
                    c.create_line(x0, y0, x1, y1, arrow="last", fill="#30d158", width=2, dash=(5, 3), tags="hl")
        for cn in n.inc:
            o = cn.owner
            if o is not n and o in self.boxes:
                c.create_rectangle(*self.boxes[o], outline="#bf5af2", width=3, tags="hl")
                if b:
                    x0, y0 = center(self.boxes[o])
                    x1, y1 = center(b)
                    c.create_line(x0, y0, x1, y1, arrow="last", fill="#bf5af2", width=2, dash=(5, 3), tags="hl")

    # ---- zaznaczanie
    def select(self, n, from_tree=False):
        if n.scene is not self.scene:
            self.scene = n.scene
            self.selected = n
            self.render()
        self.selected = n
        self.highlight(n)
        self.show_info(n)
        if not from_tree and n.iid:
            self._busy = True
            try:
                self.tree.selection_set(n.iid)
                self.tree.see(n.iid)
            finally:
                self._busy = False

    def show_info(self, n):
        e = n.el
        t = self.info
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("end", n.title() + "\n", "h")

        def kv(k, v):
            t.insert("end", k + "  ", "k")
            t.insert("end", str(v) + "\n")

        kv("tag", "<%s>   id=%s" % (e.tag, n.id))
        if n.frame:
            kv("ramka", "x=%g  y=%g  w=%g  h=%g%s" % (n.frame + (("   (y liczone od dołu rodzica)" if self.sb.is_mac else ""),)))
        img = n.image_name()
        if img:
            p = self.images.path(img)
            t.insert("end", "obrazek  ", "k")
            t.insert("end", "%s  →  %s\n" % (img, p if p else "nie znaleziono pliku (użyj „Zasoby…”)"),
                     "img_ok" if p else "img_no")
        attrs = ["%s=%s" % (k, v) for k, v in e.attrib.items() if k != "id"]
        cell = n.cell()
        if cell is not None:
            attrs += ["cell.%s=%s" % (k, v) for k, v in cell.attrib.items() if k != "id"]
        if attrs:
            t.insert("end", "\natrybuty  ", "k")
            t.insert("end", ", ".join(attrs) + "\n")
        t.insert("end", "\npołączeń: wychodzących %d, przychodzących %d  (dwuklik = skok do celu)" % (len(n.out), len(n.inc)), "k")
        t.configure(state="disabled")
        rows = []
        for cn in n.out:
            rows.append((("→ wychodzi", cn.type_name(), cn.detail(), cn.target()), cn.dest, "out"))
        for cn in n.inc:
            det = cn.detail()
            if cn.kind == "action":
                det = ("%s  %s" % (det, cn.el.get("selector"))).strip()
            rows.append((("← przychodzi", cn.type_name(), det, "z: " + cn.owner.title()), cn.owner, "in"))
        self.fill_conn_tree(self.conn_tree, rows)

    def on_tree_select(self, _ev):
        if self._busy:
            return
        sel = self.tree.selection()
        if sel:
            self.select(self.iid2node[sel[0]], from_tree=True)

    def on_click(self, ev):
        x, y = self.canvas.canvasx(ev.x), self.canvas.canvasy(ev.y)
        hit = None
        for n, (x0, y0, x1, y1) in self.drawn:
            if x0 <= x <= x1 and y0 <= y <= y1:
                hit = n
        if hit:
            self.select(hit)

    def on_conn_dbl(self, ev):
        tr = ev.widget
        n = tr._targets.get(tr.focus())
        if n is not None:
            self.select(n)


class SettingsDialog:
    """Okno ustawien wygladu renderu: motyw (Tiger ... Golden Gate), tryb, akcent, ramka okna."""

    CHROME_CHOICES = (("Automatycznie", None), ("Zawsze", True), ("Nigdy", False))

    def __init__(self, app):
        self.app = app
        st = app.settings
        self.win = tk.Toplevel(app.root)
        self.win.title("Ustawienia wyglądu")
        self.win.transient(app.root)
        self.win.resizable(False, False)
        self.var_theme = tk.StringVar(value=st.theme)
        self.var_dark = tk.StringVar(value=st.appearance)
        self.var_accent = tk.StringVar(value=st.accent)
        self.var_chrome = tk.StringVar(value=self._chrome_label(st.chrome))
        self.var_conn = tk.BooleanVar(value=st.show_connections)
        self.desc = None
        self._build()
        self._show_desc()

    @classmethod
    def _chrome_label(cls, value):
        return next(lbl for lbl, v in cls.CHROME_CHOICES if v == value)

    def _build(self):
        w = self.win
        body = ttk.Frame(w, padding=14)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text="Wygląd interfejsu", font=self.app.f_bold).grid(row=0, column=0, sticky="w")
        themes = ttk.Frame(body)
        themes.grid(row=1, column=0, sticky="w", pady=(6, 10))
        for t in THEMES:
            ttk.Radiobutton(themes, text="%s   (macOS %s)" % (t.name, t.os), value=t.id, variable=self.var_theme,
                            command=self.changed).pack(anchor="w", pady=1)
        self.desc = ttk.Label(body, wraplength=420, justify="left")
        self.desc.grid(row=2, column=0, sticky="w", pady=(0, 12))

        ttk.Label(body, text="Tryb", font=self.app.f_bold).grid(row=3, column=0, sticky="w")
        modes = ttk.Frame(body)
        modes.grid(row=4, column=0, sticky="w", pady=(4, 10))
        ttk.Radiobutton(modes, text="Jasny", value="light", variable=self.var_dark, command=self.changed).pack(side="left")
        ttk.Radiobutton(modes, text="Ciemny", value="dark", variable=self.var_dark, command=self.changed).pack(side="left", padx=12)

        opts = ttk.Frame(body)
        opts.grid(row=5, column=0, sticky="w")
        ttk.Label(opts, text="Kolor akcentu:").grid(row=0, column=0, sticky="w", pady=3)
        acc = ttk.Combobox(opts, state="readonly", width=16, textvariable=self.var_accent, values=list(ACCENTS))
        acc.grid(row=0, column=1, padx=8)
        ttk.Label(opts, text="Ramka okna macOS:").grid(row=1, column=0, sticky="w", pady=3)
        chrome = ttk.Combobox(opts, state="readonly", width=16, textvariable=self.var_chrome,
                              values=[lbl for lbl, _ in self.CHROME_CHOICES])
        chrome.grid(row=1, column=1, padx=8)
        for box in (acc, chrome):
            box.bind("<<ComboboxSelected>>", lambda e: self.changed())
        ttk.Checkbutton(body, text="Pokazuj ramki połączeń na podglądzie", variable=self.var_conn,
                        command=self.changed).grid(row=6, column=0, sticky="w", pady=(10, 0))

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, sticky="e", pady=(14, 0))
        ttk.Button(btns, text="Przywróć domyślne", command=self.reset).pack(side="left", padx=6)
        ttk.Button(btns, text="Zamknij", command=self.win.destroy).pack(side="left")

    def collect(self):
        chrome = dict(self.CHROME_CHOICES).get(self.var_chrome.get())
        return Settings(theme=self.var_theme.get(), appearance=self.var_dark.get(), accent=self.var_accent.get(),
                        chrome=chrome, zoom=self.app.settings.zoom, show_connections=bool(self.var_conn.get()))

    def changed(self):
        self._show_desc()
        self.app.apply_settings(self.collect())

    def _show_desc(self):
        t = get_theme(self.var_theme.get())
        self.desc.config(text=t.desc)

    def reset(self):
        d = Settings(zoom=self.app.settings.zoom)
        self.var_theme.set(d.theme)
        self.var_dark.set(d.appearance)
        self.var_accent.set(d.accent)
        self.var_chrome.set(self._chrome_label(d.chrome))
        self.var_conn.set(d.show_connections)
        self.changed()
