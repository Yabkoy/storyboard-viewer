import os
import tempfile
import unittest
from unittest import mock

from storyboard_viewer import project as project_module
from storyboard_viewer.document import Document, IndexCache
from storyboard_viewer.project import Project, project_folder
from support import PROJECT


def touch(root, *parts):
    path = os.path.join(root, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("x")
    return path


def names(item):
    return [(c.name, c.is_dir) for c in item.children]


class ProjectLocationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.realpath(self.tmp.name)

    def test_xcodeproj_bundle(self):
        bundle = os.path.join(self.root, "App", "App.xcodeproj")
        touch(bundle, "project.pbxproj")
        p = Project.from_path(bundle)
        self.assertEqual((p.root, p.name, p.project_file), (os.path.join(self.root, "App"), "App", bundle))

    def test_workspace(self):
        ws = os.path.join(self.root, "Big.xcworkspace")
        os.makedirs(ws)
        p = Project.from_path(ws)
        self.assertEqual((p.root, p.name), (self.root, "Big"))

    def test_pbxproj_file(self):
        pbx = touch(self.root, "My.xcodeproj", "project.pbxproj")
        p = Project.from_path(pbx)
        self.assertEqual((p.root, p.name), (self.root, "My"))

    def test_folder_with_a_project_inside(self):
        os.makedirs(os.path.join(self.root, "Zed.xcworkspace"))
        os.makedirs(os.path.join(self.root, "Alpha.xcodeproj"))
        p = Project.from_path(self.root)
        self.assertEqual((p.root, p.name), (self.root, "Alpha"))           # .xcodeproj wins over .xcworkspace

    def test_plain_folder(self):
        p = Project.from_path(self.root)
        self.assertEqual((p.root, p.name, p.project_file), (self.root, os.path.basename(self.root), None))

    def test_home_directory_is_expanded(self):
        with mock.patch.dict(os.environ, {"HOME": self.root, "USERPROFILE": self.root}):
            self.assertEqual(Project.from_path("~").root, self.root)

    def test_invalid_paths(self):
        a_file = touch(self.root, "notes.txt")
        for bad in (a_file, os.path.join(self.root, "missing"), os.path.join(self.root, "Missing.xcodeproj")):
            with self.assertRaises(ValueError, msg=bad):
                Project.from_path(bad)

    def test_project_folder_helper(self):
        bundle = os.path.join(self.root, "App.xcodeproj")
        os.makedirs(bundle)
        self.assertEqual(project_folder(bundle), self.root)
        self.assertEqual(project_folder(self.root), self.root)
        self.assertEqual(project_folder("/no/such/thing.txt"), "/no/such/thing.txt")


class ProjectScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.realpath(self.tmp.name)
        for parts in (("App", "Base.lproj", "Main.storyboard"), ("App", "Base.lproj", "LaunchScreen.storyboard"),
                      ("App", "Views", "Cell.xib"), ("App", "Views", "Sub", "Deep.XIB"), ("Top.storyboard",),
                      # not Interface Builder sources
                      ("App", "Base.lproj", "Main.strings"), ("App", "AppDelegate.swift"), ("App", "icon.png"),
                      ("App", "Compiled.storyboardc", "x.nib"), ("notes.xib.txt",),
                      # folders that are skipped
                      ("Pods", "Lib", "Pod.storyboard"), ("build", "Gen.storyboard"), (".git", "Hidden.storyboard"),
                      ("DerivedData", "D.xib"), ("App", "Assets.xcassets", "Asset.xib"),
                      ("App.xcodeproj", "Inner.storyboard"), ("Fw.framework", "F.xib")):
            touch(self.root, *parts)
        self.project = Project.from_path(self.root).scan()

    def rel(self, files=None):
        return sorted(os.path.relpath(f, self.root) for f in (files or self.project.files))

    def test_only_storyboards_and_xibs_are_listed(self):
        self.assertEqual(self.rel(), sorted([
            os.path.join("App", "Base.lproj", "LaunchScreen.storyboard"), os.path.join("App", "Base.lproj", "Main.storyboard"),
            os.path.join("App", "Views", "Cell.xib"), os.path.join("App", "Views", "Sub", "Deep.XIB"), "Top.storyboard"]))

    def test_tree_has_folders_first_and_only_folders_with_files(self):
        top = self.project.tree
        self.assertEqual(names(top), [("App", True), ("Top.storyboard", False)])
        app = top.children[0]
        self.assertEqual(names(app), [("Base.lproj", True), ("Views", True)])
        self.assertEqual(names(app.children[0]), [("LaunchScreen.storyboard", False), ("Main.storyboard", False)])
        views = app.children[1]
        self.assertEqual(names(views), [("Sub", True), ("Cell.xib", False)])        # folder first, then files
        self.assertEqual(top.path, self.root)
        self.assertEqual(app.children[0].children[1].path, os.path.join(self.root, "App", "Base.lproj", "Main.storyboard"))

    def test_filter(self):
        found = self.project.filter("MAIN")
        self.assertEqual(names(found), [("App", True)])
        self.assertEqual(names(found.children[0].children[0]), [("Main.storyboard", False)])
        self.assertEqual(names(self.project.filter("  cell ").children[0].children[0]), [("Cell.xib", False)])
        self.assertEqual(self.project.filter("nothing matches").children, [])

    def test_empty_filter_returns_the_whole_tree(self):
        self.assertIs(self.project.filter(""), self.project.tree)
        self.assertIs(self.project.filter(None), self.project.tree)
        self.assertIs(self.project.filter("   "), self.project.tree)

    def test_filter_matches_file_names_not_folders(self):
        self.assertEqual(self.project.filter("views").children, [])

    def test_rescan_picks_up_new_files(self):
        before = self.project.tree
        touch(self.root, "New.storyboard")
        self.assertEqual(len(self.project.files), 5)
        self.project.scan()
        self.assertEqual(len(self.project.files), 6)
        self.assertIsNot(self.project.tree, before)
        self.assertIn("New.storyboard", [c.name for c in self.project.tree.children])

    def test_contains_and_relpath(self):
        inside = os.path.join(self.root, "App", "Views", "Cell.xib")
        self.assertTrue(self.project.contains(inside))
        self.assertTrue(self.project.contains(self.root))
        self.assertFalse(self.project.contains(os.path.join(os.path.dirname(self.root), "elsewhere", "X.xib")))
        self.assertFalse(self.project.contains(self.root + "2/Main.storyboard"))       # sibling with the same prefix
        self.assertEqual(self.project.relpath(inside), os.path.join("App", "Views", "Cell.xib"))

    def test_file_cap(self):
        with mock.patch.object(project_module, "MAX_FILES", 2):
            p = Project.from_path(self.root).scan()
        self.assertEqual(len(p.files), 2)

    def test_empty_project(self):
        with tempfile.TemporaryDirectory() as t:
            p = Project.from_path(t).scan()
        self.assertEqual(p.files, [])
        self.assertEqual(p.tree.children, [])


class ExampleProjectTests(unittest.TestCase):
    def test_example_project(self):
        p = Project.from_path(PROJECT).scan()
        self.assertEqual(p.name, "MacApp")
        self.assertEqual(sorted(os.path.basename(f) for f in p.files),
                         ["Main.storyboard", "MainMenu.xib", "PreferencesWindow.xib"])
        self.assertEqual(names(p.tree), [("MacApp", True)])
        self.assertEqual(names(p.tree.children[0]), [("Base.lproj", True)])

    def test_xcodeproj_of_the_example(self):
        p = Project.from_path(os.path.join(PROJECT, "MacApp.xcodeproj"))
        self.assertEqual(os.path.realpath(p.root), os.path.realpath(PROJECT))


class DocumentTests(unittest.TestCase):
    def test_document_title_and_state(self):
        doc = Document("/a/b/Main.storyboard", object(), "/a", "images", "sources")
        self.assertEqual(doc.title, "Main.storyboard")
        self.assertIsNone(doc.scene)
        self.assertIsNone(doc.selected)

    def test_index_cache_scans_each_folder_once(self):
        cache = IndexCache()
        first = cache.get(PROJECT)
        self.assertIs(cache.get(PROJECT), first)
        images, sources = first
        self.assertEqual(sources.file_count, 5)
        with tempfile.TemporaryDirectory() as other:
            self.assertIsNot(cache.get(other), first)

    def test_peek_build_and_store(self):
        cache = IndexCache()
        self.assertIsNone(cache.peek(PROJECT))
        built = IndexCache.build(PROJECT)                  # a pure function: nothing is cached by it
        self.assertIsNone(cache.peek(PROJECT))
        self.assertIsNot(IndexCache.build(PROJECT), built)
        cache.store(PROJECT, built)
        self.assertIs(cache.peek(PROJECT), built)
        self.assertIs(cache.get(PROJECT), built)           # get() reuses what was stored

    def test_build_can_run_on_a_worker_thread(self):
        import threading
        result = {}
        worker = threading.Thread(target=lambda: result.setdefault("v", IndexCache.build(PROJECT)))
        worker.start()
        worker.join(30)
        images, sources = result["v"]
        self.assertEqual(sources.file_count, 5)
        self.assertTrue(images.best)

    def test_drop_forces_a_rescan(self):
        cache = IndexCache()
        first = cache.get(PROJECT)
        cache.drop("/not/cached")                    # harmless
        cache.drop(PROJECT)
        self.assertIsNot(cache.get(PROJECT), first)
        cache.drop()
        self.assertIsNot(cache.get(PROJECT), first)


if __name__ == "__main__":
    unittest.main()
