"""GUI tests without a display: tkinter is replaced by mocks, the real application logic runs on top of them."""
import importlib
import os
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from storyboard_viewer import i18n
from storyboard_viewer.i18n import t
from support import MAC, PROJECT, ROOT, english, needs_pil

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
    for name in ("Canvas", "Text", "Frame", "Label", "PhotoImage", "PanedWindow", "Toplevel"):
        setattr(m, name, mock.MagicMock(side_effect=fresh))
    for name in ("Treeview", "Label", "Notebook", "Button", "Checkbutton", "Combobox", "Radiobutton", "Scrollbar"):
        setattr(m.ttk, name, mock.MagicMock(side_effect=fresh))
    m.ttk.Entry = mock.MagicMock(side_effect=lambda *a, **k: mock.MagicMock(**{"get.return_value": ""}))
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
        for name in ("storyboard_viewer.gui", "storyboard_viewer.sourceview", "storyboard_viewer.tabbar"):
            sys.modules.pop(name, None)
            self.addCleanup(sys.modules.pop, name, None)
        self.gui = importlib.import_module("storyboard_viewer.gui")
        self.tk = tkm
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.spath = os.path.join(tmp.name, "settings.json")
        self.app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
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


PROJECT_FILES = ["Main.storyboard", "MainMenu.xib", "PreferencesWindow.xib"]


def inserted(tree):
    """Texts of the rows inserted into a (mock) Treeview, in order."""
    return [c.kwargs["text"] for c in tree.insert.call_args_list]


