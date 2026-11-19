"""GUI tests without a display: tkinter is replaced by mocks, the real application logic runs on top of them."""
import importlib
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from storyboard_viewer import i18n
from storyboard_viewer.i18n import t
from support import MAC, PROJECT, english, needs_pil

XIB = os.path.join(os.path.dirname(MAC), "PreferencesWindow.xib")
SWIFT = os.path.join(PROJECT, "MacApp", "MainViewController.swift")
HOVER_RECT = dict(outline="#ffcc00", width=3, tags="hv")


class FakeVar:
    def __init__(self, value=None):
        self.v = value

    def get(self):
        return self.v

    def set(self, v):
        self.v = v


def fresh(*_a, **_k):
    return mock.MagicMock()


def fake_tk():
    m = mock.MagicMock()
    for name in ("Canvas", "Text", "Frame", "PhotoImage", "PanedWindow", "Toplevel"):
        setattr(m, name, mock.MagicMock(side_effect=fresh))
    for name in ("Treeview", "Label", "Notebook", "Button", "Checkbutton", "Combobox", "Radiobutton", "Scrollbar"):
        setattr(m.ttk, name, mock.MagicMock(side_effect=fresh))
    m.BooleanVar = m.StringVar = m.DoubleVar = FakeVar
    m.TclError = Exception
    m.font.families.return_value = ["DejaVu Sans"]
    return m


def line_of(path, needle):
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f.read().splitlines(), 1):
            if needle in line:
                return i
    raise AssertionError(needle)


def label_text(widget):
    return widget.config.call_args.kwargs["text"]


