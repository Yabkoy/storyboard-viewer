"""Open documents (tabs) and the per-folder index cache that they share."""
import os

from .images import ImageIndex
from .sources import SourceIndex


class Document:
    """One open storyboard / xib: the parsed file plus its view state (scene, selection)."""

    def __init__(self, path, sb, root, images, sources):
        self.path = path
        self.sb = sb
        self.root = root                  # folder used for images and source files
        self.images = images
        self.sources = sources
        self.scene = None                 # the scene shown last
        self.selected = None              # the node selected last

    @property
    def title(self):
        return os.path.basename(self.path)


class IndexCache:
    """Image and source indexes per folder: documents of one project scan the folder only once."""

    def __init__(self):
        self._cache = {}

    def peek(self, root):
        """The cached ``(ImageIndex, SourceIndex)`` of a folder, or None when it was not scanned yet."""
        return self._cache.get(root)

    @staticmethod
    def build(root):
        """Scan a folder. Touches no shared state, so it may run on a worker thread."""
        images, sources = ImageIndex(), SourceIndex()
        images.scan(root)
        sources.scan(root)
        return images, sources

    def store(self, root, value):
        self._cache[root] = value

    def get(self, root):
        """The indexes of a folder (scanned on first use)."""
        value = self.peek(root)
        if value is None:
            value = self.build(root)
            self.store(root, value)
        return value

    def drop(self, root=None):
        """Forget one folder (or everything) so that the next ``get`` scans again."""
        if root is None:
            self._cache.clear()
        else:
            self._cache.pop(root, None)
