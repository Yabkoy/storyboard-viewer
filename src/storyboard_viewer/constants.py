"""Constants shared by the whole package."""

IGNORE = {
    "connections", "constraints", "constraint",
    "outlet", "outletCollection", "action", "segue",
    "userDefinedRuntimeAttributes", "userDefinedRuntimeAttribute",
}
CONN_TAGS = ("outlet", "outletCollection", "action", "segue")
# AppKit views with a flipped coordinate system (y=0 at the top): their children are not flipped again
FLIPPED = {"tableView", "outlineView", "tableHeaderView", "clipView", "textView", "collectionView"}
SKIP_SUBTREE = {"tableColumn"}          # cell prototypes are not drawn
VIEWISH = {"view", "customView"}
CONTAINERS = {"view", "customView", "clipView", "stackView", "splitView", "tableCellView",
              "tableRowView", "tableViewCell", "tableViewCellContentView", "collectionViewCell",
              "collectionViewCellContentView", "collectionView", "textView"}
NOOP = {"scroller", "tableCornerView", "scrollView_"}
META = {"system": 13, "systemBold": 13, "smallSystem": 11, "smallSystemBold": 11, "miniSystem": 9,
        "label": 10, "menu": 14, "message": 11, "toolTip": 11, "controlContent": 13,
        "palette": 12, "titleBar": 13, "menuBar": 14, "cellTitle": 13}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".webp"}
