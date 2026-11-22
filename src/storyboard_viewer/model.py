"""Document model: nodes (views), connections and the parser for .storyboard / .xib files."""
import os
import xml.etree.ElementTree as ET

from .constants import CONN_TAGS, FLIPPED, IGNORE
from .i18n import t
from .menus import is_separator, shortcut_text


class Node:
    def __init__(self, el, parent, scene, mac=False):
        self.el, self.parent, self.scene = el, parent, scene
        self.children, self.out, self.inc = [], [], []
        self.id = el.get("id") or el.get("sceneID")
        self.iid = None
        self.custom_title = None      # (translation key, name) for scene nodes
        self._cell = None
        self.frame = None
        self.abs = (0.0, 0.0)
        base = parent.org if parent else (0.0, 0.0)
        pch = parent.cont_h if parent else 0.0
        self.cont_h = pch
        is_win = el.tag == "window"
        r = el.find("rect[@key='frame']")
        if r is None and is_win:
            r = el.find("rect[@key='contentRect']")
        if r is not None:
            try:
                x, y, w, h = (float(r.get(k, 0)) for k in ("x", "y", "width", "height"))
                if is_win:
                    x = y = 0.0
                elif mac and pch > 0 and parent.tag not in FLIPPED:
                    y = pch - y - h          # AppKit: the origin is the bottom-left corner
                self.frame = (x, y, w, h)
                self.abs = (base[0] + x, base[1] + y)
                self.cont_h = h
            except ValueError:
                pass
        self.org = self.abs if self.frame else base

    @property
    def tag(self):
        return self.el.tag

    def cell(self):
        if self._cell is None:
            self._cell = False
            for ch in self.el:
                if ch.get("key") == "cell":
                    self._cell = ch
                    break
        return None if self._cell is False else self._cell

    def attr(self, name):
        v = self.el.get(name)
        if v is None and self.cell() is not None:
            v = self.cell().get(name)
        return v

    def text(self):
        for src in (self.el, self.cell()):
            if src is None:
                continue
            for k in ("text", "title", "stringValue"):
                if src.get(k):
                    return src.get(k)
        st = self.el.find("state[@key='normal']")
        if st is not None and st.get("title"):
            return st.get("title")
        s = self.el.find("string[@key='text']")
        if s is not None and s.text:
            return s.text.strip()
        return ""

    def placeholder(self):
        return self.attr("placeholder") or self.attr("placeholderString") or ""

    def image_name(self):
        for src in (self.el, self.cell()):
            if src is not None and src.get("image"):
                return src.get("image")
        st = self.el.find("state[@key='normal']")
        if st is not None and st.get("image"):
            return st.get("image")
        return None

    def title(self):
        if self.custom_title:
            key, name = self.custom_title
            return t(key, name=name)
        e = self.el
        s = e.tag
        if e.get("customClass"):
            s += " (%s)" % e.get("customClass")
        label = self.text() or e.get("userLabel") or ""
        if label:
            s += ' "%s"' % label.replace("\n", " ")[:40]
        if e.tag == "menuItem":
            if is_separator(self):
                s += " (separator)"
            elif shortcut_text(self):
                s += " [%s]" % shortcut_text(self)
        return s


class Conn:
    def __init__(self, owner, el):
        self.owner, self.el, self.kind = owner, el, el.tag
        # iOS: destination=, macOS (action): target=
        self.dest_id = el.get("destination") or el.get("target")
        self.dest = None
        self.refs = []                # SourceRef list, filled by SourceIndex.attach()

    @property
    def src(self):
        """The best source reference (file + line) or None."""
        return self.refs[0] if self.refs else None

    def type_name(self):
        return "segue/" + (self.el.get("kind") or "?") if self.kind == "segue" else self.kind

    def detail(self):
        e = self.el
        if self.kind == "action":
            return e.get("eventType") or ""
        if self.kind in ("outlet", "outletCollection"):
            return e.get("property") or ""
        parts = []
        for k in ("identifier", "relationship", "unwindAction", "customClass"):
            if e.get(k):
                parts.append("%s=%s" % (k, e.get(k)))
        return " ".join(parts)

    def target(self):
        d = self.dest.title() if self.dest else "(id: %s)" % self.dest_id
        if self.kind == "action":
            d += "  ::  " + (self.el.get("selector") or "?")
        return d


class Storyboard:
    def __init__(self, path):
        self.path = os.path.abspath(path)
        root = ET.parse(path).getroot()
        self.is_mac = "CocoaTouch" not in (root.get("type") or "")
        self.nodes, self.scenes, self.res = {}, [], {}
        self.source_marks = {}        # path -> {line: [Conn]}, filled by SourceIndex.attach()
        res = root.find("resources")
        if res is not None:
            for im in res.iter("image"):
                if im.get("name"):
                    self.res[im.get("name")] = im.attrib
        scenes_el = root.find("scenes")
        objects_el = root.find("objects")
        # a .xib has no <scenes>: all top-level objects form a single "scene"
        self.kind = "xib" if (scenes_el is None and objects_el is not None) else "storyboard"
        if self.kind == "xib":
            sn = Node(objects_el, None, None, self.is_mac)
            sn.id = "__xib__"
            sn.scene = sn
            sn.custom_title = ("xib.title", os.path.basename(path))
            self.scenes.append(sn)
            self.nodes[sn.id] = sn
            self._walk(objects_el, sn, sn)
        for sc in (scenes_el if scenes_el is not None else []):
            if sc.tag != "scene":
                continue
            sn = Node(sc, None, None, self.is_mac)
            sn.scene = sn
            self.scenes.append(sn)
            self.nodes[sn.id] = sn
            self._walk(sc, sn, sn)
            first = next((c for c in sn.children if c.tag != "placeholder"), None)
            sn.custom_title = ("scene.title", first.title() if first else "?")
        for n in list(self.nodes.values()):
            cs = n.el.find("connections")
            if cs is None:
                continue
            for ce in cs:
                if ce.tag in CONN_TAGS:
                    c = Conn(n, ce)
                    c.dest = self.nodes.get(c.dest_id)
                    n.out.append(c)
                    if c.dest is not None:
                        c.dest.inc.append(c)

    def _walk(self, el, parent, scene):
        for ch in el:
            if ch.tag in IGNORE:
                continue
            if ch.get("id") and ch.get("key") not in ("cell", "headerCell", "dataCell"):
                n = Node(ch, parent, scene, self.is_mac)
                parent.children.append(n)
                self.nodes[n.id] = n
                self._walk(ch, n, scene)
            else:
                self._walk(ch, parent, scene)

    def image_pts(self, name):
        a = self.res.get(name)
        try:
            return float(a["width"]), float(a["height"])
        except (TypeError, KeyError, ValueError):
            return None

    @staticmethod
    def iter_nodes(n):
        for ch in n.children:
            yield ch
            yield from Storyboard.iter_nodes(ch)