@needs_pil
class GuiBase(unittest.TestCase):
    def setUp(self):
        english(self)
        env = mock.patch.dict(os.environ, {"LANG": "en_US.UTF-8", "LC_ALL": "en_US.UTF-8", "LANGUAGE": "", "LC_MESSAGES": ""})
        env.start()
        self.addCleanup(env.stop)
        tkm = fake_tk()
        mods = {"tkinter": tkm, "tkinter.ttk": tkm.ttk, "tkinter.filedialog": tkm.filedialog,
                "tkinter.messagebox": tkm.messagebox, "tkinter.font": tkm.font}
        patcher = mock.patch.dict(sys.modules, mods)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("storyboard_viewer.gui", "storyboard_viewer.sourceview"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        self.gui = importlib.import_module("storyboard_viewer.gui")
        self.tk = tkm
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.spath = os.path.join(tmp.name, "settings.json")
        self.app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        self.app.canvas.canvasx = lambda v: v
        self.app.canvas.canvasy = lambda v: v

    @property
    def cfg(self):
        return self.gui.cfg

    def conn_row(self, tree, detail):
        return next(i for i, row in enumerate(tree._rows) if detail in row)


class GuiSmokeTests(GuiBase):
    def test_open_populates_tree_and_renders(self):
        app = self.app
        self.assertEqual(len(app.sb.scenes), 4)
        self.assertEqual(len(app.iid2node), len(app.sb.nodes))
        self.assertIsNotNone(app.photo)
        self.assertTrue(app.drawn)
        self.assertEqual(app.settings.theme, "bigsur")
        self.assertTrue(app.settings.resolved_chrome(app.sb.is_mac))

    def test_select_shows_connections(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        targets = list(app.conn_tree._targets.values())
        self.assertIn(app.sb.nodes["VC1"], targets)
        self.assertIn(app.sb.nodes["VC2"], targets)

    def test_select_in_other_scene_switches_scene(self):
        app = self.app
        app.select(app.sb.nodes["VC2"])
        self.assertIs(app.scene, app.sb.scenes[2])

    def test_zoom_and_dark_rerender(self):
        app = self.app
        before = app.photo
        app.settings.appearance = "dark"
        app.set_zoom(1.5)
        self.assertIsNot(app.photo, before)
        self.assertAlmostEqual(app.zoom, 1.5)
        self.assertAlmostEqual(self.cfg.load(self.spath).zoom, 1.5)


class SourceColumnsTests(GuiBase):
    def test_all_scene_connections_have_file_and_line_columns(self):
        app = self.app
        app.select(app.sb.nodes["VC1"])                     # scene 1
        tree = app.scene_tree
        self.assertEqual(len(tree._rows[0]), 6)
        row = tree._rows[self.conn_row(tree, "loginField")]
        self.assertEqual(row[4:], ("MainViewController.swift", str(line_of(SWIFT, "@IBOutlet weak var loginField"))))
        row = tree._rows[self.conn_row(tree, "identifier=toHome")]
        self.assertEqual(row[4:], ("MainViewController.swift", str(line_of(SWIFT, '"toHome"'))))
        # a connection that has no source file shows empty cells
        row = tree._rows[self.conn_row(tree, "dataSource")]
        self.assertEqual(row[4:], ("", ""))

    def test_element_tab_has_file_and_line_for_outgoing_and_incoming(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        out = app.conn_tree._rows[0]
        self.assertEqual(out[0], t("dir.out"))
        self.assertEqual(out[4:], ("MainViewController.swift", str(line_of(SWIFT, "func loginTapped"))))
        app.select(app.sb.nodes["T4"])                      # incoming outlet from the controller
        incoming = [r for r in app.conn_tree._rows if r[0] == t("dir.in")]
        self.assertEqual(incoming[0][4:], ("MainViewController.swift", str(line_of(SWIFT, "loginField"))))

    def test_columns_are_translated(self):
        app = self.app
        heads = [c.kwargs["text"] for c in app.scene_tree.heading.call_args_list]
        self.assertEqual(heads[-2:], [t("col.file"), t("col.line")])


class SourceViewerTests(GuiBase):
    def test_selecting_an_element_opens_its_source(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        self.assertEqual(app.srcview.path, SWIFT)
        self.assertIn("MainViewController.swift", label_text(app.srcview.header))
        self.assertIn("line %d" % line_of(SWIFT, "func loginTapped"), label_text(app.srcview.header))

    def test_lines_with_connections_are_underlined(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        expected = {line_of(SWIFT, n) for n in ("loginField", "loginButton", "func loginTapped", '"toHome"',
                                                "func rememberToggled", "func languageChanged")}
        self.assertEqual(app.srcview.marked, expected)
        calls = app.srcview.text.tag_add.call_args_list
        for ln in expected:
            self.assertIn(mock.call("mark", "%d.0" % ln, "%d.end" % ln), calls)

    def test_source_text_and_gutter(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        with open(SWIFT, encoding="utf-8") as f:
            lines = f.read().splitlines()
        app.srcview.text.insert.assert_any_call("1.0", "\n".join(lines))
        app.srcview.gutter.insert.assert_any_call("1.0", "\n".join(str(i) for i in range(1, len(lines) + 1)))

    def test_clicking_a_connection_row_shows_its_line(self):
        app = self.app
        app.select(app.sb.nodes["VC1"])
        tree = app.scene_tree
        idx = self.conn_row(tree, "loginButton")
        tree.selection = lambda: ["r%d" % idx]
        app.on_conn_select(SimpleNamespace(widget=tree))
        self.assertIn("line %d" % line_of(SWIFT, "loginButton"), label_text(app.srcview.header))

    def test_element_without_source_keeps_the_current_file(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        app.select(app.sb.nodes["IV1"])                     # no connections at all
        self.assertEqual(app.srcview.path, SWIFT)

    def test_unreadable_file_shows_a_message(self):
        app = self.app
        app.sources.lines = lambda path: None
        app.show_source(SWIFT, 3)
        self.assertIsNone(app.srcview.path)
        app.srcview.text.insert.assert_called_with("1.0", t("src.missing", path=SWIFT))

    def test_project_folder_can_be_changed(self):
        app = self.app
        with tempfile.TemporaryDirectory() as empty:
            self.gui.filedialog.askdirectory.return_value = empty
            app.ask_project()
            self.assertEqual(app.project, empty)
            self.assertEqual(app.sources.file_count, 0)
            self.assertEqual(app.sb.nodes["B1"].out[0].refs, [])
        self.gui.filedialog.askdirectory.return_value = PROJECT
        app.ask_project()
        self.assertTrue(app.sb.nodes["B1"].out[0].refs)
        self.assertIn(os.path.basename(PROJECT), label_text(app.status))

    def test_objective_c_source_of_a_xib(self):
        app = self.app
        app.open(XIB)
        app.srcview.show_message("")                         # forget the file opened for the first selection
        app.select(app.sb.nodes["CB2"])
        self.assertTrue(app.srcview.path.endswith("PreferencesController.m"))     # the implementation wins
        self.assertEqual(len(app.sb.nodes["CB2"].out[0].refs), 2)                 # ... but the header is kept
        self.assertEqual(app.display_path(app.srcview.path), "PreferencesController.m")   # relative to the project root

    def test_clicking_a_source_line_selects_the_element(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        app.on_src_click(line_of(SWIFT, "@IBOutlet weak var loginField"))
        self.assertIs(app.selected, app.sb.nodes["T4"])      # the outlet points at the text field
        app.on_src_click(line_of(SWIFT, "func loginTapped"))
        self.assertIs(app.selected, app.sb.nodes["B1"])      # the action comes from the button


class HoverTests(GuiBase):
    def setUp(self):
        super().setUp()
        self.app.select(self.app.sb.nodes["B1"])             # opens MainViewController.swift
        self.app.canvas.create_rectangle.reset_mock()
        self.app.srcview.text.tag_add.reset_mock()

    def test_hovering_a_source_line_highlights_the_element_and_the_connection(self):
        app = self.app
        line = line_of(SWIFT, "@IBOutlet weak var loginField")
        app.on_src_hover(line)
        box = app.boxes[app.sb.nodes["T4"]]
        app.canvas.create_rectangle.assert_any_call(*box, **HOVER_RECT)
        app.srcview.text.tag_add.assert_any_call("hover", "%d.0" % line, "%d.end+1c" % line)
        text = label_text(app.hover_label)
        self.assertIn("outlet loginField", text)
        self.assertIn("MainViewController.swift:%d" % line, text)

    def test_hovering_an_action_line_highlights_the_button(self):
        app = self.app
        app.on_src_hover(line_of(SWIFT, "func loginTapped"))
        app.canvas.create_rectangle.assert_any_call(*app.boxes[app.sb.nodes["B1"]], **HOVER_RECT)
        self.assertIn("loginTapped:", label_text(app.hover_label))

    def test_hovering_an_element_highlights_all_its_source_lines(self):
        app = self.app
        app.hover_node(app.sb.nodes["B1"])
        tagged = {c.args[1] for c in app.srcview.text.tag_add.call_args_list if c.args[0] == "hover"}
        # the action, the segue and the outlet that points at the button
        self.assertEqual(tagged, {"%d.0" % line_of(SWIFT, "func loginTapped"), "%d.0" % line_of(SWIFT, '"toHome"'),
                                  "%d.0" % line_of(SWIFT, "@IBOutlet weak var loginButton")})
        text = label_text(app.hover_label)
        self.assertIn("loginTapped:", text)
        self.assertIn("identifier=toHome", text)
        self.assertIn("outlet loginButton", text)

    def test_moving_the_mouse_over_the_view(self):
        app = self.app
        x0, y0, x1, y1 = app.boxes[app.sb.nodes["B1"]]
        app.on_canvas_motion(SimpleNamespace(x=(x0 + x1) / 2, y=(y0 + y1) / 2))
        self.assertIn("loginTapped:", label_text(app.hover_label))
        app.on_canvas_motion(SimpleNamespace(x=-50, y=-50))
        self.assertEqual(label_text(app.hover_label), t("src.hint"))

    def test_hovering_a_table_row(self):
        app = self.app
        tree = app.conn_tree
        tree.identify_row = lambda y: "r0"
        app.on_conn_motion(SimpleNamespace(widget=tree, y=4))
        self.assertIn("loginTapped:", label_text(app.hover_label))
        tree.identify_row = lambda y: ""
        app.on_conn_motion(SimpleNamespace(widget=tree, y=4))
        self.assertEqual(label_text(app.hover_label), t("src.hint"))

    def test_arrow_is_drawn_between_two_elements_of_the_view(self):
        app = self.app
        conn = next(c for c in app.sb.nodes["T4"].out if c.kind == "outlet")      # text field -> controller (no box)
        self.assertNotIn(conn.dest, app.boxes)
        # a synthetic connection between two drawn elements
        from storyboard_viewer.model import Conn
        fake = Conn(app.sb.nodes["B1"], conn.el)
        fake.dest = app.sb.nodes["T4"]
        app.hover_conns([fake])
        self.assertTrue(app.canvas.create_line.called)
        self.assertEqual(app.canvas.create_line.call_args.kwargs["tags"], "hv")

    def test_hover_state_is_cleared(self):
        app = self.app
        app.hover_node(app.sb.nodes["B1"])
        app.canvas.delete.reset_mock()
        app.clear_hover()
        app.canvas.delete.assert_called_with("hv")
        self.assertIsNone(app._hover_key)
        app.clear_hover()                                    # a second call is a no-op
        self.assertEqual(app.canvas.delete.call_count, 1)

    def test_same_hover_is_not_redrawn(self):
        app = self.app
        app.hover_node(app.sb.nodes["B1"])
        count = app.canvas.create_rectangle.call_count
        app.hover_node(app.sb.nodes["B1"])
        self.assertEqual(app.canvas.create_rectangle.call_count, count)

    def test_line_without_connections_clears_the_hover(self):
        app = self.app
        app.hover_node(app.sb.nodes["B1"])
        app.on_src_hover(None)
        self.assertEqual(label_text(app.hover_label), t("src.hint"))
        app.on_src_hover(1)                                  # `import Cocoa`
        self.assertEqual(label_text(app.hover_label), t("src.hint"))

    def test_long_status_is_truncated(self):
        app = self.app
        conns = list(app.sb.nodes["VC1"].out) * 2
        app.hover_conns(conns)
        self.assertIn("(+%d)" % (len(conns) - 3), label_text(app.hover_label))


class MenuBarGuiTests(GuiBase):
    def item(self, title):
        return next(n for n in self.app.sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == title)

    def titles(self):
        return [n.el.get("title") for n in self.app.boxes if n.tag == "menuItem"]

    def test_menu_scene_is_drawn_instead_of_the_empty_message(self):
        app = self.app
        app.canvas.create_text.reset_mock()
        app.select(self.item("File"))
        self.assertIs(app.scene, app.sb.scenes[3])
        self.assertFalse(app.canvas.create_text.called)
        self.assertIn("Save…", self.titles())

    def test_selecting_an_item_opens_its_menu(self):
        app = self.app
        app.select(self.item("My App"))
        self.assertIn("Quit My App", self.titles())
        before = app.photo
        app.select(self.item("Edit"))
        self.assertIn("Paste", self.titles())
        self.assertNotIn("Quit My App", self.titles())
        self.assertIsNot(app.photo, before)

    def test_selecting_a_nested_item_opens_the_cascade(self):
        app = self.app
        app.select(self.item("SVG"))
        for expected in ("Export As", "More Formats", "SVG", "WebP"):
            self.assertIn(expected, self.titles())

    def test_clicking_a_title_in_the_view_opens_the_menu(self):
        app = self.app
        app.select(self.item("My App"))
        x0, y0, x1, y1 = app.boxes[self.item("Window")]
        app.on_click(SimpleNamespace(x=(x0 + x1) / 2, y=(y0 + y1) / 2))
        self.assertIs(app.selected, self.item("Window"))
        self.assertIn("Minimize", self.titles())

    def test_menu_item_action_shows_its_source_line(self):
        app = self.app
        app.select(self.item("Preferences…"))
        delegate = os.path.join(PROJECT, "MacApp", "AppDelegate.swift")
        self.assertEqual(app.srcview.path, delegate)
        self.assertIn("line %d" % line_of(delegate, "func showPreferences"), label_text(app.srcview.header))

    def test_hovering_a_menu_item_describes_its_connection(self):
        app = self.app
        app.select(self.item("My App"))
        app.hover_node(self.item("Quit My App"))
        self.assertIn("terminate:", label_text(app.hover_label))
        app.hover_node(self.item("Preferences…"))
        self.assertIn("AppDelegate.swift", label_text(app.hover_label))

    def test_hover_in_the_source_highlights_the_menu_item(self):
        app = self.app
        app.select(self.item("Preferences…"))
        app.canvas.create_rectangle.reset_mock()
        delegate = os.path.join(PROJECT, "MacApp", "AppDelegate.swift")
        app.on_src_hover(line_of(delegate, "func showPreferences"))
        app.canvas.create_rectangle.assert_any_call(*app.boxes[self.item("Preferences…")], **HOVER_RECT)

    def test_selecting_a_view_does_not_redraw_the_menu_scene(self):
        app = self.app
        app.select(self.item("File"))
        photo = app.photo
        app.select(app.sb.nodes["hnw-xV-0zn"])                   # the Application object (not a menu node)
        self.assertIs(app.photo, photo)

    def test_menu_items_appear_in_the_scene_tree(self):
        app = self.app
        texts = [c.kwargs["text"] for c in app.tree.insert.call_args_list]
        self.assertTrue(any('menuItem "Quit My App" [Cmd+Q]' in t_ for t_ in texts))
        self.assertTrue(any("(separator)" in t_ for t_ in texts))


class PlatformShortcutTests(GuiBase):
    @staticmethod
    def bound(widget):
        return [c.args[0] for c in widget.bind.call_args_list]

    def test_control_shortcuts_on_windows_and_linux(self):
        for seq in ("<Control-o>", "<Control-comma>", "<Control-plus>", "<Control-equal>", "<Control-minus>"):
            self.assertIn(seq, self.bound(self.app.root), seq)
        self.assertIn("<Control-MouseWheel>", self.bound(self.app.canvas))
        self.assertIn("<Control-Button-4>", self.bound(self.app.canvas))        # X11 wheel

    def test_command_shortcuts_on_macos(self):
        with mock.patch.object(self.gui.osutil, "modifier_key", return_value="Command"):
            app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        for seq in ("<Command-o>", "<Command-comma>", "<Command-plus>", "<Command-minus>"):
            self.assertIn(seq, self.bound(app.root), seq)
        self.assertIn("<Command-MouseWheel>", self.bound(app.canvas))
        self.assertNotIn("<Control-o>", self.bound(app.root))

    def test_modifier_wheel_zooms(self):
        handler = next(c.args[1] for c in self.app.canvas.bind.call_args_list if c.args[0] == "<Control-MouseWheel>")
        before = self.app.zoom
        handler(SimpleNamespace(delta=120))
        self.assertGreater(self.app.zoom, before)
        handler(SimpleNamespace(delta=-120))
        handler(SimpleNamespace(delta=-120))
        self.assertLess(self.app.zoom, before)

    def test_platform_fonts_are_preferred_for_the_window(self):
        self.tk.font.families.return_value = ["Segoe UI", "Arial"]
        app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        self.assertEqual(app.fam, "Segoe UI")


class SourceViewWidgetTests(GuiBase):
    def make(self):
        self.hovered, self.clicked = [], []
        view = self.gui.SourceView(mock.MagicMock(), on_hover=self.hovered.append, on_click=self.clicked.append)
        view.show("/p/A.swift", "A.swift", ["a", "b", "c"], {2}, current=2)
        return view

    def test_show(self):
        view = self.make()
        self.assertEqual((view.path, view.marked), ("/p/A.swift", {2}))
        view.text.insert.assert_any_call("1.0", "a\nb\nc")
        view.gutter.insert.assert_any_call("1.0", "1\n2\n3")
        view.text.tag_add.assert_any_call("mark", "2.0", "2.end")
        view.text.see.assert_called_with("2.0")
        self.assertEqual(label_text(view.header), "A.swift  ·  line 2")

    def test_hover_only_reports_marked_lines(self):
        view = self.make()
        view.text.index.return_value = "2.5"
        view._motion(SimpleNamespace(x=1, y=1))
        view.text.index.return_value = "3.0"
        view._motion(SimpleNamespace(x=1, y=1))
        view._hover(None)
        self.assertEqual(self.hovered, [2, None, None])

    def test_click_only_on_marked_lines(self):
        view = self.make()
        view.text.index.return_value = "3.1"
        view._click(SimpleNamespace(x=1, y=1))
        view.text.index.return_value = "2.0"
        view._click(SimpleNamespace(x=1, y=1))
        self.assertEqual(self.clicked, [2])

    def test_set_hover_and_current(self):
        view = self.make()
        view.set_hover({1, 2})
        view.text.tag_add.assert_any_call("hover", "1.0", "1.end+1c")
        view.set_hover(())
        view.text.tag_remove.assert_called_with("hover", "1.0", "end")
        view.set_current(3)
        view.text.tag_add.assert_any_call("cur", "3.0", "3.end+1c")

    def test_message_resets_the_view(self):
        view = self.make()
        view.show_message("nothing here")
        self.assertIsNone(view.path)
        self.assertEqual(view.marked, set())
        view.text.insert.assert_called_with("1.0", "nothing here")
        view.text.index.return_value = "2.0"
        view._motion(SimpleNamespace(x=1, y=1))                 # no file shown: no hover events
        self.assertEqual(self.hovered[-1:], [None])

    def test_line_at_handles_errors(self):
        view = self.make()
        view.text.index.return_value = "garbage"
        self.assertIsNone(view.line_at(SimpleNamespace(x=0, y=0)))


class GuiSettingsTests(GuiBase):
    def test_xib_can_be_opened(self):
        self.app.open(XIB)
        self.assertEqual(self.app.sb.kind, "xib")
        self.assertTrue(self.app.drawn)

    def test_settings_dialog_changes_theme_and_persists(self):
        app = self.app
        before = app.photo
        dlg = self.gui.SettingsDialog(app)
        dlg.var_theme.set("tiger")
        dlg.var_dark.set("dark")
        dlg.var_accent.set(t("accent.purple"))
        dlg.var_chrome.set(t("chrome.never"))
        dlg.changed()
        s = app.settings
        self.assertEqual((s.theme, s.appearance, s.accent, s.chrome), ("tiger", "dark", "purple", False))
        self.assertIsNot(app.photo, before)
        loaded = self.cfg.load(self.spath)
        self.assertEqual((loaded.theme, loaded.appearance, loaded.accent, loaded.chrome), ("tiger", "dark", "purple", False))
        app.theme_label = mock.MagicMock()
        app._update_theme_label()
        self.assertEqual(label_text(app.theme_label), "Aqua – Mac OS X Tiger · Dark")

    def test_raw_accent_codes_are_accepted_too(self):
        dlg = self.gui.SettingsDialog(self.app)
        dlg.var_accent.set("green")
        self.assertEqual(dlg.collect().accent, "green")

    def test_dialog_offers_exactly_the_remaining_themes(self):
        ids = [t_.id for t_ in self.gui.THEMES]
        self.assertEqual(ids, ["tiger", "leopard", "lion", "yosemite", "bigsur", "tahoe"])
        dlg = self.gui.SettingsDialog(self.app)
        for tid in ids:
            dlg.var_theme.set(tid)
            dlg.changed()
            self.assertEqual(self.app.settings.theme, tid)
            self.assertTrue(self.app.drawn)

    def test_theme_descriptions_are_shown_translated(self):
        dlg = self.gui.SettingsDialog(self.app)
        dlg.var_theme.set("tahoe")
        dlg._show_desc()
        self.assertIn("Liquid Glass", label_text(dlg.desc))

    def test_reset_restores_defaults_but_keeps_zoom(self):
        app = self.app
        dlg = self.gui.SettingsDialog(app)
        app.set_zoom(2.0)
        dlg.var_theme.set("tahoe")
        dlg.changed()
        dlg.reset()
        self.assertEqual((app.settings.theme, app.settings.appearance), ("bigsur", "light"))
        self.assertAlmostEqual(app.settings.zoom, 2.0)

    def test_saved_settings_are_loaded_on_start(self):
        self.cfg.save(self.cfg.Settings(theme="lion", appearance="dark", language="en"), self.spath)
        app2 = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        self.assertEqual((app2.settings.theme, app2.settings.dark), ("lion", True))

    def test_dialog_is_opened_only_once(self):
        app = self.app
        app.open_settings()
        first = app._dialog
        app.open_settings()
        self.assertIs(app._dialog, first)
        first.close()
        self.assertIsNone(app._dialog)


class GuiLanguageTests(GuiBase):
    def button_texts(self):
        return [c.kwargs.get("text") for c in self.gui.ttk.Button.call_args_list]

    def test_changing_the_language_rebuilds_the_window(self):
        app = self.app
        self.assertIn("Open…", self.button_texts())
        app.apply_settings(self.cfg.Settings(language="pl"))
        self.assertEqual(i18n.current_language(), "pl")
        self.assertIn("Otwórz…", self.button_texts())
        self.assertTrue(app.tree.insert.call_args_list[0].kwargs["text"].startswith("Scena:"))
        self.assertEqual(self.cfg.load(self.spath).language, "pl")
        self.assertTrue(app.drawn)                          # the scene was drawn again

    def test_language_survives_a_restart(self):
        self.app.apply_settings(self.cfg.Settings(language="de"))
        app2 = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath)
        self.assertEqual(i18n.current_language(), "de")
        self.assertIn("Öffnen…", [c.kwargs.get("text") for c in self.gui.ttk.Button.call_args_list])
        texts = [c.kwargs.get("text") for c in self.gui.ttk.Label.call_args_list]
        self.assertIn(t("src.hint"), texts)                  # the hint is shown in German
        self.assertIsNotNone(app2.sb)

    def test_dialog_is_reopened_in_the_new_language(self):
        app = self.app
        dlg = self.gui.SettingsDialog(app)
        app._dialog = dlg
        dlg.var_lang.set("Polski")
        dlg.changed()
        self.assertEqual(app.settings.language, "pl")
        self.assertIsNotNone(app._dialog)
        self.assertIsNot(app._dialog, dlg)                  # a fresh dialog built with Polish labels
        self.assertEqual(app._dialog.var_lang.get(), "Polski")

    def test_every_language_renders_the_whole_ui(self):
        for code in i18n.LANGUAGES:
            with self.subTest(language=code):
                self.app.apply_settings(self.cfg.Settings(language=code))
                self.assertEqual(i18n.current_language(), code)
                self.app.select(self.app.sb.nodes["B1"])
                self.assertIn(t("dir.out"), self.app.conn_tree._rows[0])

    def test_reset_returns_to_automatic_language(self):
        dlg = self.gui.SettingsDialog(self.app)
        self.app._dialog = dlg
        dlg.var_lang.set("Deutsch")
        dlg.changed()
        self.app._dialog.reset()
        self.assertEqual(self.app.settings.language, "auto")
        self.assertEqual(i18n.current_language(), "en")     # the patched environment says English


if __name__ == "__main__":
    unittest.main()
