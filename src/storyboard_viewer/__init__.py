"""storyboard-viewer: podglad plikow Xcode .storyboard w stylu macOS na Linuxie."""

__version__ = "1.0.0"

from .images import ImageIndex  # noqa: E402
from .model import Conn, Node, Storyboard  # noqa: E402

__all__ = ["Storyboard", "Node", "Conn", "ImageIndex", "__version__"]