class DocumentTabsTests(GuiBase):
    def setUp(self):
        super().setUp()
        self.mac = os.path.abspath(MAC)
        self.xib = os.path.abspath(XIB)
        self.menu = os.path.join(os.path.dirname(self.mac), "MainMenu.xib")

    def test_starts_with_one_tab_for_the_opened_file(self):
        app = self.app
        self.assertEqual(app.tabs.keys(), [self.mac])
        self.assertEqual(app.tabs.active, self.mac)
        self.assertEqual(app.tabs.title(self.mac), "Main.storyboard")
        self.assertIs(app.doc, app.docs[0])

    def test_opening_another_file_adds_a_tab(self):
        app = self.app
        app.open(XIB)
        self.assertEqual(app.tabs.keys(), [self.mac, self.xib])
        self.assertEqual(app.tabs.active, self.xib)
        self.assertEqual(app.sb.kind, "xib")
        self.assertEqual(len(app.docs), 2)

    def test_opening_the_same_file_again_only_activates_it(self):
        app = self.app
        app.open(XIB)
        doc = app.open(MAC)
        self.assertEqual(len(app.docs), 2)
        self.assertIs(app.doc, doc)
        self.assertEqual(app.tabs.active, self.mac)

    def test_switching_tabs_restores_scene_and_selection(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        app.open(XIB)
        self.assertEqual(app.sb.kind, "xib")
        self.assertIsNot(app.selected, app.docs[0].sb.nodes["B1"])
        app.tabs.click(self.mac)                                         # a click on the first tab
        self.assertIs(app.doc, app.docs[0])
        self.assertIs(app.scene, app.sb.scenes[1])
        self.assertIs(app.selected, app.sb.nodes["B1"])
        self.assertEqual(app.srcview.path, SWIFT)                         # the source of the selection is shown again
        self.assertEqual(len(app.iid2node), len(app.sb.nodes))

    def test_scene_tree_belongs_to_the_active_document(self):
        app = self.app
        app.open(XIB)
        rows = inserted(app.tree)[-len(app.iid2node):]                       # the rows added for the active document
        self.assertEqual(rows[0], "XIB: PreferencesWindow.xib")
        app.tabs.click(self.mac)
        rows = inserted(app.tree)[-len(app.iid2node):]
        self.assertTrue(rows[0].startswith("Scene:"))
        self.assertEqual(len(rows), len(app.sb.nodes))

    def test_user_clicks_notify_but_code_activation_does_not(self):
        app = self.app
        calls = []
        app.tabs.on_select = calls.append
        app.tabs.activate(self.mac)
        self.assertEqual(calls, [])
        app.tabs.click(self.mac)
        self.assertEqual(calls, [self.mac])

    def test_closing_the_active_tab_activates_its_neighbour(self):
        app = self.app
        app.open(XIB)
        app.open(self.menu)
        app.tabs.activate(self.xib)
        app._tab_selected(self.xib)
        self.assertIs(app.doc.path == self.xib, True)
        app.tabs.close(self.xib)                                         # the close button of the middle tab
        self.assertEqual(app.tabs.keys(), [self.mac, self.menu])
        self.assertEqual(app.doc.path, self.menu)                        # the tab that moved into its place
        app.tabs.close(self.menu)
        self.assertEqual(app.doc.path, self.mac)

    def test_closing_an_inactive_tab_keeps_the_active_one(self):
        app = self.app
        app.open(XIB)
        app.tabs.close(self.mac)
        self.assertEqual([d.path for d in app.docs], [self.xib])
        self.assertEqual(app.doc.path, self.xib)

    def test_closing_the_last_tab_shows_the_empty_view(self):
        app = self.app
        app.canvas.create_text.reset_mock()
        app.tabs.close(self.mac)
        self.assertEqual((app.docs, app.doc, app.sb, app.scene, app.selected), ([], None, None, None, None))
        self.assertEqual(app.tabs.keys(), [])
        self.assertEqual(app.canvas.create_text.call_args.kwargs["text"], t("canvas.empty"))
        self.assertEqual(app.conn_tree._rows, [])
        self.assertIsNone(app.srcview.path)
        app.canvas.delete.assert_any_call("all")

    def test_application_without_a_file_starts_empty(self):
        app = self.gui.App(mock.MagicMock(), settings_path=self.spath, background=False)
        self.assertEqual((app.docs, app.doc), ([], None))
        self.assertEqual(app.canvas.create_text.call_args.kwargs["text"], t("canvas.empty"))
        self.assertEqual(app.tree.insert.call_count, 0)

    def test_close_current_and_next_tab(self):
        app = self.app
        app.open(XIB)
        app.open(self.menu)
        app.next_tab(1)
        self.assertEqual(app.doc.path, self.mac)                         # wraps around
        app.next_tab(-1)
        self.assertEqual(app.doc.path, self.menu)
        app.close_current()
        self.assertEqual(len(app.docs), 2)
        app.close_current()
        app.close_current()
        app.close_current()                                              # nothing left: no error
        self.assertEqual(app.docs, [])

    def test_a_single_tab_does_not_cycle(self):
        self.app.next_tab(1)
        self.assertEqual(self.app.doc.path, self.mac)

    def test_unreadable_file_creates_no_tab(self):
        app = self.app
        self.gui.messagebox.showerror.reset_mock()
        with tempfile.NamedTemporaryFile("w", suffix=".storyboard", delete=False) as f:
            f.write("<not xml")
        self.addCleanup(os.unlink, f.name)
        self.assertIsNone(app.open(f.name))
        self.assertTrue(self.gui.messagebox.showerror.called)
        self.assertEqual(len(app.docs), 1)
        self.assertEqual(app.tabs.keys(), [self.mac])

    def test_documents_of_one_folder_share_their_indexes(self):
        app = self.app
        app.open(XIB)
        first, second = app.docs
        self.assertIs(first.images, second.images)
        self.assertIs(first.sources, second.sources)
        self.assertIsNot(first.sb, second.sb)

    def test_every_document_has_its_own_source_links(self):
        app = self.app
        app.open(XIB)
        marks = [d.sb.source_marks for d in app.docs]
        self.assertTrue(all(marks))
        self.assertNotEqual(set(marks[0]), set(marks[1]))                 # Swift sources vs. Objective-C sources

    def test_tabs_survive_a_language_change(self):
        app = self.app
        app.open(XIB)
        app.apply_settings(self.cfg.Settings(language="pl"))
        self.assertEqual(app.tabs.keys(), [self.mac, self.xib])
        self.assertEqual(app.tabs.active, self.xib)
        self.assertEqual(app.doc.path, self.xib)
        self.assertTrue(app.drawn)

    def test_empty_window_survives_a_language_change(self):
        app = self.app
        app.close_current()
        app.apply_settings(self.cfg.Settings(language="de"))
        self.assertEqual(app.canvas.create_text.call_args.kwargs["text"], t("canvas.empty"))

    def test_window_title_follows_the_active_tab(self):
        app = self.app
        app.open(XIB)
        self.assertEqual(app.root.title.call_args.args[0], "Storyboard Viewer — PreferencesWindow.xib")
        app.tabs.click(self.mac)
        self.assertEqual(app.root.title.call_args.args[0], "Storyboard Viewer — Main.storyboard")
        app.close_current()
        app.close_current() if app.docs else None
        self.assertEqual(app.root.title.call_args.args[0], "Storyboard Viewer")

    def test_tab_shortcuts_are_bound(self):
        bound = [c.args[0] for c in self.app.root.bind.call_args_list]
        for seq in ("<Control-w>", "<Control-Tab>", "<Control-Shift-Tab>", "<Control-O>"):
            self.assertIn(seq, bound, seq)
        with mock.patch.object(self.gui.osutil, "modifier_key", return_value="Command"):
            mac_app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
        bound = [c.args[0] for c in mac_app.root.bind.call_args_list]
        self.assertIn("<Command-w>", bound)
        self.assertIn("<Command-O>", bound)

    def test_unknown_keysyms_do_not_break_the_window(self):
        root = mock.MagicMock()

        def bind(seq, _callback):
            if "ISO_Left_Tab" in seq:
                raise self.tk.TclError("bad event type or keysym")

        root.bind.side_effect = bind
        app = self.gui.App(root, MAC, settings_path=self.spath, background=False)
        self.assertEqual(len(app.docs), 1)

    def test_hover_state_is_reset_when_the_tab_changes(self):
        app = self.app
        app.hover_node(app.sb.nodes["B1"])
        self.assertIsNotNone(app._hover_key)
        app.open(XIB)
        self.assertIsNone(app._hover_key)


class ProjectPanelTests(GuiBase):
    def setUp(self):
        super().setUp()
        self.gui.filedialog.askdirectory.return_value = PROJECT

    def open_example(self):
        self.app.ask_project()
        return self.app.project

    def test_project_panel_is_empty_until_a_project_is_opened(self):
        app = self.app
        self.assertIsNone(app.project)
        self.assertEqual(label_text(app.proj_header), t("proj.title"))
        self.assertEqual(label_text(app.proj_hint), t("proj.empty"))
        self.assertEqual(inserted(app.proj_tree), [])

    def test_choosing_a_project_lists_only_its_storyboards_and_xibs(self):
        project = self.open_example()
        self.assertEqual(project.name, "MacApp")
        self.assertEqual(inserted(self.app.proj_tree), ["MacApp", "Base.lproj"] + PROJECT_FILES)
        self.assertEqual(label_text(self.app.proj_header), "MacApp · 3 files")
        self.assertEqual(label_text(self.app.proj_hint), "")
        self.assertFalse(any(name.endswith((".swift", ".png", ".h", ".m")) for name in inserted(self.app.proj_tree)))

    def test_cancelling_the_dialog_changes_nothing(self):
        self.gui.filedialog.askdirectory.return_value = ""
        self.app.ask_project()
        self.assertIsNone(self.app.project)

    def test_xcodeproj_bundle_can_be_chosen(self):
        self.gui.filedialog.askdirectory.return_value = os.path.join(PROJECT, "MacApp.xcodeproj")
        self.app.ask_project()
        self.assertEqual(self.app.project.name, "MacApp")
        self.assertEqual(os.path.realpath(self.app.project.root), os.path.realpath(PROJECT))
        self.assertEqual(len(self.app.project.files), 3)

    def test_selecting_a_file_opens_it_in_a_tab(self):
        app = self.app
        self.open_example()
        path = os.path.join(PROJECT, "MacApp", "Base.lproj", "PreferencesWindow.xib")
        iid = app.path2proj_iid[path]
        app.proj_tree.selection = lambda: [iid]
        app.on_project_select(None)
        self.assertEqual(app.doc.path, os.path.abspath(path))
        self.assertEqual(app.tabs.keys()[-1], os.path.abspath(path))
        self.assertEqual(app.sb.kind, "xib")
        app.on_project_select(None)                                       # selecting it again does not duplicate the tab
        self.assertEqual(len(app.docs), 2)

    def test_selecting_a_folder_opens_nothing(self):
        app = self.app
        self.open_example()
        folder = next(i for i, p in app.proj_iid2path.items() if os.path.isdir(p))
        app.proj_tree.selection = lambda: [folder]
        app.on_project_select(None)
        self.assertEqual(len(app.docs), 1)

    def test_active_tab_is_selected_in_the_project_tree_without_reopening(self):
        app = self.app
        self.open_example()
        app.proj_tree.selection_set.reset_mock()
        app.open(os.path.join(PROJECT, "MacApp", "Base.lproj", "MainMenu.xib"))
        iid = app.path2proj_iid[os.path.join(PROJECT, "MacApp", "Base.lproj", "MainMenu.xib")]
        app.proj_tree.selection_set.assert_called_with(iid)
        app.proj_tree.see.assert_called_with(iid)
        self.assertEqual(len(app.docs), 2)
        self.assertFalse(app._busy)

    def test_filter_narrows_the_list(self):
        app = self.app
        self.open_example()
        app.proj_tree.insert.reset_mock()
        app.filter_entry.get = lambda: "menu"
        app.fill_project_tree()
        self.assertEqual(inserted(app.proj_tree), ["MacApp", "Base.lproj", "MainMenu.xib"])
        app.proj_tree.insert.reset_mock()
        app.filter_entry.get = lambda: "zzz"
        app.fill_project_tree()
        self.assertEqual(inserted(app.proj_tree), [])
        self.assertEqual(label_text(app.proj_header), "MacApp · 3 files")

    def test_filter_is_cleared_for_a_new_project(self):
        app = self.app
        self.open_example()
        app.filter_entry.delete.reset_mock()
        self.open_example()
        app.filter_entry.delete.assert_called_with(0, "end")

    def test_filter_typing_is_wired_to_the_entry(self):
        keys = [c.args[0] for c in self.app.filter_entry.bind.call_args_list]
        self.assertIn("<KeyRelease>", keys)

    def test_project_folder_becomes_the_root_of_open_documents(self):
        app = self.app
        before = app.doc.root                                             # detected folder (has Assets.xcassets)
        self.open_example()
        self.assertEqual(os.path.realpath(app.doc.root), os.path.realpath(PROJECT))
        self.assertNotEqual(os.path.realpath(before), os.path.realpath(app.doc.root))
        self.assertTrue(app.sb.nodes["B1"].out[0].refs)                   # sources were linked again
        self.assertEqual(label_text(app.status).split("(")[-1].rstrip(")"), "MacApp")
        self.assertEqual(app.display_path(SWIFT), os.path.join("MacApp", "MainViewController.swift"))

    def test_documents_opened_later_use_the_project_folder(self):
        app = self.app
        self.open_example()
        app.open(XIB)
        self.assertEqual(os.path.realpath(app.doc.root), os.path.realpath(PROJECT))
        self.assertIs(app.docs[0].sources, app.docs[1].sources)

    def test_files_outside_the_project_keep_their_own_root(self):
        app = self.app
        self.open_example()
        with tempfile.TemporaryDirectory() as other:
            copy = os.path.join(other, "Other.storyboard")
            with open(MAC, encoding="utf-8") as src, open(copy, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            app.open(copy)
            self.assertEqual(os.path.realpath(app.doc.root), os.path.realpath(other))

    def test_closing_the_project_keeps_the_tabs(self):
        app = self.app
        self.open_example()
        app.open(XIB)
        app.close_project()
        self.assertIsNone(app.project)
        self.assertEqual(len(app.docs), 2)
        self.assertEqual(label_text(app.proj_header), t("proj.title"))
        self.assertEqual(label_text(app.proj_hint), t("proj.empty"))
        self.assertNotEqual(os.path.realpath(app.doc.root), os.path.realpath(PROJECT))      # detected folder again

    def test_invalid_project_shows_an_error(self):
        app = self.app
        self.gui.messagebox.showerror.reset_mock()
        self.assertIsNone(app.open_project("/no/such/folder"))
        self.assertTrue(self.gui.messagebox.showerror.called)
        self.assertIn("Could not open the project", self.gui.messagebox.showerror.call_args.args[1])
        self.assertIsNone(app.project)

    def test_project_without_interface_files(self):
        with tempfile.TemporaryDirectory() as empty:
            self.app.open_project(empty)
            self.assertEqual(label_text(self.app.proj_hint), t("proj.no_files"))
            self.assertEqual(inserted(self.app.proj_tree), [])

    def test_project_can_be_given_to_the_constructor(self):
        app = self.gui.App(mock.MagicMock(), project=PROJECT, settings_path=self.spath, background=False)
        self.assertEqual(app.project.name, "MacApp")
        self.assertEqual(app.docs, [])
        app2 = self.gui.App(mock.MagicMock(), MAC, project=PROJECT, settings_path=self.spath, background=False)
        self.assertEqual(len(app2.docs), 1)
        self.assertEqual(os.path.realpath(app2.doc.root), os.path.realpath(PROJECT))
        self.assertIn(os.path.abspath(MAC), app2.path2proj_iid)

    def test_project_panel_survives_a_language_change(self):
        app = self.app
        self.open_example()
        app.apply_settings(self.cfg.Settings(language="pl"))
        self.assertIsNotNone(app.project)
        self.assertEqual(label_text(app.proj_header), "MacApp · plików: 3")
        self.assertEqual(inserted(app.proj_tree), ["MacApp", "Base.lproj"] + PROJECT_FILES)

    def test_project_button_opens_the_project_chooser(self):
        buttons = {c.kwargs.get("text"): c.kwargs.get("command") for c in self.gui.ttk.Button.call_args_list}
        self.assertEqual(buttons[t("toolbar.project")].__func__, self.gui.App.ask_project)
        self.assertEqual(buttons[t("toolbar.open")].__func__, self.gui.App.ask_open)

    def test_open_button_still_opens_a_single_file(self):
        self.gui.filedialog.askopenfilename.return_value = XIB
        self.app.ask_open()
        self.assertEqual(self.app.doc.path, os.path.abspath(XIB))
        self.assertIsNone(self.app.project)


class WhyNoSourceTests(GuiBase):
    """When an element has connections but no source line is found, the viewer says why instead of staying empty."""

    def copy_to(self, folder, swift=None):
        copy = os.path.join(folder, "Other.storyboard")
        with open(MAC, encoding="utf-8") as src, open(copy, "w", encoding="utf-8") as dst:
            dst.write(src.read())
        if swift is not None:
            with open(os.path.join(folder, "MainViewController.swift"), "w", encoding="utf-8") as f:
                f.write(swift)
        return copy

    def last_message(self, app):
        return app.srcview.text.insert.call_args.args[1]

    def test_class_missing_from_the_project(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.app
            app.open(self.copy_to(folder))
            app.select(app.sb.nodes["VC1"])
            self.assertIsNone(app.srcview.path)
            self.assertEqual(self.last_message(app), t("src.class_missing", cls="MainViewController",
                                                      folder=os.path.basename(folder), count=0))
            self.assertIn("MainViewController", self.last_message(app))

    def test_class_found_but_member_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.app
            app.open(self.copy_to(folder, "class MainViewController {\n}\n"))
            app.select(app.sb.nodes["VC1"])
            self.assertEqual(self.last_message(app), t("src.no_declaration", cls="MainViewController", name="loginField",
                                                      file="MainViewController.swift"))

    def test_system_classes_do_not_replace_the_open_file(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        self.assertEqual(app.srcview.path, SWIFT)
        app.select(next(n for n in app.sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == "Quit My App"))
        self.assertEqual(app.srcview.path, SWIFT)                           # terminate: belongs to NSResponder: nothing to explain

    def test_elements_without_connections_keep_the_current_file(self):
        app = self.app
        app.select(app.sb.nodes["B1"])
        app.select(app.sb.nodes["IV1"])
        self.assertEqual(app.srcview.path, SWIFT)

    def test_message_is_translated(self):
        with tempfile.TemporaryDirectory() as folder:
            app = self.app
            app.open(self.copy_to(folder))
            app.apply_settings(self.cfg.Settings(language="pl"))
            app.select(app.sb.nodes["VC1"])
            self.assertIn("nie deklaruje klasy", self.last_message(app))

    def test_found_sources_still_win(self):
        app = self.app
        app.select(app.sb.nodes["VC1"])
        self.assertEqual(app.srcview.path, SWIFT)


class LateEventTests(GuiBase):
    """Tk delivers <<TreeviewSelect>> *after* selection_set returned. Handlers must not answer their own events."""

    def setUp(self):
        super().setUp()
        self.gui.filedialog.askdirectory.return_value = PROJECT
        self.app.ask_project()
        self.queue = []
        self.selection = {"project": (), "scenes": ()}
        app = self.app

        def project_set(iid):
            self.selection["project"] = (iid,)
            self.queue.append(lambda: app.on_project_select(None))

        def scenes_set(iid):
            self.selection["scenes"] = (iid,)
            self.queue.append(lambda: app.on_tree_select(None))

        app.proj_tree.selection_set.side_effect = project_set
        app.proj_tree.selection = lambda: self.selection["project"]
        app.tree.selection_set.side_effect = scenes_set
        app.tree.selection = lambda: self.selection["scenes"]
        self.renders, self.infos = [], []
        render, show_info = app.render, app.show_info
        app.render = lambda: (self.renders.append(1), render())[1]
        app.show_info = lambda n: (self.infos.append(n), show_info(n))[1]

    def pump(self, limit=40):
        steps = 0
        while self.queue:
            self.queue.pop(0)()
            steps += 1
            self.assertLessEqual(steps, limit, "event storm: the handlers keep answering their own events")
        return steps

    def test_clicking_a_file_in_the_project_tree_settles(self):
        app = self.app
        path = os.path.join(PROJECT, "MacApp", "Base.lproj", "PreferencesWindow.xib")
        self.selection["project"] = (app.path2proj_iid[path],)           # the user's click
        self.queue.append(lambda: app.on_project_select(None))
        self.pump()
        self.assertEqual(app.doc.path, os.path.abspath(path))
        self.assertEqual(len(app.docs), 2)
        self.assertLessEqual(len(self.renders), 3)                        # one render for the new tab, not an endless series

    def test_opening_a_file_from_the_toolbar_does_not_reopen_it(self):
        app = self.app
        app.open(XIB)                                                     # selects it in the project tree -> late event
        steps = self.pump()
        self.assertGreaterEqual(steps, 1)                                 # the late event really arrived ...
        self.assertEqual(len(app.docs), 2)
        self.assertLessEqual(len(self.renders), 3)                        # ... and was ignored

    def test_late_event_for_the_shown_file_is_a_no_op(self):
        app = self.app
        iid = app.path2proj_iid[os.path.abspath(MAC)]
        self.selection["project"] = (iid,)
        before = len(self.renders)
        for _ in range(5):
            app.on_project_select(None)
        self.assertEqual(len(self.renders), before)
        self.assertEqual(len(app.docs), 1)

    def test_activating_the_active_document_does_nothing(self):
        app = self.app
        before = len(self.renders)
        app.activate(app.doc)
        app.open(MAC)
        app.tabs.click(os.path.abspath(MAC))
        self.assertEqual(len(self.renders), before)

    def test_selecting_in_the_scene_tree_settles(self):
        app = self.app
        app.select(app.sb.nodes["B1"])                                    # raises a late <<TreeviewSelect>> of the scene tree
        shown = len(self.infos)
        self.pump()
        self.assertEqual(len(self.infos), shown)                          # the late event did not redo the work

    def test_user_click_in_the_scene_tree_still_works(self):
        app = self.app
        node = app.sb.nodes["T4"]
        self.selection["scenes"] = (node.iid,)
        app.on_tree_select(None)
        self.assertIs(app.selected, node)

    def test_project_selection_is_not_reset_when_it_is_already_right(self):
        app = self.app
        iid = app.path2proj_iid[os.path.abspath(MAC)]
        self.selection["project"] = (iid,)
        app.proj_tree.selection_set.reset_mock()
        app._sync_project_selection()
        app.proj_tree.selection_set.assert_not_called()
        app.proj_tree.see.assert_called_with(iid)
        self.selection["project"] = ()
        app._sync_project_selection()
        app.proj_tree.selection_set.assert_called_once_with(iid)


class BackgroundTests(GuiBase):
    """Big folders are scanned on a worker thread: the window opens at once and links arrive afterwards."""

    def setUp(self):
        super().setUp()
        self.after = []
        self.gate = threading.Event()
        self.builds = []

        real_build = self.gui.IndexCache.build

        def slow_build(root):
            self.builds.append(root)
            self.gate.wait(20)
            return real_build(root)

        patcher = mock.patch.object(self.gui.IndexCache, "build", staticmethod(slow_build))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.gate.set)                                   # never leave a worker waiting

    def make(self, path=None, project=None):
        root = mock.MagicMock()
        root.after.side_effect = lambda ms, fn: self.after.append(fn)
        app = self.gui.App(root, path, project, settings_path=self.spath, background=True)
        app.canvas.canvasx = lambda v: v
        app.canvas.canvasy = lambda v: v
        return app

    def drain(self, timeout=30):
        end = time.time() + timeout
        while time.time() < end:
            queue, self.after[:] = list(self.after), []
            for fn in queue:
                fn()
            if not self.after:
                return
            time.sleep(0.005)
        raise AssertionError("background work did not finish")

    def test_the_window_opens_before_the_scan_is_done(self):
        app = self.make(MAC)
        self.assertEqual(len(app.docs), 1)                               # the tab and the scene are there already
        self.assertTrue(app.drawn)
        self.assertEqual(app.sb.nodes["B1"].out[0].refs, [])             # links are not ready yet
        self.assertIn("Indexing", label_text(app.status))
        app.select(app.sb.nodes["B1"])                                   # the UI keeps working meanwhile
        self.assertIsNone(app.srcview.path)
        photo = app.photo
        self.gate.set()
        self.drain()
        self.assertTrue(app.sb.nodes["B1"].out[0].refs)
        self.assertEqual(app.srcview.path, SWIFT)                        # the source of the selected button appears
        self.assertIsNot(app.photo, photo)                               # drawn again, now with the images
        self.assertIn("Images:", label_text(app.status))
        self.assertEqual(app._pending, {})

    def test_selecting_an_element_while_indexing_explains_the_wait(self):
        app = self.make(MAC)
        app.select(app.sb.nodes["B1"])
        self.assertEqual(app.srcview.text.insert.call_args.args[1], t("src.indexing"))
        self.gate.set()
        self.drain()
        self.assertEqual(app.srcview.path, SWIFT)                        # the real source replaces the message

    def test_the_ui_thread_keeps_polling_until_the_worker_is_done(self):
        app = self.make(MAC)
        for _ in range(3):
            queue, self.after[:] = list(self.after), []
            for fn in queue:
                fn()
            self.assertTrue(self.after)                                  # rescheduled while the scan is blocked
        self.assertFalse(app.sb.nodes["B1"].out[0].refs)
        self.gate.set()
        self.drain()
        self.assertTrue(app.sb.nodes["B1"].out[0].refs)

    def test_documents_of_one_folder_share_a_single_scan(self):
        app = self.make(MAC)
        app.open(XIB)
        self.assertEqual(len(app._pending[app.docs[0].root]), 2)
        self.gate.set()
        self.drain()
        self.assertEqual(len(self.builds), 1)
        self.assertTrue(all(d.sb.source_marks for d in app.docs))
        app.open(os.path.join(os.path.dirname(MAC), "MainMenu.xib"))     # cached now: no new scan, links at once
        self.assertEqual(len(self.builds), 1)
        self.assertEqual(self.after, [])
        self.assertTrue(app.docs[-1].sb.source_marks)

    def test_closing_a_document_before_its_scan_finishes(self):
        app = self.make(MAC)
        app.close_current()
        self.gate.set()
        self.drain()
        self.assertEqual((app.docs, app._pending), ([], {}))

    def test_a_failing_scan_is_not_fatal(self):
        with mock.patch.object(self.gui.IndexCache, "build", staticmethod(lambda root: (_ for _ in ()).throw(OSError("denied")))):
            app = self.make(MAC)
            self.drain()
        self.assertEqual(len(app.docs), 1)
        self.assertEqual(app._pending, {})
        app.select(app.sb.nodes["B1"])                                   # no links, but the viewer works
        self.assertEqual(app.sb.nodes["B1"].out[0].refs, [])

    def test_project_is_scanned_in_the_background(self):
        gate = threading.Event()
        real_scan = self.gui.Project.scan

        def slow_scan(project):
            gate.wait(20)
            return real_scan(project)

        self.addCleanup(gate.set)
        with mock.patch.object(self.gui.Project, "scan", slow_scan):
            app = self.make()
            project = app.open_project(PROJECT)
            self.assertEqual(project.name, "MacApp")
            self.assertIsNone(app.project)                               # not ready: the window is not blocked
            self.assertEqual(label_text(app.proj_hint), t("proj.scanning"))
            self.assertEqual(label_text(app.proj_header), "MacApp")
            gate.set()
            self.drain()
        self.assertIs(app.project, project)
        self.assertEqual(label_text(app.proj_header), "MacApp · 3 files")
        self.assertEqual(inserted(app.proj_tree), ["MacApp", "Base.lproj"] + PROJECT_FILES)

    def test_choosing_another_project_supersedes_the_first_scan(self):
        gate = threading.Event()
        real_scan = self.gui.Project.scan

        def slow_scan(project):
            if project.name == "MacApp":
                gate.wait(20)
            return real_scan(project)

        self.addCleanup(gate.set)
        with tempfile.TemporaryDirectory() as other:
            with open(os.path.join(other, "Only.storyboard"), "w") as f:
                f.write("<document/>")
            with mock.patch.object(self.gui.Project, "scan", slow_scan):
                app = self.make()
                app.open_project(PROJECT)
                app.open_project(other)
                gate.set()
                self.drain()
            self.assertEqual(os.path.realpath(app.project.root), os.path.realpath(other))
            self.assertEqual(inserted(app.proj_tree), ["Only.storyboard"])

    def test_closing_the_project_cancels_a_running_scan(self):
        gate = threading.Event()
        real_scan = self.gui.Project.scan
        self.addCleanup(gate.set)
        with mock.patch.object(self.gui.Project, "scan", lambda project: (gate.wait(20), real_scan(project))[1]):
            app = self.make()
            app.open_project(PROJECT)
            app.close_project()
            gate.set()
            self.drain()
        self.assertIsNone(app.project)
        self.assertEqual(label_text(app.proj_hint), t("proj.empty"))

    def test_failing_project_scan_shows_an_error(self):
        with mock.patch.object(self.gui.Project, "scan", lambda project: (_ for _ in ()).throw(OSError("denied"))):
            app = self.make()
            self.gui.messagebox.showerror.reset_mock()
            app.open_project(PROJECT)
            self.drain()
        self.assertTrue(self.gui.messagebox.showerror.called)
        self.assertIsNone(app.project)

    def test_open_documents_are_relinked_after_a_background_project_scan(self):
        self.gate.set()
        app = self.make(MAC)
        self.drain()
        before = app.doc.root
        app.open_project(PROJECT)
        self.drain()
        self.assertEqual(os.path.realpath(app.doc.root), os.path.realpath(PROJECT))
        self.assertNotEqual(os.path.realpath(before), os.path.realpath(app.doc.root))
        self.assertTrue(app.sb.nodes["B1"].out[0].refs)
        self.assertEqual(app.project_root, app.doc.root)
        self.assertEqual(app._pending, {})

    def test_no_busy_cursor_is_left_behind(self):
        self.gate.set()
        app = self.make(MAC)
        self.drain()
        for call in app.root.config.call_args_list:
            self.assertNotEqual(call.kwargs.get("cursor"), "watch")


class TabBarWidgetTests(GuiBase):
    def make(self):
        tabbar = sys.modules["storyboard_viewer.tabbar"]
        events = []
        bar = tabbar.TabBar(mock.MagicMock(), on_select=lambda k: events.append(("select", k)),
                            on_close=lambda k: events.append(("close", k)))
        return tabbar, bar, events

    def test_add_ignores_duplicates_and_keeps_order(self):
        _, bar, _ = self.make()
        for key, title in (("a", "A.storyboard"), ("b", "B.xib"), ("a", "again")):
            bar.add(key, title)
        self.assertEqual(bar.keys(), ["a", "b"])
        self.assertEqual(bar.title("a"), "A.storyboard")

    def test_active_tab_is_painted(self):
        tabbar, bar, _ = self.make()
        bar.add("a", "A")
        bar.add("b", "B")
        bar.activate("b")
        self.assertEqual(bar.active, "b")
        bar._tabs["b"]["frame"].configure.assert_called_with(bg=tabbar.ACTIVE_BG)
        bar._tabs["a"]["frame"].configure.assert_called_with(bg=tabbar.IDLE_BG)
        bar.activate("missing")
        self.assertEqual(bar.active, "b")

    def test_user_actions_notify_the_owner(self):
        _, bar, events = self.make()
        bar.add("a", "A")
        bar.click("a")
        bar.close("a")
        self.assertEqual(events, [("select", "a"), ("close", "a")])

    def test_activate_does_not_notify(self):
        _, bar, events = self.make()
        bar.add("a", "A")
        bar.activate("a")
        self.assertEqual(events, [])

    def test_remove(self):
        _, bar, _ = self.make()
        bar.add("a", "A")
        bar.add("b", "B")
        bar.activate("a")
        frame = bar._tabs["a"]["frame"]
        bar.remove("a")
        frame.destroy.assert_called_once_with()
        self.assertEqual((bar.keys(), bar.active), (["b"], None))
        bar.remove("a")                                                  # removing it twice is harmless
        self.assertEqual(bar.keys(), ["b"])

    def test_set_title(self):
        _, bar, _ = self.make()
        bar.add("a", "A")
        bar.set_title("a", "Renamed")
        self.assertEqual(bar.title("a"), "Renamed")
        bar._tabs["a"]["label"].configure.assert_called_with(text="Renamed")
        bar.set_title("nope", "x")

    def test_mouse_bindings(self):
        _, bar, events = self.make()
        bar.add("a", "A")
        tab = bar._tabs["a"]
        for widget in (tab["frame"], tab["label"]):
            keys = [c.args[0] for c in widget.bind.call_args_list]
            self.assertIn("<Button-1>", keys)
            self.assertIn("<Button-2>", keys)                            # middle click closes
        handlers = {c.args[0]: c.args[1] for c in tab["label"].bind.call_args_list}
        handlers["<Button-1>"](None)
        handlers["<Button-2>"](None)
        close_handlers = {c.args[0]: c.args[1] for c in tab["close"].bind.call_args_list}
        close_handlers["<Button-1>"](None)
        self.assertEqual(events, [("select", "a"), ("close", "a"), ("close", "a")])

    def test_close_button_highlights_on_hover(self):
        tabbar, bar, _ = self.make()
        bar.add("a", "A")
        close = bar._tabs["a"]["close"]
        handlers = {c.args[0]: c.args[1] for c in close.bind.call_args_list}
        handlers["<Enter>"](None)
        close.configure.assert_called_with(fg=tabbar.CLOSE_HOVER)
        handlers["<Leave>"](None)
        close.configure.assert_called_with(fg=tabbar.IDLE_FG)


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
            app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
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
        app = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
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
        app2 = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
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
        app2 = self.gui.App(mock.MagicMock(), MAC, settings_path=self.spath, background=False)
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
