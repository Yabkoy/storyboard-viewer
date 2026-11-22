"""Locate the source code (Swift, Objective-C, ...) that an outlet, action or segue is connected to.

The index maps class names to the source files that declare them. For every connection of a storyboard
or xib the matching declaration is searched in those files:

* ``outlet`` / ``outletCollection`` -> ``@IBOutlet ... name`` in the class of the *owner* object,
* ``action``                        -> ``@IBAction func name`` / ``- (IBAction)name:`` in the class of the *target*,
* ``segue``                         -> the ``"identifier"`` string literal in the class of the source scene.

Each match is a :class:`SourceRef` (file, 1-based line). Files that are not found simply produce no reference.
"""
import os
import re
from dataclasses import dataclass

# implementation files come before headers, so ``Foo.m`` is preferred over ``Foo.h``
SOURCE_EXT = (".swift", ".m", ".mm", ".cs", ".java", ".kt", ".py", ".cpp", ".cc", ".c", ".hpp", ".h")
_RANK = {ext: i for i, ext in enumerate(SOURCE_EXT)}
SKIP_DIRS = {"Pods", "Carthage", "node_modules", "build", "DerivedData", "__pycache__", "venv", ".venv"}
MAX_FILES = 40000
MAX_BYTES = 2_000_000
MAX_REFS_PER_FILE = 4

_CLASS_RE = re.compile(
    r"^\s*(?:@\w+(?:\([^)]*\))?\s+)*"
    r"(?:(?:public|open|final|internal|private|fileprivate|abstract|partial|static|sealed)\s+)*"
    r"(?:class|extension)\s+(\w+)"
    r"|^\s*@(?:interface|implementation)\s+(\w+)")


@dataclass(frozen=True)
class SourceRef:
    path: str
    line: int          # 1-based
    text: str          # the stripped source line

    @property
    def name(self):
        return os.path.basename(self.path)


_DECLARATION = re.compile(r"\b(?:var|let)\b")


def _outlet_lines(lines, name):
    pat = re.compile(r"\bIBOutlet(?:Collection)?\b.*\b%s\b" % re.escape(name))
    var = re.compile(r"\b(?:var|let)\s+%s\b" % re.escape(name))
    found = []
    for i, line in enumerate(lines):
        # ``@IBOutlet weak var x`` on one line, or ``@IBOutlet`` alone on the previous line
        attribute_above = i > 0 and "IBOutlet" in lines[i - 1] and not _DECLARATION.search(lines[i - 1])
        if pat.search(line) or (var.search(line) and attribute_above):
            found.append(i + 1)
    return found


def _action_lines(lines, selector):
    name = (selector or "").split(":")[0]
    if not name:
        return []
    n = re.escape(name)
    pat = re.compile(r"\bfunc\s+%s\b|^\s*[-+]\s*\([^)]*\)\s*%s\b|\bdef\s+%s\b|\b(?:void|IBAction|fun|Task)\s+%s\b"
                     % (n, n, n, n))
    return [i + 1 for i, line in enumerate(lines) if pat.search(line)]


def _literal_lines(lines, text):
    pat = re.compile(r"""["']%s["']""" % re.escape(text))
    return [i + 1 for i, line in enumerate(lines) if pat.search(line)]


def _own_class(node):
    return node.el.get("customClass") if node is not None else None


def _inherited_class(node):
    """The nearest ``customClass`` of the node or of one of its ancestors (a button belongs to its controller)."""
    while node is not None:
        cls = node.el.get("customClass")
        if cls:
            return cls
        node = node.parent
    return None


class SourceIndex:
    """Index of source files below a project folder."""

    def __init__(self):
        self.root = None
        self.classes = {}          # class name -> [paths]
        self.file_count = 0
        self.by_file = {}          # path -> {line: [Conn]}  (filled by attach())
        self._lines = {}

    # ---- scanning
    def scan(self, root):
        self.root = root
        self.classes, self._lines, self.by_file, self.file_count = {}, {}, {}, 0
        seen = 0
        for dp, dns, fns in os.walk(root):
            dns[:] = sorted(d for d in dns if d not in SKIP_DIRS and not d.startswith("."))
            for fn in sorted(fns):
                ext = os.path.splitext(fn)[1].lower()
                if ext not in _RANK:
                    continue
                seen += 1
                if seen > MAX_FILES:
                    return
                path = os.path.join(dp, fn)
                lines = self._read(path)
                if lines is None:
                    continue
                self.file_count += 1
                for line in lines:
                    m = _CLASS_RE.match(line)
                    if m:
                        paths = self.classes.setdefault(m.group(1) or m.group(2), [])
                        if path not in paths:
                            paths.append(path)

    @staticmethod
    def _read(path):
        try:
            if os.path.getsize(path) > MAX_BYTES:
                return None
            with open(path, encoding="utf-8", errors="replace") as f:
                return f.read().splitlines()
        except OSError:
            return None

    def lines(self, path):
        """Lines of a source file (cached) or None when it cannot be read."""
        if path not in self._lines:
            self._lines[path] = self._read(path)
        return self._lines[path]

    def class_files(self, name):
        return sorted(self.classes.get(name, ()), key=lambda p: (_RANK[os.path.splitext(p)[1].lower()], p))

    # ---- locating connections
    def locate(self, conn):
        """All source references of a connection, best match first."""
        kind, el = conn.kind, conn.el
        if kind in ("outlet", "outletCollection"):
            cls, finder, key = _own_class(conn.owner), _outlet_lines, el.get("property")
        elif kind == "action":
            cls, finder, key = _own_class(conn.dest), _action_lines, el.get("selector")
        elif kind == "segue" and el.get("identifier"):
            cls, finder, key = _inherited_class(conn.owner), _literal_lines, el.get("identifier")
        else:
            return []
        if not cls or not key:
            return []
        refs = []
        for path in self.class_files(cls):
            lines = self.lines(path)
            if not lines:
                continue
            for ln in finder(lines, key)[:MAX_REFS_PER_FILE]:
                refs.append(SourceRef(path, ln, lines[ln - 1].strip()))
        return refs

    def attach(self, sb):
        """Fill ``conn.refs`` for every connection of the document. Returns the number of connections with a source."""
        self.by_file = {}
        sb.source_marks = self.by_file          # the document keeps its own view (indexes may be shared by several documents)
        linked = 0
        for node in sb.nodes.values():
            for conn in node.out:
                conn.refs = self.locate(conn)
                if conn.refs:
                    linked += 1
                for ref in conn.refs:
                    self.by_file.setdefault(ref.path, {}).setdefault(ref.line, []).append(conn)
        return linked
