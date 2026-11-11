"""Helpers for menus found in .storyboard / .xib files: the main menu bar, menu items and keyboard shortcuts."""
import base64

# (attribute of <modifierMask>, macOS glyph, ASCII name) in the order macOS prints them
MODIFIERS = (("control", "\u2303", "Ctrl"), ("option", "\u2325", "Opt"), ("shift", "\u21e7", "Shift"),
             ("command", "\u2318", "Cmd"))

SPECIAL_KEYS = {
    "\r": ("\u21a9", "Return"), "\n": ("\u21a9", "Return"), "\x7f": ("\u232b", "Delete"),
    "\uf728": ("\u2326", "Del"), "\t": ("\u21e5", "Tab"), "\x1b": ("\u238b", "Esc"), " ": ("Space", "Space"),
    "\uf700": ("\u2191", "Up"), "\uf701": ("\u2193", "Down"), "\uf702": ("\u2190", "Left"), "\uf703": ("\u2192", "Right"),
}
for _i in range(1, 13):
    SPECIAL_KEYS[chr(0xF703 + _i)] = ("F%d" % _i, "F%d" % _i)


def is_separator(item):
    return item.el.get("isSeparatorItem") == "YES"


def is_visible(item):
    """Hidden items and alternate items (shown only while a modifier key is held) are not drawn."""
    return item.el.get("hidden") != "YES" and item.el.get("alternate") != "YES"


def menu_items(menu):
    """The visible items of a menu node (separators included)."""
    return [c for c in menu.children if c.tag == "menuItem" and is_visible(c)
            and (is_separator(c) or (c.el.get("title") or ""))]


def submenu(item):
    """The submenu of a menu item, or None."""
    return next((c for c in item.children if c.tag == "menu"), None)


def is_main_menu(node):
    return node.tag == "menu" and (node.el.get("systemMenu") == "main" or node.el.get("key") == "mainMenu")


def is_standalone_menu(node):
    """A context / status menu defined on its own (not nested in a menu item and not attached to a view)."""
    if node.tag != "menu" or is_main_menu(node) or node.el.get("key") in ("submenu", "menu", "mainMenu"):
        return False
    p = node.parent
    while p is not None:
        if p.tag in ("menuItem", "menu") or p.frame:
            return False
        p = p.parent
    return True


def _iter(node):
    for ch in node.children:
        yield ch
        yield from _iter(ch)


def main_menus(scene):
    return [n for n in _iter(scene) if is_main_menu(n)]


def standalone_menus(scene):
    return [n for n in _iter(scene) if is_standalone_menu(n)]


def is_menu_node(node):
    return node.tag in ("menu", "menuItem")


def top_level_item(node):
    """For a menu item (at any depth) the item of the main menu bar it belongs to; otherwise None."""
    top = None
    while node is not None:
        if node.tag == "menuItem":
            top = node
        elif node.tag == "menu" and is_main_menu(node):
            return top
        node = node.parent
    return None


def shortcut_tokens(item):
    """[(glyph, ascii)] of the key equivalent, e.g. [("⇧", "Shift"), ("⌘", "Cmd"), ("Z", "Z")]; empty without one."""
    key = item.el.get("keyEquivalent")
    if not key:
        # special keys (Return, Delete ...) are stored as a base64 child element
        el = item.el.find("string[@key='keyEquivalent']")
        if el is not None and el.text:
            try:
                key = base64.b64decode(el.text.strip() + "==").decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                key = None
    if not key:
        return []
    mask = item.el.find("modifierMask[@key='keyEquivalentModifierMask']")
    tokens = [(glyph, name) for attr, glyph, name in MODIFIERS
              if (mask.get(attr) == "YES" if mask is not None else attr == "command")]
    glyph, name = SPECIAL_KEYS.get(key, (key.upper(), key.upper()))
    return tokens + [(glyph, name)]


def shortcut_text(item, ascii_only=True):
    """``Cmd+Shift+Z`` (or ``⇧⌘Z`` with ``ascii_only=False``); empty when the item has no key equivalent."""
    tokens = shortcut_tokens(item)
    if ascii_only:
        return "+".join(name for _, name in tokens)
    return "".join(glyph for glyph, _ in tokens)


def find_item(scene, title):
    """The first menu item of a scene whose title equals ``title`` (case-insensitive), or None."""
    wanted = (title or "").strip().lower()
    if not wanted:
        return None
    for n in _iter(scene):
        if n.tag == "menuItem" and (n.el.get("title") or "").strip().lower() == wanted:
            return n
    return None
