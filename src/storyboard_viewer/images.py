"""Wyszukiwanie i ladowanie obrazkow (Assets.xcassets i luzne pliki)."""
import os

try:
    from PIL import Image
except ImportError:  # Pillow opcjonalny dla trybu --dump
    Image = None

from .constants import IMG_EXT


class ImageIndex:
    SKIP = {"Pods", "Carthage", "node_modules", "build", "DerivedData", "__pycache__"}

    def __init__(self):
        self.best, self.cache, self.root = {}, {}, None

    @staticmethod
    def guess_root(sb_path):
        d = os.path.dirname(os.path.abspath(sb_path))
        if d.endswith(".lproj"):
            d = os.path.dirname(d)
        cur = d
        for _ in range(5):
            try:
                names = os.listdir(cur)
            except OSError:
                break
            if any(f.endswith((".xcodeproj", ".xcworkspace", ".xcassets")) for f in names):
                return cur
            par = os.path.dirname(cur)
            if par == cur:
                break
            cur = par
        return d

    def scan(self, root):
        self.root, self.best, self.cache = root, {}, {}
        n = 0
        for dp, dns, fns in os.walk(root):
            dns[:] = [x for x in dns if x not in self.SKIP and not x.startswith(".")]
            if ".appiconset" in dp:
                continue
            for fn in fns:
                stem, ext = os.path.splitext(fn)
                if ext.lower() not in IMG_EXT:
                    continue
                n += 1
                if n > 80000:
                    return
                scale = 2 if "@2x" in stem else 3 if "@3x" in stem else 1
                base = stem.replace("@2x", "").replace("@3x", "")
                setname = os.path.basename(dp)
                is_set = setname.endswith(".imageset")
                key = setname[:-9] if is_set else base
                score = {2: 3, 1: 2, 3: 1}[scale] - (10 if "dark" in (stem + setname).lower() else 0)
                path = os.path.join(dp, fn)
                for k in {key.lower(), base.lower()}:
                    if k not in self.best or score > self.best[k][0]:
                        self.best[k] = (score, path, scale)

    def path(self, name):
        ent = self._ent(name)
        return ent[1] if ent else None

    def _ent(self, name):
        if not name:
            return None
        k = name.lower()
        return self.best.get(k) or self.best.get(os.path.splitext(k)[0])

    def load(self, name):
        """-> (PIL RGBA, scale) albo None"""
        if not name or Image is None:
            return None
        k = name.lower()
        if k in self.cache:
            return self.cache[k]
        res = None
        ent = self._ent(name)
        if ent:
            try:
                im = Image.open(ent[1])
                im.load()
                res = (im.convert("RGBA"), ent[2])
            except Exception:
                res = None
        self.cache[k] = res
        return res
