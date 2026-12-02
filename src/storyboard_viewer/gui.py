"""Main window (tkinter): scene tree, preview, connection tables, source viewer and settings dialog."""
import base64
import io
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

from . import osutil
from . import settings as cfg
from .i18n import LANGUAGES, set_language, t
from .document import Document, IndexCache
from .images import ImageIndex
from .menus import is_menu_node
from .model import Storyboard
from .project import Project
from .renderer import HAVE_PIL, Renderer
from .settings import Settings
from .sources import SourceIndex
from .sourceview import SourceView
from .style import Pal
from .tabbar import TabBar
from .themes import ACCENTS, THEMES, get_theme

UI = dict(bg="#ececec", bar="#e4e4e7", side="#f5f5f7", line="#cfcfd2", sel="#0a64d8", text="#262626")
HOVER_COLOR = "#ffcc00"
ARROW_COLOR = "#ff9f0a"
MAX_STATUS_CONNECTIONS = 3
POLL_MS = 50                         # how often the UI checks whether a background scan has finished


class App:
    def __init__(self, root, path=None, project=None, settings=None, settings_path=None, background=True):
        self.root = root
        self.background = background       # False: no worker threads (used by the tests)
        self.settings_path = settings_path
        self.settings = settings if isinstance(settings, Settings) else cfg.load(settings_path)
        set_language(self.settings.language)
        root.title(t("app.title"))
        root.geometry("1620x940")
        self.docs, self.doc = [], None       # open documents (tabs) and the active one
        self.project = None                  # the open Xcode project (project.Project) or None
        self.indexes = IndexCache()
        self._pending = {}                   # folder -> documents waiting for its (running) scan
        self._project_token = 0              # identifies the latest project scan
        # the active document is mirrored into these attributes
        self.sb = None
        self.scene = None
        self.selected = None
        self.images, self.sources = ImageIndex(), SourceIndex()
        self.project_root = None
        self.zoom = self.settings.zoom
        self.boxes, self.drawn, self.iid2node = {}, [], {}
        self.proj_iid2path, self.path2proj_iid = {}, {}
        self.photo = None
        self._busy = False
        self._hover_key = None
        self._dialog = None
        self.showconn = tk.BooleanVar(value=self.settings.show_connections)
        self._style()
        self._build_ui()
        self.show_empty()
        self.fill_project_tree()
        if project:
            self.open_project(project)
        if path:
            self.open(path)

    # ------------------------------------------------------------------ look of the application itself
    def _style(self):
        fams = set(tkfont.families())
        fam = next((f for f in ["SF Pro Text", "Segoe UI", "Inter", "Helvetica Neue", "Cantarell", "Noto Sans", "Ubuntu",
                                "Open Sans", "Roboto", "DejaVu Sans"] if f in fams), "TkDefaultFont")
        self.fam = fam
        for nm in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            try:
                tkfont.nametofont(nm).configure(family=fam, size=10)
            except tk.TclError:
                pass
        self.f_bold = tkfont.Font(family=fam, size=11, weight="bold")
        st = ttk.Style()
        st.theme_use("clam")
        st.configure(".", background=UI["bg"], foreground=UI["text"], font=(fam, 10))
        st.configure("Bar.TFrame", background=UI["bar"])
        st.configure("Bar.TLabel", background=UI["bar"])
        st.configure("Status.TLabel", background=UI["bar"], padding=(10, 4))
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
        for orient in ("Vertical", "Horizontal"):
            st.configure(orient + ".TScrollbar", background="#d0d0d4", troughcolor=UI["side"], borderwidth=0,
                         arrowsize=0, width=10)

    def _build_ui(self):
        bar = ttk.Frame(self.root, style="Bar.TFrame")
        bar.pack(fill="x")
        inner = ttk.Frame(bar, style="Bar.TFrame")
        inner.pack(fill="x", padx=10, pady=7)
        ttk.Button(inner, text=t("toolbar.open"), command=self.ask_open).pack(side="left")
        ttk.Button(inner, text=t("toolbar.project"), command=self.ask_project).pack(side="left", padx=(6, 0))
        ttk.Frame(inner, width=14, style="Bar.TFrame").pack(side="left")
        ttk.Button(inner, text="−", style="Tool.TButton", command=lambda: self.set_zoom(self.zoom / 1.25)).pack(side="left")
        self.zlabel = ttk.Label(inner, text="%d%%" % round(self.zoom * 100), style="Bar.TLabel", width=6, anchor="center")
        self.zlabel.pack(side="left")
        ttk.Button(inner, text="+", style="Tool.TButton", command=lambda: self.set_zoom(self.zoom * 1.25)).pack(side="left")
        ttk.Frame(inner, width=14, style="Bar.TFrame").pack(side="left")
        ttk.Checkbutton(inner, text=t("toolbar.connections"), variable=self.showconn, command=self.toggle_conn,
                        style="Bar.TCheckbutton").pack(side="left", padx=6)
        ttk.Button(inner, text=t("toolbar.settings"), command=self.open_settings).pack(side="left", padx=(10, 0))
        self.theme_label = ttk.Label(inner, text="", style="Bar.TLabel")
        self.theme_label.pack(side="left", padx=10)
        self.status = ttk.Label(inner, text="", style="Bar.TLabel")
        self.status.pack(side="right")
        tk.Frame(self.root, height=1, bg=UI["line"]).pack(fill="x")

        # the tab strip with the open documents
        self.tabs = TabBar(self.root, on_select=self._tab_selected, on_close=self._tab_closed,
                           font=(self.fam, 10), bold=(self.fam, 10, "bold"))
        self.tabs.frame.pack(fill="x")
        tk.Frame(self.root, height=1, bg=UI["line"]).pack(fill="x")

        # the hover description lives in a status bar below everything else
        self.hover_label = ttk.Label(self.root, text=t("src.hint"), style="Status.TLabel", anchor="w")
        self.hover_label.pack(side="bottom", fill="x")
        tk.Frame(self.root, height=1, bg=UI["line"]).pack(side="bottom", fill="x")

        pw = tk.PanedWindow(self.root, orient="horizontal", sashwidth=5, sashrelief="flat", bg=UI["line"], bd=0)
        pw.pack(fill="both", expand=True)

        # left column: the project panel (top) and the scenes of the active document (bottom)
        left = tk.PanedWindow(pw, orient="vertical", sashwidth=5, sashrelief="flat", bg=UI["line"], bd=0)
        pf = tk.Frame(left, bg=UI["side"])
        head = ttk.Frame(pf)
        head.pack(fill="x", padx=8, pady=(6, 2))
        self.proj_header = ttk.Label(head, text=t("proj.title"), font=self.f_bold)
        self.proj_header.pack(side="left")
        ttk.Button(head, text="×", style="Tool.TButton", command=self.close_project).pack(side="right")
        frow = ttk.Frame(pf)
        frow.pack(fill="x", padx=8, pady=(0, 4))
        ttk.Label(frow, text=t("proj.filter")).pack(side="left")
        self.filter_entry = ttk.Entry(frow)
        self.filter_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))
        self.filter_entry.bind("<KeyRelease>", lambda e: self.fill_project_tree())
        self.proj_hint = ttk.Label(pf, text=t("proj.empty"), wraplength=240, justify="left", padding=(10, 4))
        self.proj_hint.pack(fill="x")
        prow = tk.Frame(pf, bg=UI["side"])
        prow.pack(fill="both", expand=True)
        self.proj_tree = ttk.Treeview(prow, show="tree", selectmode="browse")
        psy = ttk.Scrollbar(prow, command=self.proj_tree.yview)
        self.proj_tree.configure(yscrollcommand=psy.set)
        psy.pack(side="right", fill="y")
        self.proj_tree.pack(fill="both", expand=True)
        self.proj_tree.tag_configure("dir", foreground="#6b6b70")
        self.proj_tree.bind("<<TreeviewSelect>>", self.on_project_select)
        left.add(pf, minsize=110, height=250, stretch="always")

        lf = tk.Frame(left, bg=UI["side"])
        ttk.Label(lf, text=t("scenes.title"), font=self.f_bold, padding=(10, 6, 0, 2)).pack(fill="x")
        trow = tk.Frame(lf, bg=UI["side"])
        trow.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(trow, show="tree", selectmode="browse")
        sy = ttk.Scrollbar(trow, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)
        left.add(lf, minsize=110, stretch="always")
        pw.add(left, minsize=200, width=290, stretch="never")

        cf = tk.Frame(pw)
        pal = Pal(self.settings.dark, self.settings.theme)
        self.canvas = tk.Canvas(cf, bg=pal.hex(pal.canvas), highlightthickness=0)
        hs = ttk.Scrollbar(cf, orient="horizontal", command=self.canvas.xview)
        vs = ttk.Scrollbar(cf, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hs.set, yscrollcommand=vs.set)
        hs.pack(side="bottom", fill="x")
        vs.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Motion>", self.on_canvas_motion)
        self.canvas.bind("<Leave>", lambda e: self.clear_hover())
        self.canvas.bind("<Button-4>", lambda e: self.canvas.yview_scroll(-3, "units"))
        self.canvas.bind("<Button-5>", lambda e: self.canvas.yview_scroll(3, "units"))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        mod = osutil.modifier_key()                      # Command on macOS, Control elsewhere
        self.canvas.bind("<Control-Button-4>", lambda e: self.set_zoom(self.zoom * 1.1))          # X11 wheel
        self.canvas.bind("<Control-Button-5>", lambda e: self.set_zoom(self.zoom / 1.1))
        self.canvas.bind("<%s-MouseWheel>" % mod, lambda e: self.set_zoom(self.zoom * (1.1 if e.delta > 0 else 1 / 1.1)))
        self.root.bind("<%s-o>" % mod, lambda e: self.ask_open())
        self.root.bind("<%s-O>" % mod, lambda e: self.ask_project())          # Shift + O: open a project
        self.root.bind("<%s-w>" % mod, lambda e: self.close_current())
        self.root.bind("<Control-Tab>", lambda e: self.next_tab(1))
        for seq in ("<Control-Shift-Tab>", "<Control-ISO_Left_Tab>"):     # the second keysym exists on X11 only
            try:
                self.root.bind(seq, lambda e: self.next_tab(-1))
            except tk.TclError:
                pass
        self.root.bind("<%s-comma>" % mod, lambda e: self.open_settings())
        self.root.bind("<%s-plus>" % mod, lambda e: self.set_zoom(self.zoom * 1.25))
        self.root.bind("<%s-equal>" % mod, lambda e: self.set_zoom(self.zoom * 1.25))
        self.root.bind("<%s-minus>" % mod, lambda e: self.set_zoom(self.zoom / 1.25))
        pw.add(cf, minsize=280, stretch="always")

        # right column: connection tables (top) and the source viewer (bottom)
        right = tk.PanedWindow(pw, orient="vertical", sashwidth=5, sashrelief="flat", bg=UI["line"], bd=0)
        nb = ttk.Notebook(right)
        t1 = tk.Frame(nb, bg="#ffffff")
        self.info = tk.Text(t1, height=9, wrap="word", bd=0, highlightthickness=0, bg="#ffffff",
                            padx=12, pady=8, font=(self.fam, 10), cursor="arrow")
        self.info.tag_configure("h", font=self.f_bold, spacing3=4)
        self.info.tag_configure("k", foreground="#8a8a8e")
        self.info.tag_configure("img_ok", foreground="#1b7f3b")
        self.info.tag_configure("img_no", foreground="#c0392b")
        self.info.pack(fill="x")
        fr, self.conn_tree = self.make_tree(
            t1, ("dir", "type", "detail", "target", "file", "line"),
            (t("col.direction"), t("col.type"), t("col.detail"), t("col.target"), t("col.file"), t("col.line")),
            (90, 84, 120, 230, 140, 48))
        fr.pack(fill="both", expand=True)
        nb.add(t1, text=t("tab.element"))
        t2 = tk.Frame(nb)
        fr2, self.scene_tree = self.make_tree(
            t2, ("owner", "type", "detail", "target", "file", "line"),
            (t("col.element"), t("col.type"), t("col.detail"), t("col.target"), t("col.file"), t("col.line")),
            (170, 84, 110, 210, 140, 48))
        fr2.pack(fill="both", expand=True)
        nb.add(t2, text=t("tab.scene"))
        right.add(nb, minsize=220, stretch="always")
        self.srcview = SourceView(right, font="TkFixedFont", on_hover=self.on_src_hover, on_click=self.on_src_click)
        right.add(self.srcview.frame, minsize=170, height=340, stretch="always")
        pw.add(right, minsize=360, width=620, stretch="never")

    def make_tree(self, parent, cols, heads, widths):
        fr = tk.Frame(parent)
        tr = ttk.Treeview(fr, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            tr.heading(c, text=h)
            tr.column(c, width=w, anchor="e" if c == "line" else "w", stretch=(c == "target"))
        sy = ttk.Scrollbar(fr, command=tr.yview)
        tr.configure(yscrollcommand=sy.set)
        sy.pack(side="right", fill="y")
        tr.pack(fill="both", expand=True)
        tr.tag_configure("out", foreground="#1b7f3b")
        tr.tag_configure("in", foreground="#7a3db3")
        tr._targets, tr._conns, tr._rows = {}, {}, []
        tr.bind("<Double-1>", self.on_conn_dbl)
        tr.bind("<<TreeviewSelect>>", self.on_conn_select)
        tr.bind("<Motion>", self.on_conn_motion)
        tr.bind("<Leave>", lambda e: self.clear_hover())
        return fr, tr

    @staticmethod
    def fill_conn_tree(tr, rows):
        """rows: [(values, jump_target_node, tag, conn)]"""
        tr.delete(*tr.get_children())
        tr._targets, tr._conns, tr._rows = {}, {}, []
        for i, (vals, target, tag, conn) in enumerate(rows):
            iid = "r%d" % i
            tr.insert("", "end", iid=iid, values=vals, tags=(tag,))
            tr._targets[iid] = target
            tr._conns[iid] = conn
            tr._rows.append(vals)

    @staticmethod
    def src_cells(conn):
        ref = conn.src
        return (ref.name, str(ref.line)) if ref else ("", "")

    # ------------------------------------------------------------------ loading
    def ask_open(self):
        p = filedialog.askopenfilename(title=t("dlg.open_title"),
                                       filetypes=[(t("dlg.filetype_ib"), "*.storyboard *.xib"),
                                                  (t("dlg.filetype_all"), "*.*")])
        if p:
            self.open(p)

    def ask_project(self):
        """Choose an Xcode project (the .xcodeproj or its folder); its storyboards and xibs appear in the project panel."""
        d = filedialog.askdirectory(title=t("dlg.project_title"))
        if d:
            self.open_project(d)

    def _root_for(self, path):
        """Folder whose images and sources belong to a document: the project folder, else the detected one."""
        if self.project is not None and self.project.contains(path):
            return self.project.root
        return ImageIndex.guess_root(path)

    # ------------------------------------------------------------------ background work
    def _background(self, work, done):
        """Run ``work()`` on a worker thread; ``done(result, error)`` is called later on the UI thread.

        The window stays usable while a big folder is scanned. With ``background=False`` (tests) everything runs at once.
        """
        if not self.background:
            try:
                result, error = work(), None
            except Exception as e:  # noqa: BLE001 - reported through ``done``
                result, error = None, e
            done(result, error)
            return
        box = {}

        def runner():
            try:
                box["result"] = work()
            except Exception as e:  # noqa: BLE001
                box["error"] = e

        thread = threading.Thread(target=runner, daemon=True)
        thread.start()

        def poll():
            if thread.is_alive():
                self.root.after(POLL_MS, poll)
            else:
                done(box.get("result"), box.get("error"))

        self.root.after(POLL_MS, poll)

    def _ensure_indexes(self, doc):
        """Give ``doc`` the image / source indexes of its folder: at once when cached, otherwise from a worker thread."""
        root = doc.root
        cached = self.indexes.peek(root)
        if cached is not None:
            self._indexed(doc, root, *cached)
            return
        waiting = self._pending.setdefault(root, [])
        waiting.append(doc)
        if len(waiting) > 1:                      # a scan of this folder is already running
            return

        def finished(result, error):
            docs = self._pending.pop(root, [])
            if error is None:
                self.indexes.store(root, result)
                value = result
            else:                                 # an unreadable folder: carry on without images and links
                value = (ImageIndex(), SourceIndex())
            for d in docs:
                self._indexed(d, root, *value)

        self.update_status()
        self._background(lambda: IndexCache.build(root), finished)

    def _indexed(self, doc, root, images, sources):
        """The indexes of ``root`` are ready: link the document's connections to the source lines."""
        if doc not in self.docs or doc.root != root:      # closed or moved to another folder in the meantime
            return
        doc.images, doc.sources = images, sources
        sources.attach(doc.sb)
        if doc is not self.doc:
            return
        self.images, self.sources, self.project_root = images, sources, root
        self.update_status()
        self.render()
        self.srcview.show_message(t("src.empty"))
        if self.selected is not None:
            self.show_info(self.selected)
            self.pick_source(self.selected)

    def _reroot(self, doc):
        """Point a document at the right folder (after a project was opened or closed) and link its sources again."""
        root = self._root_for(doc.path)
        if root != doc.root:
            doc.root = root
            if doc is self.doc:
                self.project_root = root
            self._ensure_indexes(doc)

    def update_status(self):
        root = self.project_root
        if not root:
            self.status.config(text="")
        elif root in self._pending:
            self.status.config(text=t("status.indexing", folder=os.path.basename(root) or root))
        else:
            self.status.config(text=t("toolbar.sources_status", images=len(self.images.best),
                                      sources=self.sources.file_count, folder=os.path.basename(root) or root))

    def open(self, path):
        """Open a storyboard / xib in a tab (an already open file is just brought to the front)."""
        path = os.path.abspath(path)
        existing = next((d for d in self.docs if d.path == path), None)
        if existing is not None:
            self.activate(existing)
            return existing
        try:
            sb = Storyboard(path)
        except Exception as e:  # noqa: BLE001 - any parse problem is reported to the user
            messagebox.showerror(t("err.title"), t("err.load_failed", error=e))
            return None
        doc = Document(path, sb, self._root_for(path), ImageIndex(), SourceIndex())     # empty indexes until ready
        self.docs.append(doc)
        self.tabs.add(doc.path, doc.title)
        self._ensure_indexes(doc)
        self.activate(doc)
        return doc

    def fill_tree(self):
        self.tree.delete(*self.tree.get_children())
        self.iid2node = {}
        if self.sb is None:
            return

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

    # ------------------------------------------------------------------ documents (tabs)
    def _save_state(self):
        if self.doc is not None:
            self.doc.scene, self.doc.selected = self.scene, self.selected

    def activate(self, doc):
        """Make ``doc`` the active document: restore its scene and selection."""
        if doc is self.doc:
            return
        self._save_state()
        self.doc, self.sb = doc, doc.sb
        self.scene, self.selected = doc.scene, doc.selected
        self.images, self.sources, self.project_root = doc.images, doc.sources, doc.root
        self._hover_key = None
        self.root.title("%s — %s" % (t("app.title"), doc.title))
        self.tabs.activate(doc.path)
        self.fill_tree()
        self.update_status()
        self.srcview.show_message(t("src.empty"))
        if self.scene is None:
            if doc.sb.scenes:
                sc = doc.sb.scenes[0]
                self.select(sc.children[0] if sc.children else sc)
        else:
            self.render()
            if self.selected is not None:
                self.highlight(self.selected)
                self.show_info(self.selected)
                self.pick_source(self.selected)
        self._sync_project_selection()

    def close_doc(self, doc):
        """Close a tab; the neighbouring document becomes active (or the empty view is shown)."""
        if doc not in self.docs:
            return
        index = self.docs.index(doc)
        was_active = doc is self.doc
        self.docs.remove(doc)
        self.tabs.remove(doc.path)
        if not was_active:
            return
        self.doc = None
        if self.docs:
            self.activate(self.docs[min(index, len(self.docs) - 1)])
        else:
            self.show_empty()

    def close_current(self):
        if self.doc is not None:
            self.close_doc(self.doc)

    def next_tab(self, step=1):
        if len(self.docs) > 1 and self.doc is not None:
            self.activate(self.docs[(self.docs.index(self.doc) + step) % len(self.docs)])

    def _tab_selected(self, key):
        doc = next((d for d in self.docs if d.path == key), None)
        if doc is not None and doc is not self.doc:
            self.activate(doc)

    def _tab_closed(self, key):
        doc = next((d for d in self.docs if d.path == key), None)
        if doc is not None:
            self.close_doc(doc)

    def show_empty(self):
        """The view without any open document."""
        self.doc = self.sb = self.scene = self.selected = None
        self.boxes, self.drawn, self._hover_key = {}, [], None
        self.project_root = None
        self.iid2node = {}
        self.tree.delete(*self.tree.get_children())
        pal = Pal(self.settings.dark, self.settings.theme, self.settings.accent)
        c = self.canvas
        c.delete("all")
        c.configure(bg=pal.hex(pal.canvas), scrollregion=(0, 0, 1, 1))
        c.create_text(40, 40, anchor="nw", fill=pal.hex(pal.text2), font=(self.fam, 12), text=t("canvas.empty"))
        for tr in (self.conn_tree, self.scene_tree):
            self.fill_conn_tree(tr, [])
        self.srcview.show_message(t("src.empty"))
        self.status.config(text="")
        self.root.title(t("app.title"))
        self._update_theme_label()

    # ------------------------------------------------------------------ project panel
    def open_project(self, path):
        """Open an Xcode project: list its storyboard / xib files in the project panel (scanned in the background)."""
        try:
            project = Project.from_path(path)
        except (OSError, ValueError) as e:
            messagebox.showerror(t("err.title"), t("err.project_failed", error=e))
            return None
        self._project_token += 1
        token = self._project_token
        self.proj_header.config(text=project.name)
        self.proj_hint.config(text=t("proj.scanning"))

        def finished(_result, error):
            if token != self._project_token:                  # another project was chosen (or this one closed) meanwhile
                return
            if error is not None:
                messagebox.showerror(t("err.title"), t("err.project_failed", error=error))
                self.fill_project_tree()
                return
            self.project = project
            self.filter_entry.delete(0, "end")
            self.fill_project_tree()
            for doc in list(self.docs):
                self._reroot(doc)
            self._sync_project_selection()

        self._background(project.scan, finished)
        return project

    def close_project(self):
        self._project_token += 1                              # also cancels a scan that is still running
        self.project = None
        self.fill_project_tree()
        for doc in list(self.docs):
            self._reroot(doc)

    def fill_project_tree(self):
        tr = self.proj_tree
        tr.delete(*tr.get_children())
        self.proj_iid2path, self.path2proj_iid = {}, {}
        if self.project is None:
            self.proj_header.config(text=t("proj.title"))
            self.proj_hint.config(text=t("proj.empty"))
            return
        query = self.filter_entry.get().strip()
        top = self.project.filter(query)

        def ins(parent_iid, item, depth):
            iid = "p%d" % len(self.proj_iid2path)
            self.proj_iid2path[iid] = item.path
            if not item.is_dir:
                self.path2proj_iid[item.path] = iid
            tr.insert(parent_iid, "end", iid=iid, text=item.name, open=bool(query) or depth < 3,
                      tags=("dir" if item.is_dir else "file",))
            for child in item.children:
                ins(iid, child, depth + 1)

        for child in top.children:
            ins("", child, 0)
        self.proj_header.config(text=t("proj.header", name=self.project.name, count=len(self.project.files)))
        self.proj_hint.config(text="" if self.project.files else t("proj.no_files"))

    def _sync_project_selection(self):
        """Select the active document in the project tree (without opening it again)."""
        if self.project is None or self.doc is None:
            return
        iid = self.path2proj_iid.get(self.doc.path)
        if not iid:
            return
        if tuple(self.proj_tree.selection()) != (iid,):       # an unchanged selection would only raise another event
            self._busy = True
            try:
                self.proj_tree.selection_set(iid)
            finally:
                self._busy = False
        self.proj_tree.see(iid)

    def on_project_select(self, _ev):
        # <<TreeviewSelect>> is delivered *after* a programmatic selection_set returned, so the _busy flag cannot
        # protect us from our own events: a file that is already shown must simply be ignored.
        if self._busy:
            return
        sel = self.proj_tree.selection()
        path = self.proj_iid2path.get(sel[0]) if sel else None
        if not path or not os.path.isfile(path):
            return
        if self.doc is not None and self.doc.path == os.path.abspath(path):
            return
        self.open(path)

    # ------------------------------------------------------------------ drawing
    def set_zoom(self, z):
        self.zoom = max(0.25, min(4.0, z))
        self.settings.zoom = self.zoom
        self.zlabel.config(text="%d%%" % round(self.zoom * 100))
        self.render()
        self.save_settings()

    def toggle_conn(self):
        self.settings.show_connections = bool(self.showconn.get())
        self.canvas.itemconfigure("conn", state="normal" if self.showconn.get() else "hidden")

    def render(self):
        if self.scene is None or self.sb is None:
            return
        if not HAVE_PIL:
            messagebox.showerror(t("err.no_pillow_title"), t("err.no_pillow"))
            return
        c = self.canvas
        try:
            st = self.settings
            r = Renderer(self.sb, self.images, self.zoom, st.dark, st.resolved_chrome(self.sb.is_mac),
                         theme=st.theme, accent=st.accent)
            focus = self.selected if (self.selected is not None and is_menu_node(self.selected)
                                      and self.selected.scene is self.scene) else None
            img = r.render(self.scene, focus=focus)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(t("err.render_title"), str(e))
            return
        pal = Pal(self.settings.dark, self.settings.theme, self.settings.accent)
        self._update_theme_label()
        c.delete("all")
        c.configure(bg=pal.hex(pal.canvas))
        self.boxes, self.drawn, self._hover_key = {}, [], None
        if img is None:
            c.create_text(40, 40, anchor="nw", fill=pal.hex(pal.text2), font=(self.fam, 12), text=t("canvas.no_views"))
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
                rows.append(((n.title(), cn.type_name(), cn.detail(), cn.target()) + self.src_cells(cn), n, "out", cn))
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

    # ------------------------------------------------------------------ source viewer
    def display_path(self, path):
        root = self.project_root
        try:
            if root and os.path.commonpath([os.path.abspath(root), os.path.abspath(path)]) == os.path.abspath(root):
                return os.path.relpath(path, root)
        except ValueError:  # e.g. different drives
            pass
        return path

    def show_source(self, path, line=None):
        lines = self.sources.lines(path)
        if lines is None:
            self.srcview.show_message(t("src.missing", path=path))
            return
        marked = self.sb.source_marks.get(path, {}) if self.sb is not None else {}
        self.srcview.show(path, self.display_path(path), lines, marked, line)

    def why_no_source(self, conns):
        """A message that explains why connections have no source line (None: nothing helpful to say)."""
        root = self.project_root
        if root and root in self._pending:
            return t("src.indexing")
        folder = os.path.basename(root) if root else ""
        for cn in conns:
            info = self.sources.diagnose(cn)
            if info is None:
                continue
            if info[0] == "class_missing":
                return t("src.class_missing", cls=info[1], folder=folder or "?", count=self.sources.file_count)
            return t("src.no_declaration", cls=info[1], name=info[2], file=info[3])
        return None

    def pick_source(self, n):
        """Show the source of the first connection of ``n`` that has one (keep the current file when it fits)."""
        conns = list(n.out) + list(n.inc)
        with_src = [c for c in conns if c.refs]
        if not with_src:
            message = self.why_no_source(conns) if conns else None
            if message:
                self.srcview.show_message(message)
            return
        cur = self.srcview.path
        for cn in with_src:
            for ref in cn.refs:
                if ref.path == cur:
                    self.srcview.set_current(ref.line)
                    return
        ref = with_src[0].refs[0]
        self.show_source(ref.path, ref.line)

    @staticmethod
    def element_for(conn):
        """The element in the view that a connection is about (the outlet's target, otherwise the sender)."""
        if conn.kind in ("outlet", "outletCollection") and conn.dest is not None:
            return conn.dest
        return conn.owner

    # ------------------------------------------------------------------ hover
    def describe(self, cn):
        text = "%s: %s %s → %s" % (cn.owner.title(), cn.type_name(), cn.detail(), cn.target())
        if cn.src:
            text += "   [%s:%d]" % (cn.src.name, cn.src.line)
        return text

    def clear_hover(self):
        if self._hover_key is None:
            return
        self._hover_key = None
        self.canvas.delete("hv")
        self.srcview.set_hover(())
        self.hover_label.config(text=t("src.hint"))

    def hover_conns(self, conns, node=None):
        """Highlight ``conns`` everywhere: elements and arrows in the view, lines in the open source file, status bar."""
        conns = list(conns)
        key = (tuple(id(c) for c in conns), id(node) if node is not None else None)
        if key == self._hover_key:
            return
        self._hover_key = key
        c = self.canvas
        c.delete("hv")

        def center(bx):
            return (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2

        shown = []
        for cn in conns:
            for n in (cn.owner, cn.dest):
                if n is not None and n in self.boxes and n not in shown:
                    shown.append(n)
        if node is not None and node in self.boxes and node not in shown:
            shown.append(node)
        for n in shown:
            c.create_rectangle(*self.boxes[n], outline=HOVER_COLOR, width=3, tags="hv")
        for cn in conns:
            if cn.dest is not None and cn.dest is not cn.owner and cn.owner in self.boxes and cn.dest in self.boxes:
                x0, y0 = center(self.boxes[cn.owner])
                x1, y1 = center(self.boxes[cn.dest])
                c.create_line(x0, y0, x1, y1, arrow="last", fill=ARROW_COLOR, width=2, dash=(5, 3), tags="hv")
        path = self.srcview.path
        self.srcview.set_hover({ref.line for cn in conns for ref in cn.refs if ref.path == path})
        lines = [self.describe(cn) for cn in conns[:MAX_STATUS_CONNECTIONS]]
        if len(conns) > MAX_STATUS_CONNECTIONS:
            lines.append("… (+%d)" % (len(conns) - MAX_STATUS_CONNECTIONS))
        self.hover_label.config(text="   |   ".join(lines) if lines else (node.title() if node else t("src.hint")))

    def hover_node(self, n):
        self.hover_conns(list(n.out) + list(n.inc), node=n)

    def conns_for_line(self, path, line):
        marks = self.sb.source_marks if self.sb is not None else {}
        return list(marks.get(path, {}).get(line, []))

    def on_src_hover(self, line):
        if line is None:
            self.clear_hover()
            return
        conns = self.conns_for_line(self.srcview.path, line)
        if conns:
            self.hover_conns(conns)
        else:
            self.clear_hover()

    def on_src_click(self, line):
        conns = self.conns_for_line(self.srcview.path, line)
        if conns:
            self.select(self.element_for(conns[0]))

    def node_at(self, ex, ey):
        x, y = self.canvas.canvasx(ex), self.canvas.canvasy(ey)
        hit = None
        for n, (x0, y0, x1, y1) in self.drawn:
            if x0 <= x <= x1 and y0 <= y <= y1:
                hit = n
        return hit

    def on_canvas_motion(self, ev):
        n = self.node_at(ev.x, ev.y)
        if n is None:
            self.clear_hover()
        else:
            self.hover_node(n)

    def on_conn_motion(self, ev):
        tr = ev.widget
        cn = tr._conns.get(tr.identify_row(ev.y))
        if cn is None:
            self.clear_hover()
        else:
            self.hover_conns([cn])

    # ------------------------------------------------------------------ selection
    def select(self, n, from_tree=False):
        if n.scene is not self.scene:
            self.scene = n.scene
            self.selected = n
            self.render()
        elif is_menu_node(n) and n is not self.selected:
            self.selected = n
            self.render()              # the menu that contains the item is shown open
        self.selected = n
        self.highlight(n)
        self.show_info(n)
        self.pick_source(n)
        if not from_tree and n.iid:
            self._busy = True
            try:
                self.tree.selection_set(n.iid)
                self.tree.see(n.iid)
            finally:
                self._busy = False

    def show_info(self, n):
        e = n.el
        w = self.info
        w.configure(state="normal")
        w.delete("1.0", "end")
        w.insert("end", n.title() + "\n", "h")

        def kv(k, v):
            w.insert("end", k + "  ", "k")
            w.insert("end", str(v) + "\n")

        kv("tag", "<%s>   id=%s" % (e.tag, n.id))
        if n.frame:
            note = "   " + t("info.frame_flipped") if self.sb.is_mac else ""
            kv(t("info.frame"), "x=%g  y=%g  w=%g  h=%g%s" % (n.frame + (note,)))
        img = n.image_name()
        if img:
            p = self.images.path(img)
            w.insert("end", t("info.image") + "  ", "k")
            w.insert("end", "%s  →  %s\n" % (img, p if p else t("info.image_missing")), "img_ok" if p else "img_no")
        attrs = ["%s=%s" % (k, v) for k, v in e.attrib.items() if k != "id"]
        cell = n.cell()
        if cell is not None:
            attrs += ["cell.%s=%s" % (k, v) for k, v in cell.attrib.items() if k != "id"]
        if attrs:
            w.insert("end", "\n" + t("info.attributes") + "  ", "k")
            w.insert("end", ", ".join(attrs) + "\n")
        w.insert("end", "\n" + t("info.counts", out=len(n.out), inc=len(n.inc)), "k")
        w.configure(state="disabled")
        rows = []
        for cn in n.out:
            rows.append(((t("dir.out"), cn.type_name(), cn.detail(), cn.target()) + self.src_cells(cn), cn.dest, "out", cn))
        for cn in n.inc:
            det = cn.detail()
            if cn.kind == "action":
                det = ("%s  %s" % (det, cn.el.get("selector"))).strip()
            rows.append(((t("dir.in"), cn.type_name(), det, t("dir.from") + cn.owner.title()) + self.src_cells(cn),
                         cn.owner, "in", cn))
        self.fill_conn_tree(self.conn_tree, rows)

    def on_tree_select(self, _ev):
        if self._busy:
            return
        sel = self.tree.selection()
        if not sel:
            return
        node = self.iid2node.get(sel[0])
        if node is not None and node is not self.selected:      # late events about our own selection_set are ignored
            self.select(node, from_tree=True)

    def on_click(self, ev):
        hit = self.node_at(ev.x, ev.y)
        if hit:
            self.select(hit)

    def on_conn_select(self, ev):
        tr = ev.widget
        sel = tr.selection()
        cn = tr._conns.get(sel[0]) if sel else None
        if cn is not None and cn.src:
            self.show_source(cn.src.path, cn.src.line)

    def on_conn_dbl(self, ev):
        tr = ev.widget
        n = tr._targets.get(tr.focus())
        if n is not None:
            self.select(n)

    # ------------------------------------------------------------------ settings
    def save_settings(self):
        try:
            cfg.save(self.settings, self.settings_path)
        except OSError:
            pass  # a read-only config directory must not break the viewer

    def apply_settings(self, new):
        """Apply settings coming from the dialog: redraw the scene and persist them."""
        old_language = self.settings.language
        self.settings = new.validated()
        self.zoom = self.settings.zoom
        self.showconn.set(self.settings.show_connections)
        self.save_settings()
        if self.settings.language != old_language:
            set_language(self.settings.language)
            self.rebuild()
        else:
            self.zlabel.config(text="%d%%" % round(self.zoom * 100))
            self.render()

    def open_settings(self):
        if self._dialog is None:
            self._dialog = SettingsDialog(self)

    def rebuild(self):
        """Rebuild the whole window (used after the language changed); tabs, project and selection are kept."""
        keep = [self._dialog.win] if self._dialog is not None else []
        for w in list(self.root.winfo_children()):
            if w not in keep:
                w.destroy()
        self._build_ui()
        for d in self.docs:
            self.tabs.add(d.path, d.title)
        self.fill_project_tree()
        if self.doc is None:
            self.show_empty()
            return
        self.tabs.activate(self.doc.path)
        self.root.title("%s — %s" % (t("app.title"), self.doc.title))
        self.fill_tree()
        self.update_status()
        self.render()
        if self.selected is not None:
            self.show_info(self.selected)
            if self.selected.iid:
                self.tree.selection_set(self.selected.iid)
        self._sync_project_selection()

    def _update_theme_label(self):
        th = get_theme(self.settings.theme)
        mode = t("mode.dark") if self.settings.dark else t("mode.light")
        self.theme_label.config(text=t("toolbar.theme_status", theme=th.name, mode=mode))


class SettingsDialog:
    """Appearance settings: look (Tiger ... Tahoe), mode, accent color, window frame and language."""

    def __init__(self, app):
        self.app = app
        st = app.settings
        self.chrome_choices = [(t("chrome.auto"), None), (t("chrome.always"), True), (t("chrome.never"), False)]
        self.accent_names = {t("accent." + code): code for code in ACCENTS}
        self.language_choices = [("auto", t("lang.auto"))] + list(LANGUAGES.items())
        self.win = tk.Toplevel(app.root)
        self.win.title(t("settings.title"))
        self.win.transient(app.root)
        self.win.resizable(False, False)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.var_theme = tk.StringVar(value=st.theme)
        self.var_dark = tk.StringVar(value=st.appearance)
        self.var_accent = tk.StringVar(value=t("accent." + st.accent))
        self.var_chrome = tk.StringVar(value=self._chrome_label(st.chrome))
        self.var_lang = tk.StringVar(value=self._language_label(st.language))
        self.var_conn = tk.BooleanVar(value=st.show_connections)
        self.desc = None
        self._build()
        self._show_desc()

    def _chrome_label(self, value):
        return next(lbl for lbl, v in self.chrome_choices if v == value)

    def _language_label(self, code):
        return next((lbl for c, lbl in self.language_choices if c == code), t("lang.auto"))

    def _build(self):
        body = ttk.Frame(self.win, padding=14)
        body.pack(fill="both", expand=True)

        ttk.Label(body, text=t("settings.look"), font=self.app.f_bold).grid(row=0, column=0, sticky="w")
        themes = ttk.Frame(body)
        themes.grid(row=1, column=0, sticky="w", pady=(6, 10))
        for th in THEMES:
            ttk.Radiobutton(themes, text=t("theme.line", name=th.name, os=th.os), value=th.id,
                            variable=self.var_theme, command=self.changed).pack(anchor="w", pady=1)
        self.desc = ttk.Label(body, wraplength=440, justify="left")
        self.desc.grid(row=2, column=0, sticky="w", pady=(0, 12))

        ttk.Label(body, text=t("settings.mode"), font=self.app.f_bold).grid(row=3, column=0, sticky="w")
        modes = ttk.Frame(body)
        modes.grid(row=4, column=0, sticky="w", pady=(4, 10))
        ttk.Radiobutton(modes, text=t("mode.light"), value="light", variable=self.var_dark,
                        command=self.changed).pack(side="left")
        ttk.Radiobutton(modes, text=t("mode.dark"), value="dark", variable=self.var_dark,
                        command=self.changed).pack(side="left", padx=12)

        opts = ttk.Frame(body)
        opts.grid(row=5, column=0, sticky="w")
        rows = (
            (t("settings.accent"), self.var_accent, list(self.accent_names)),
            (t("settings.chrome"), self.var_chrome, [lbl for lbl, _ in self.chrome_choices]),
            (t("settings.language"), self.var_lang, [lbl for _, lbl in self.language_choices]),
        )
        for i, (label, var, values) in enumerate(rows):
            ttk.Label(opts, text=label).grid(row=i, column=0, sticky="w", pady=3)
            box = ttk.Combobox(opts, state="readonly", width=20, textvariable=var, values=values)
            box.grid(row=i, column=1, padx=8)
            box.bind("<<ComboboxSelected>>", lambda e: self.changed())
        ttk.Checkbutton(body, text=t("settings.show_conn"), variable=self.var_conn,
                        command=self.changed).grid(row=6, column=0, sticky="w", pady=(10, 0))

        btns = ttk.Frame(body)
        btns.grid(row=7, column=0, sticky="e", pady=(14, 0))
        ttk.Button(btns, text=t("settings.reset"), command=self.reset).pack(side="left", padx=6)
        ttk.Button(btns, text=t("settings.close"), command=self.close).pack(side="left")

    def collect(self):
        """Read the widgets into a Settings object (labels and raw codes are both accepted)."""
        chrome = dict(self.chrome_choices).get(self.var_chrome.get())
        accent = self.accent_names.get(self.var_accent.get(), self.var_accent.get())
        lang = {lbl: code for code, lbl in self.language_choices}.get(self.var_lang.get(), self.var_lang.get())
        return Settings(theme=self.var_theme.get(), appearance=self.var_dark.get(), accent=accent, chrome=chrome,
                        zoom=self.app.settings.zoom, show_connections=bool(self.var_conn.get()), language=lang)

    def changed(self):
        self._show_desc()
        language_before = self.app.settings.language
        self.app.apply_settings(self.collect())
        if self.app.settings.language != language_before:
            # labels are translated when the dialog is built: reopen it in the new language
            self.close()
            self.app.open_settings()

    def _show_desc(self):
        self.desc.config(text=t("theme.%s.desc" % get_theme(self.var_theme.get()).id))

    def reset(self):
        d = Settings(zoom=self.app.settings.zoom)
        self.var_theme.set(d.theme)
        self.var_dark.set(d.appearance)
        self.var_accent.set(t("accent." + d.accent))
        self.var_chrome.set(self._chrome_label(d.chrome))
        self.var_lang.set(self._language_label(d.language))
        self.var_conn.set(d.show_connections)
        self.changed()

    def close(self):
        self.app._dialog = None
        self.win.destroy()
