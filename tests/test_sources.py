import os
import tempfile
import unittest
from unittest import mock

from storyboard_viewer import sources
from storyboard_viewer.model import Storyboard
from storyboard_viewer.sources import SourceIndex, SourceRef, is_system_class
from support import MAC, PROJECT

XIB = os.path.join(os.path.dirname(MAC), "PreferencesWindow.xib")
SWIFT = os.path.join(PROJECT, "MacApp", "MainViewController.swift")
OBJC_H = os.path.join(PROJECT, "MacApp", "PreferencesController.h")
OBJC_M = os.path.join(PROJECT, "MacApp", "PreferencesController.m")


def line_of(path, needle):
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f.read().splitlines(), 1):
            if needle in line:
                return i
    raise AssertionError("%r not found in %s" % (needle, path))


def write(root, name, text):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


class ExampleProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = SourceIndex()
        cls.index.scan(PROJECT)
        cls.sb = Storyboard(MAC)
        cls.linked = cls.index.attach(cls.sb)
        cls.xib = Storyboard(XIB)
        cls.xib_index = SourceIndex()
        cls.xib_index.scan(PROJECT)
        cls.xib_linked = cls.xib_index.attach(cls.xib)

    def conn(self, sb, node_id, kind, key):
        for c in sb.nodes[node_id].out:
            if c.kind == kind and key in (c.el.get("property"), c.el.get("selector"), c.el.get("identifier")):
                return c
        raise AssertionError((node_id, kind, key))

    def test_classes_are_indexed(self):
        self.assertEqual(set(self.index.classes), {"MainViewController", "HomeViewController", "PreferencesController", "AppDelegate"})
        self.assertEqual(self.index.file_count, 5)

    def test_outlet_line(self):
        c = self.conn(self.sb, "VC1", "outlet", "loginField")
        self.assertEqual(c.src, SourceRef(SWIFT, line_of(SWIFT, "@IBOutlet weak var loginField"),
                                          "@IBOutlet weak var loginField: NSTextField!"))
        self.assertEqual(c.src.name, "MainViewController.swift")

    def test_action_line_uses_the_class_of_the_target(self):
        c = self.conn(self.sb, "B1", "action", "loginTapped:")
        self.assertEqual((c.src.path, c.src.line), (SWIFT, line_of(SWIFT, "func loginTapped")))
        c = self.conn(self.sb, "CB1", "action", "rememberToggled:")
        self.assertEqual(c.src.line, line_of(SWIFT, "func rememberToggled"))

    def test_action_on_a_menu_item(self):
        c = self.conn(self.sb, "P1", "action", "languageChanged:")
        self.assertEqual(c.src.line, line_of(SWIFT, "func languageChanged"))

    def test_segue_is_found_by_its_identifier_literal(self):
        c = self.conn(self.sb, "B1", "segue", "toHome")
        self.assertEqual((c.src.path, c.src.line), (SWIFT, line_of(SWIFT, '"toHome"')))

    def test_connections_to_system_classes_have_no_source(self):
        # `delegate` of a text field belongs to NSTextField, not to our class
        self.assertEqual(self.conn(self.sb, "T4", "outlet", "delegate").refs, [])
        self.assertEqual(self.sb.nodes["WC1"].out[0].refs, [])      # relationship segue: nothing to find

    def test_attach_counts_and_by_file(self):
        self.assertEqual(self.linked, 10)          # 6 in MainViewController + 4 menu actions in AppDelegate
        lines = self.index.by_file[SWIFT]
        self.assertEqual(sorted(lines), sorted({line_of(SWIFT, "loginField"), line_of(SWIFT, "loginButton"),
                                                line_of(SWIFT, "func loginTapped"), line_of(SWIFT, '"toHome"'),
                                                line_of(SWIFT, "func rememberToggled"),
                                                line_of(SWIFT, "func languageChanged")}))
        self.assertEqual(lines[line_of(SWIFT, "func loginTapped")][0].el.get("selector"), "loginTapped:")

    def test_objective_c_prefers_the_implementation_but_keeps_the_header(self):
        c = self.conn(self.xib, "CB2", "action", "toggleLaunch:")
        self.assertEqual([(r.path, r.line) for r in c.refs],
                         [(OBJC_M, line_of(OBJC_M, "(IBAction)toggleLaunch")),
                          (OBJC_H, line_of(OBJC_H, "(IBAction)toggleLaunch"))])
        self.assertEqual(c.src.path, OBJC_M)

    def test_objective_c_outlets_are_found_in_the_header(self):
        owner = self.xib.nodes["-2"]
        c = next(c for c in owner.out if c.el.get("property") == "intervalSlider")
        self.assertEqual((c.src.path, c.src.line), (OBJC_H, line_of(OBJC_H, "intervalSlider")))

    def test_inherited_outlet_has_no_source(self):
        owner = self.xib.nodes["-2"]
        window = next(c for c in owner.out if c.el.get("property") == "window")
        self.assertEqual(window.refs, [])

    def test_menu_item_actions_are_linked_to_the_app_delegate(self):
        delegate = os.path.join(PROJECT, "MacApp", "AppDelegate.swift")
        for title, selector in (("Preferences…", "showPreferences:"), ("New", "newDocument:"),
                                ("PNG Image", "exportPNG:"), ("PDF Document", "exportPDF:")):
            node = next(n for n in self.sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == title)
            conn = node.out[0]
            self.assertEqual(conn.el.get("selector"), selector)
            self.assertEqual((conn.src.path, conn.src.line), (delegate, line_of(delegate, "func " + selector[:-1])), title)

    def test_actions_sent_to_the_first_responder_have_no_source(self):
        quit_item = next(n for n in self.sb.nodes.values() if n.tag == "menuItem" and n.el.get("title") == "Quit My App")
        self.assertEqual(quit_item.out[0].refs, [])

    def test_xib_link_count(self):
        self.assertEqual(self.xib_linked, 7)


class SourceParsingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def index(self):
        idx = SourceIndex()
        idx.scan(self.root)
        return idx

    def storyboard(self, body, cls="Foo"):
        path = os.path.join(self.root, "S.storyboard")
        with open(path, "w", encoding="utf-8") as f:
            f.write('<document type="com.apple.InterfaceBuilder3.CocoaTouch.Storyboard.XIB"><scenes><scene sceneID="s">'
                    '<objects><viewController id="vc" customClass="%s"><view key="view" id="v">'
                    '<rect key="frame" x="0" y="0" width="100" height="100"/><subviews>'
                    '<button id="b"><rect key="frame" x="0" y="0" width="10" height="10"/>%s</button>'
                    '</subviews></view>%s</viewController></objects></scene></scenes></document>' % (cls, body[0], body[1]))
        return Storyboard(path)

    def test_swift_outlet_variants(self):
        write(self.root, "Foo.swift", "\n".join([
            "import UIKit",
            "@objc(Foo) public final class Foo: UIViewController {",
            "    @IBOutlet private weak var one: UIButton!",
            "    @IBOutlet",
            "    var two: UIButton!",
            "    @IBOutlet var three: UIButton!",
            "    var four = 1",
            "}"]))
        idx = self.index()
        self.assertEqual(list(idx.classes), ["Foo"])
        sb = self.storyboard(("", '<connections><outlet property="one" destination="b" id="o1"/>'
                                  '<outlet property="two" destination="b" id="o2"/>'
                                  '<outlet property="three" destination="b" id="o3"/>'
                                  '<outlet property="four" destination="b" id="o4"/></connections>'))
        idx.attach(sb)
        lines = {c.el.get("property"): [r.line for r in c.refs] for c in sb.nodes["vc"].out}
        self.assertEqual(lines, {"one": [3], "two": [5], "three": [6], "four": []})    # `four` is not an outlet

    def test_swift_extension_and_class_in_other_file(self):
        write(self.root, "Foo.swift", "class Foo: UIViewController {\n}\n")
        write(self.root, "Foo+Actions.swift", "extension Foo {\n    @IBAction func tap(_ s: Any) {}\n}\n")
        idx = self.index()
        self.assertEqual(sorted(os.path.basename(p) for p in idx.classes["Foo"]), ["Foo+Actions.swift", "Foo.swift"])
        sb = self.storyboard(('<connections><action selector="tap:" destination="vc" eventType="touchUpInside" id="a"/></connections>', ""))
        idx.attach(sb)
        ref = sb.nodes["b"].out[0].src
        self.assertEqual((ref.name, ref.line), ("Foo+Actions.swift", 2))

    def test_objective_c_property_and_category(self):
        write(self.root, "Foo.h", "@interface Foo : NSViewController\n@property (weak) IBOutlet NSButton *okButton;\n@end\n")
        write(self.root, "Foo.m", "@interface Foo ()\n@property (weak) IBOutlet NSButton *hidden;\n@end\n@implementation Foo\n"
                                  "-(IBAction)go:(id)sender { }\n@end\n")
        idx = self.index()
        sb = self.storyboard(('<connections><action selector="go:" destination="vc" id="a"/></connections>',
                              '<connections><outlet property="okButton" destination="b" id="o1"/>'
                              '<outlet property="hidden" destination="b" id="o2"/></connections>'))
        idx.attach(sb)
        got = {(c.el.get("property") or c.el.get("selector")): (c.src.name, c.src.line) for n in sb.nodes.values() for c in n.out}
        self.assertEqual(got, {"go:": ("Foo.m", 5), "okButton": ("Foo.h", 2), "hidden": ("Foo.m", 2)})

    def test_unknown_class_and_missing_names_give_nothing(self):
        write(self.root, "Other.swift", "class Other {}\n")
        idx = self.index()
        sb = self.storyboard(('<connections><action selector="go:" destination="vc" id="a"/></connections>', ""), cls="Foo")
        self.assertEqual(idx.attach(sb), 0)
        self.assertEqual(idx.by_file, {})

    def test_segue_needs_an_identifier(self):
        write(self.root, "Foo.swift", 'class Foo {\n  func go() { performSegue(withIdentifier: "next", sender: nil) }\n}\n')
        idx = self.index()
        sb = self.storyboard(('<connections><segue destination="vc" kind="show" identifier="next" id="s1"/>'
                              '<segue destination="vc" kind="show" id="s2"/></connections>', ""))
        idx.attach(sb)
        refs = [c.src for c in sb.nodes["b"].out]
        self.assertEqual((refs[0].name, refs[0].line), ("Foo.swift", 2))
        self.assertIsNone(refs[1])

    def test_segue_uses_the_class_of_the_nearest_controller(self):
        write(self.root, "Foo.swift", 'class Foo {\n  let id = "x"\n}\n')
        idx = self.index()
        sb = self.storyboard(('<connections><segue destination="vc" kind="show" identifier="x" id="s1"/></connections>', ""))
        idx.attach(sb)
        self.assertEqual(sb.nodes["b"].out[0].src.line, 2)       # the button has no class of its own

    def test_other_languages(self):
        write(self.root, "Foo.py", "class Foo:\n    def on_click(self):\n        pass\n")
        write(self.root, "Bar.cs", "public partial class Bar\n{\n    void Save(object s) { }\n}\n")
        write(self.root, "Baz.kt", "class Baz {\n    fun reload(v: View) {}\n}\n")
        idx = self.index()
        self.assertEqual(set(idx.classes), {"Foo", "Bar", "Baz"})
        for cls, name, line in (("Foo", "on_click:", 2), ("Bar", "Save:", 3), ("Baz", "reload:", 2)):
            sb = self.storyboard(('<connections><action selector="%s" destination="vc" id="a"/></connections>' % name, ""), cls=cls)
            idx.attach(sb)
            self.assertEqual(sb.nodes["b"].out[0].src.line, line, cls)

    def test_ranking_prefers_implementation_over_header(self):
        write(self.root, "A.h", "@interface A\n@end\n")
        write(self.root, "A.m", "@implementation A\n@end\n")
        write(self.root, "A.swift", "class A {}\n")
        idx = self.index()
        self.assertEqual([os.path.basename(p) for p in idx.class_files("A")], ["A.swift", "A.m", "A.h"])
        self.assertEqual(idx.class_files("Nope"), [])

    def test_skipped_directories_and_large_files(self):
        write(self.root, "Pods/Lib/Hidden.swift", "class Hidden {}\n")
        write(self.root, ".git/x.swift", "class Git {}\n")
        write(self.root, "Big.swift", "class Big {}\n" + "// padding\n" * 50)
        write(self.root, "Ok.swift", "class Ok {}\n")
        with mock.patch.object(sources, "MAX_BYTES", 100):
            idx = self.index()
        self.assertEqual(set(idx.classes), {"Ok"})

    def test_file_cap(self):
        for i in range(5):
            write(self.root, "F%d.swift" % i, "class F%d {}\n" % i)
        with mock.patch.object(sources, "MAX_FILES", 3):
            idx = self.index()
        self.assertEqual(len(idx.classes), 3)

    def test_lines_are_cached_and_missing_files_return_none(self):
        path = write(self.root, "A.swift", "class A {}\n")
        idx = self.index()
        self.assertIs(idx.lines(path), idx.lines(path))
        self.assertIsNone(idx.lines(os.path.join(self.root, "missing.swift")))

    def test_rescan_resets_the_index(self):
        write(self.root, "A.swift", "class A {}\n")
        idx = self.index()
        with tempfile.TemporaryDirectory() as other:
            idx.scan(other)
        self.assertEqual(idx.classes, {})
        self.assertEqual(idx.file_count, 0)


class DiagnoseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def doc(self, body="", controller="", cls="Foo"):
        path = os.path.join(self.root, "S.storyboard")
        with open(path, "w", encoding="utf-8") as f:
            f.write('<document type="com.apple.InterfaceBuilder3.CocoaTouch.Storyboard.XIB"><scenes><scene sceneID="s"><objects>'
                    '<viewController id="vc" customClass="%s"><view key="view" id="v"><rect key="frame" x="0" y="0" width="9" height="9"/>'
                    '<subviews><button id="b"><rect key="frame" x="0" y="0" width="9" height="9"/>%s</button></subviews></view>%s'
                    '</viewController></objects></scene></scenes></document>' % (cls, body, controller))
        sb = Storyboard(path)
        index = SourceIndex()
        index.scan(self.root)
        index.attach(sb)
        return sb, index

    def test_system_class_names(self):
        for name in ("NSResponder", "NSApplication", "UIViewController", "UITableViewCell", "FirstResponder", "WKWebView"):
            self.assertTrue(is_system_class(name), name)
        for name in ("MainViewController", "AppDelegate", "Nested", "NS", "UIhelper", "Foo"):
            self.assertFalse(is_system_class(name), name)

    def test_class_is_not_in_the_project(self):
        sb, index = self.doc('<connections><action selector="go:" destination="vc" id="a"/></connections>')
        self.assertEqual(index.diagnose(sb.nodes["b"].out[0]), ("class_missing", "Foo"))

    def test_class_is_found_but_the_declaration_is_not(self):
        write(self.root, "Foo.swift", "class Foo {\n}\n")
        sb, index = self.doc('<connections><action selector="go:" destination="vc" id="a"/></connections>')
        self.assertEqual(index.diagnose(sb.nodes["b"].out[0]), ("no_declaration", "Foo", "go:", "Foo.swift"))

    def test_outlets_and_segues_are_diagnosed_too(self):
        sb, index = self.doc('<connections><segue destination="vc" kind="show" identifier="next" id="s"/></connections>',
                             '<connections><outlet property="label" destination="b" id="o"/></connections>')
        self.assertEqual(index.diagnose(sb.nodes["vc"].out[0]), ("class_missing", "Foo"))
        self.assertEqual(index.diagnose(sb.nodes["b"].out[0]), ("class_missing", "Foo"))

    def test_nothing_to_say_about_system_classes_and_unlocatable_connections(self):
        sb, index = self.doc('<connections><action selector="go:" destination="vc" id="a"/>'
                             '<segue destination="vc" kind="show" id="s"/></connections>', cls="NSResponder")
        self.assertIsNone(index.diagnose(sb.nodes["b"].out[0]))             # an action of a system class
        sb, index = self.doc('<connections><segue destination="vc" kind="show" id="s"/></connections>')
        self.assertIsNone(index.diagnose(sb.nodes["b"].out[0]))             # a segue without an identifier
        sb, index = self.doc('<connections><outlet property="delegate" destination="vc" id="o"/></connections>')
        self.assertIsNone(index.diagnose(sb.nodes["b"].out[0]))             # an outlet of a plain control


if __name__ == "__main__":
    unittest.main()
