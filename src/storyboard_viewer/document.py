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

    def get(self, root):
        if root not in self._cache:
            images, sources = ImageIndex(), SourceIndex()
            images.scan(root)
            sources.scan(root)
            self._cache[root] = (images, sources)
        return self._cache[root]

    def drop(self, root=None):
        """Forget one folder (or everything) so that the next ``get`` scans again."""
        if root is None:
            self._cache.clear()
        else:
            self._cache.pop(root, None)
