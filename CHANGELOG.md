# Changelog

## 1.5.1
- **Fixed: the window froze (busy cursor) after choosing a file in the project panel.** Selecting a file opened it and then selected it in the
  same tree; Tk delivers `<<TreeviewSelect>>` *after* `selection_set` returned, so the handler answered its own event again and again. Handlers now
  ignore events about what is already shown, activating the active tab is a no-op, and an unchanged selection is not set again.
- **Fixed: no source references in project mode.** The endless refresh kept resetting the source viewer, so no element could be inspected.
- **Background indexing**: the project and the folder's images and sources are scanned on a worker thread. A tab opens at once, the status bar shows
  *Indexing …*, links and images appear when the scan is done; one scan is shared by all documents of a folder, a project scan can be superseded or
  cancelled, and a failing scan no longer breaks anything. No busy cursor is used any more.
- **The source viewer explains a missing source** (still indexing / class not in the project / declaration not found); Apple classes are not reported.
- A static test now fails when a class defines the same method twice (a stale copy of `close_project` had once silently overridden a newer one).

## 1.5.0
- **Tabs**: every opened storyboard / xib gets a tab in a new bar above the work area. Tabs remember their scene and selection; close
  with ×, middle click or `Ctrl+W`; `Ctrl+Tab` / `Ctrl+Shift+Tab` switch; opening an already open file just activates its tab.
- **Project panel**: **Project…** now opens an **Xcode project** (`.xcodeproj`, `.xcworkspace` or its folder). A separate panel lists the
  project's files **filtered to `.storyboard` and `.xib`**, with a name filter; clicking a file opens it in a tab. The scene tree of the
  active document is shown below it. (Before, **Project…** only chose a folder for images and sources.)
- The project folder is the root for images and source linking of all its documents; documents outside it keep their detected folder.
  Indexes are cached per folder and shared by the documents of a project.
- `--project` accepts a `.xcodeproj` / `.xcworkspace` / folder: it opens the project panel in the GUI and is the indexed folder for `--dump` / `--png`.
- New modules `project.py`, `document.py`, `tabbar.py`; the empty window shows a hint; 70 new tests.

## 1.4.0
- **Step-by-step guide for Windows, Linux and macOS**: `docs/INSTALL.md` (English) and `docs/INSTALL.pl.md` (Polish) – requirements,
  per-system installation, several ways to run, settings locations, environment variables, troubleshooting, headless / WSL use.
- **Start scripts**: `scripts/run.sh` (Linux, macOS) and `scripts/run.bat` (Windows) – use your Python or create a private `.venv` with Pillow.
- **Platform support**: the settings file lives in `%APPDATA%` (Windows), `~/Library/Application Support` (macOS) or `~/.config`
  (Linux); `⌘` shortcuts on macOS; Ctrl + wheel zoom everywhere; DPI awareness on Windows; Segoe UI / Arial / Helvetica fonts;
  `STORYBOARD_VIEWER_FONT` and `STORYBOARD_VIEWER_FONT_BOLD` to choose any typeface.
- Platform-specific "tkinter is missing" hints (Windows installer option, Homebrew, Linux packages), a Pillow hint without apt-only advice.
- The console never crashes on characters it cannot encode, and a closed pipe (`… --dump | head`) ends quietly.
- New module `osutil.py`; many new tests for all of the above.

## 1.3.0
- **Menu bar preview**: the main menu of a storyboard (*Application* scene) or of `MainMenu.xib` is drawn with the Apple logo, bold
  application name, titles and the open drop-down menu (separators, state marks, disabled items, key equivalents, cascading
  submenus) in every look and in light / dark mode. Stand-alone (context) menus are drawn as drop-downs.
- Selecting a menu or a menu item (tree or click) opens the menu; `--open-menu NAME` does the same for `--png`.
- Menu items take part in source linking, the File / Line columns, hover highlighting and `--dump` (`[Cmd+Q]`, `(separator)`).
- Examples: an *Application* scene, `MainMenu.xib` and `AppDelegate.swift` with the menu actions.
- New modules `menus.py` and `menubar.py`; the empty-scene message no longer mentions menus.

## 1.2.0
- **Source linking**: every outlet, action and segue is matched with the file and line that declares it (Swift, Objective-C,
  Java, Kotlin, C#, Python, C++). New `sources.py`, `--project` (alias `--assets`), `[File:line]` in `--dump`.
- **File** and **Line** columns in *All scene connections* and in the element table.
- **Source viewer** with line numbers and underlined connection lines.
- **Interactive highlighting**: hovering an element, a source line or a table row highlights the element, its connected elements,
  arrows, the matching source lines and a description in the status bar; clicking a source line selects its element.
- **Internationalisation**: English is now the default language; Polish, German, Spanish and French are included. Language is
  detected from the environment, selectable in Settings and with `--lang`. Documentation and code comments are in English
  (`README.pl.md` keeps a Polish version).
- The **Golden Gate** look was removed; the looks now run from Tiger to Tahoe.
- Sample data is in English; examples contain Swift and Objective-C sources.

## 1.1.0
- **`.xib` files**: macOS and iOS (windows, views, *File's Owner*, *First Responder*, outlets and actions) – in the GUI, `--dump` and `--png`.
- **Looks**: Tiger, Leopard / Snow Leopard, Lion – Mavericks, Yosemite – Catalina, Big Sur – Sequoia, Tahoe (Liquid Glass).
  Chosen in the new **Settings** window (`Ctrl+,`) or with `--theme`.
- **Dark mode** in every look (`--appearance dark`) and 8 accent colors (`--accent`).
- Settings are stored in `~/.config/storyboard-viewer/settings.json` (look, mode, accent, window frame, zoom).
- Refactoring: `painter.py` (drawing primitives), `themes.py`, `settings.py`; `--list-themes`.

## 1.0.0
- macOS-style renderer (Pillow): windows with a title bar, buttons, text fields, checkboxes / radios, pop-ups, segments, sliders,
  progress bars, `NSBox`, tables, light and dark mode.
- Images from `Assets.xcassets` and loose files (`@2x` / `@3x`, “dark” variants skipped).
- Correct AppKit coordinates (`y` from the bottom) and `action target=`.
- Connection panel: outlet, outletCollection, action, segue; double-click jumps to the target.
- CLI: `--dump`, `--png`, `--assets`, `--zoom`, `--dark`.
