"""Static guards for mistakes that are easy to make when a module is patched many times."""
import ast
import collections
import os
import unittest

from support import ROOT

PACKAGE = os.path.join(ROOT, "src", "storyboard_viewer")


def modules():
    for name in sorted(os.listdir(PACKAGE)):
        if name.endswith(".py"):
            path = os.path.join(PACKAGE, name)
            with open(path, encoding="utf-8") as f:
                yield name, ast.parse(f.read(), path)


class DuplicateDefinitionTests(unittest.TestCase):
    def test_no_class_defines_a_method_twice(self):
        """A second ``def`` silently replaces the first one - exactly how a stale copy once survived a refactoring."""
        offenders = []
        for name, tree in modules():
            for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
                seen = collections.Counter(
                    f.name for f in cls.body
                    if isinstance(f, ast.FunctionDef) and not any(isinstance(d, ast.Attribute) for d in f.decorator_list))
                offenders += ["%s:%s.%s" % (name, cls.name, k) for k, v in seen.items() if v > 1]
        self.assertEqual(offenders, [])

    def test_no_module_defines_a_function_twice(self):
        offenders = []
        for name, tree in modules():
            seen = collections.Counter(f.name for f in tree.body if isinstance(f, (ast.FunctionDef, ast.ClassDef)))
            offenders += ["%s:%s" % (name, k) for k, v in seen.items() if v > 1]
        self.assertEqual(offenders, [])

    def test_every_gui_callback_exists(self):
        """Names bound to buttons and events (``self.something``) must be real methods of the class."""
        tree = dict(modules())["gui.py"]
        app = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "App")
        methods = {f.name for f in app.body if isinstance(f, ast.FunctionDef)}
        assigned = {t.attr for n in ast.walk(app) if isinstance(n, ast.Assign) for t in n.targets
                    if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "self"}
        callbacks = {n.attr for call in ast.walk(app) if isinstance(call, ast.Call)
                     for kw in call.keywords if kw.arg == "command"
                     for n in ast.walk(kw.value) if isinstance(n, ast.Attribute)
                     and isinstance(n.value, ast.Name) and n.value.id == "self"}
        self.assertEqual(sorted(a for a in callbacks if a not in methods and a not in assigned), [])
        called = {n.func.attr for n in ast.walk(app) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                  and isinstance(n.func.value, ast.Name) and n.func.value.id == "self"}
        self.assertEqual(sorted(c for c in called if c not in methods and c not in assigned), [])


if __name__ == "__main__":
    unittest.main()
