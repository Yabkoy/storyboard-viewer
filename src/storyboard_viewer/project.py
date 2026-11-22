"""Xcode projects: find the storyboard and xib files of a project (the data behind the project panel)."""
import os
from dataclasses import dataclass, field

IB_EXTENSIONS = (".storyboard", ".xib")                       # Interface Builder source files
PROJECT_SUFFIXES = (".xcodeproj", ".xcworkspace")
SKIP_DIRS = {"Pods", "Carthage", "node_modules", "build", "DerivedData", "__pycache__", "venv", ".venv"}
SKIP_SUFFIXES = (".xcodeproj", ".xcworkspace", ".xcassets", ".xcframework", ".framework", ".app", ".bundle")
MAX_FILES = 20000                                              # storyboard / xib files listed at most
MAX_VISITED = 300000                                           # directory entries looked at at most


@dataclass
class ProjectItem:
    """A node of the project tree: a folder (with children) or a storyboard / xib file."""
    name: str
    path: str
    is_dir: bool
    children: list = field(default_factory=list)


class Project:
    """An Xcode project: its folder plus the list of its ``.storyboard`` / ``.xib`` files."""

    def __init__(self, root, name, project_file=None):
        self.root = root                 # the folder that contains the project (sources and images live below it)
        self.name = name
        self.project_file = project_file     # the .xcodeproj / .xcworkspace, when known
        self.files = []
        self._tree = None

    @classmethod
    def from_path(cls, path):
        """Accepts a ``.xcodeproj`` / ``.xcworkspace`` (folder or file), a ``project.pbxproj`` or a plain folder.

        Raises ``ValueError`` when ``path`` is none of those.
        """
        path = os.path.abspath(os.path.expanduser(path))
        base = os.path.basename(path)
        if base == "project.pbxproj" and os.path.isfile(path):
            bundle = os.path.dirname(path)
            return cls(os.path.dirname(bundle), os.path.splitext(os.path.basename(bundle))[0], bundle)
        if base.lower().endswith(PROJECT_SUFFIXES):
            if not os.path.exists(path):
                raise ValueError("Not found: %s" % path)
            return cls(os.path.dirname(path), os.path.splitext(base)[0], path)
        if os.path.isdir(path):
            found = sorted((n for n in os.listdir(path) if n.lower().endswith(PROJECT_SUFFIXES)),
                           key=lambda n: (not n.lower().endswith(".xcodeproj"), n.lower()))
            if found:
                return cls(path, os.path.splitext(found[0])[0], os.path.join(path, found[0]))
            return cls(path, base or path, None)
        raise ValueError("Not an Xcode project or a folder: %s" % path)

    # ---- scanning
    def scan(self):
        """(Re)read the project folder; only ``.storyboard`` and ``.xib`` files are collected."""
        files, visited = [], 0
        for dp, dns, fns in os.walk(self.root):
            dns[:] = sorted((d for d in dns if d not in SKIP_DIRS and not d.startswith(".")
                             and not d.lower().endswith(SKIP_SUFFIXES)), key=str.lower)
            for fn in sorted(fns, key=str.lower):
                visited += 1
                if fn.lower().endswith(IB_EXTENSIONS):
                    files.append(os.path.join(dp, fn))
            if visited > MAX_VISITED or len(files) >= MAX_FILES:
                break
        self.files = files[:MAX_FILES]
        self._tree = None
        return self

    # ---- tree
    def _build(self, files):
        root = ProjectItem(self.name, self.root, True)
        folders = {self.root: root}
        for path in files:
            parts = os.path.relpath(path, self.root).split(os.sep)
            node, current = root, self.root
            for part in parts[:-1]:
                current = os.path.join(current, part)
                if current not in folders:
                    folders[current] = ProjectItem(part, current, True)
                    node.children.append(folders[current])
                node = folders[current]
            node.children.append(ProjectItem(parts[-1], path, False))

        def order(item):
            item.children.sort(key=lambda c: (not c.is_dir, c.name.lower()))
            for child in item.children:
                order(child)

        order(root)
        return root

    @property
    def tree(self):
        """Folders (only those that lead to a file) and files, folders first."""
        if self._tree is None:
            self._tree = self._build(self.files)
        return self._tree

    def filter(self, query):
        """The tree restricted to files whose name contains ``query`` (case-insensitive)."""
        q = (query or "").strip().lower()
        if not q:
            return self.tree
        return self._build([f for f in self.files if q in os.path.basename(f).lower()])

    # ---- helpers
    def contains(self, path):
        """True when ``path`` lies inside the project folder."""
        root, target = os.path.normcase(os.path.abspath(self.root)), os.path.normcase(os.path.abspath(path))
        try:
            return os.path.commonpath([root, target]) == root
        except ValueError:                      # different drives on Windows
            return False

    def relpath(self, path):
        return os.path.relpath(path, self.root)


def project_folder(path):
    """The folder to index for images and sources when the user points at a project or a plain folder."""
    try:
        return Project.from_path(path).root
    except ValueError:
        return path
