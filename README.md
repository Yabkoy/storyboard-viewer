# storyboard-viewer

**English** · [Polski](README.pl.md)

Preview Xcode **`.storyboard` and `.xib`** files on Linux – in a macOS look, in **six looks from Aqua (Mac OS X Tiger) to
Liquid Glass (macOS Tahoe)**, in light and dark mode, with the interface in **five languages**.

It shows what the interface looks like, **which images it uses**, **what every control is connected to** (outlets, actions,
segues) and – when your source code is around – **the exact file and line of every connection**, with a source viewer that
reacts to the mouse. Built for porting macOS / iOS apps to Linux, where Interface Builder does not exist.

| Theme | Light | Dark |
|---|:---:|:---:|
| **Aqua – Mac OS X Tiger**<br>macOS 10.4<br>`--theme tiger` | <img src="docs/themes/tiger-light.png" width="330"> | <img src="docs/themes/tiger-dark.png" width="330"> |
| **Leopard / Snow Leopard**<br>macOS 10.5–10.6<br>`--theme leopard` | <img src="docs/themes/leopard-light.png" width="330"> | <img src="docs/themes/leopard-dark.png" width="330"> |
| **Lion – Mavericks**<br>macOS 10.7–10.9<br>`--theme lion` | <img src="docs/themes/lion-light.png" width="330"> | <img src="docs/themes/lion-dark.png" width="330"> |
| **Yosemite – Catalina**<br>macOS 10.10–10.15<br>`--theme yosemite` | <img src="docs/themes/yosemite-light.png" width="330"> | <img src="docs/themes/yosemite-dark.png" width="330"> |
| **Big Sur – Sequoia**<br>macOS 11–15<br>`--theme bigsur` | <img src="docs/themes/bigsur-light.png" width="330"> | <img src="docs/themes/bigsur-dark.png" width="330"> |
| **Tahoe – Liquid Glass**<br>macOS 26<br>`--theme tahoe` | <img src="docs/themes/tahoe-light.png" width="330"> | <img src="docs/themes/tahoe-dark.png" width="330"> |

*The same scene from `examples/MacApp`, rendered with `storyboard-viewer --png … --theme <id> [--appearance dark]`.*

## Features

- **Storyboards and XIBs.** `.storyboard` (many scenes) and `.xib` (windows, views, *File's Owner*, *First Responder*) – macOS and iOS.
- **Projects and tabs.** **Project…** opens an Xcode project in its own panel that lists only its storyboards and xibs (with a filter);
  every opened file gets a tab in a bar above the work area. See [Projects and tabs](#projects-and-tabs).
- **Source linking.** Every outlet, action and segue is matched with the line of code that declares it
  (Swift, Objective-C, and also Java / Kotlin / C# / Python / C++ methods). The connection tables have **File** and **Line** columns,
  and a **source viewer** shows the file with all connection lines underlined.
- **Interactive highlighting.** Hover over an element in the view – or over a line of code, or a row of a connection table – and
  the element, its connected elements, the arrows between them, the matching source lines and a description of the
  connections are highlighted. Click a source line to select its element.
- **Six looks** selectable in **Settings** (`Ctrl+,`), previewed live:

  | Id | Look | Traits |
  |----|------|--------|
  | `tiger` | Aqua – Mac OS X Tiger (10.4) | gel capsule buttons, pinstriped window background, glossy window lights, blue-striped tables |
  | `leopard` | Leopard / Snow Leopard (10.5–10.6) | unified gray title bar, gel buttons, smooth background |
  | `lion` | Lion – Mavericks (10.7–10.9) | flattened gradients instead of gel, small-radius buttons, glossy lights |
  | `yosemite` | Yosemite – Catalina (10.10–10.15) | flat design: white buttons with a thin border, flat window lights |
  | `bigsur` | Big Sur – Sequoia (11–15) | rounded controls with a soft shadow *(default)* |
  | `tahoe` | Tahoe – Liquid Glass (26) | tall capsule-shaped “glass” controls, strongly rounded windows |

- **Menu bar preview.** The system menu bar from a `.storyboard` (the *Application* scene) or from `MainMenu.xib` is drawn like on a
  Mac – Apple logo, the application name in bold, the menu titles – together with the open drop-down menu: separators, ✓ / – state
  marks, disabled items, key equivalents (⇧⌘Z), cascading submenus. Select a menu or an item in the tree – or click a title in the
  preview – to open it. Menu items take part in source linking and hover highlighting like any other control.
- **Light and dark mode** for every look and **8 accent colors**. Settings are remembered between runs.
- **Five interface languages**: English (default), Polski, Deutsch, Español, Français – chosen automatically from your
  system locale or in Settings. Everything is translated: window, dialogs, `--help` and messages.
- **Images** from `Assets.xcassets` and loose files, scaled like in Xcode (`proportionallyDown`, `scaleAspectFit`, ...).
- **Correct coordinates**: AppKit (`y` from the bottom of the parent) and iOS (from the top).
- **Windows, Linux and macOS**: native shortcuts (`Ctrl` / `⌘`), DPI awareness on Windows, system fonts of every platform, start scripts and a
  [step-by-step guide](docs/INSTALL.md).
- Headless modes: `--dump` (text, including `[File.swift:line]`) and `--png` (render to a file) – handy in scripts and CI.

![XIB in the Tahoe look](docs/xib-tahoe.png)

*A `.xib` file (the preferences window from `examples/`) in the Tahoe look.*

## Menu bar

Scenes that contain a main menu (`<menu systemMenu="main">` – in a storyboard it is the *Application* scene, in a xib usually
`MainMenu.xib`) are drawn as a little desktop with the **menu bar** and the **open menu**. Stand-alone menus (for example a context
menu defined in a `.xib`) are drawn as drop-downs.

| Tiger | Lion | Big Sur |
|:-:|:-:|:-:|
| <img src="docs/menus/tiger-light.png" width="330"> | <img src="docs/menus/lion-light.png" width="330"> | <img src="docs/menus/bigsur-light.png" width="330"> |
| **Leopard** | **Yosemite** | **Tahoe** |
| <img src="docs/menus/leopard-light.png" width="330"> | <img src="docs/menus/yosemite-light.png" width="330"> | <img src="docs/menus/tahoe-light.png" width="330"> |

| Cascading submenus (Big Sur) | Dark mode (Tahoe) |
|:-:|:-:|
| <img src="docs/menus/bigsur-cascade.png" width="400"> | <img src="docs/menus/tahoe-dark.png" width="400"> |

- **Opening a menu:** select a menu or a menu item in the scene tree (or click a title in the preview). Selecting an item of a
  submenu opens the whole cascade down to it; the selected item is highlighted. Without a selection the application menu is open.
  From the command line use `--open-menu NAME` (for example `--open-menu File`, or the title of any nested item).
- **What is drawn:** the Apple logo, the application name in bold, titles, drop-down panels with separators, ✓ / – state marks,
  disabled items (`enabled="NO"`), key equivalents (`⌘N`, `⇧⌘Z`, `⌥⌘H`, `⌃⌘F`) and arrows for submenus. Hidden and
  alternate items are skipped.
- **Look:** every look has its own bar and panel – an Aqua gradient bar with blue selection (Tiger, Leopard), a gray one (Lion),
  a flat translucent bar (Yosemite), rounded translucent panels with an inset accent selection (Big Sur) and a glass bar with
  capsule selection (Tahoe), in light and dark mode.
- **Connections:** menu items with an action (`<action selector=… target=…>`) get the orange outline, the hover highlighting and
  the **File / Line** of the method just like buttons do – for example `Preferences…` → `AppDelegate.swift:showPreferences`.
  Items that send an action to the *First Responder* (`terminate:`, `copy:` …) have no source, as the method is provided by AppKit.
- The tree shows `menuItem "Quit My App" [Cmd+Q]` and `menuItem (separator)`; `--dump` prints the same.

## Projects and tabs

- **Tabs.** Every storyboard or xib you open gets a **tab** in the bar above the work area. A tab remembers its scene and its
  selection, so you can compare files side by side without losing your place. Click a tab to switch, **×** (or a middle click,
  or `Ctrl+W`) closes it, `Ctrl+Tab` / `Ctrl+Shift+Tab` cycle through the tabs. Opening a file that is already open simply brings its tab
  to the front. (On macOS the shortcuts use `⌘` instead of `Ctrl`, except for `Ctrl+Tab`.)
- **Open…** opens a single storyboard or xib in a new tab.
- **Project…** (`Ctrl+Shift+O`) opens an **Xcode project**: choose the `.xcodeproj` (or `.xcworkspace`) or the folder that contains it.
  The **project panel** on the left lists the project's files **filtered to `.storyboard` and `.xib` only** – folders appear only when
  they lead to such a file, folders first, sorted by name. Click a file to open it in a tab; type in **Filter** to narrow the list by file
  name. The panel is separate from the **scene tree** of the active document, which sits below it.
- The project folder is also where images and source code are looked up, so every document of the project shows its images and gets
  **File / Line** links. Documents that are not part of the project keep working with the folder detected around them.
  **×** next to the project name closes the project (the tabs stay open).
- From the command line `--project PATH` (a `.xcodeproj`, `.xcworkspace` or a folder) opens the project panel, and a file name opens a tab:
  `storyboard-viewer MyApp/Main.storyboard --project MyApp.xcodeproj`.
- **Big projects stay responsive.** The project and the folder's images and sources are scanned on a background thread: a tab opens at once,
  the status bar shows *Indexing …*, and images and **File / Line** links appear as soon as the scan finishes.
- Skipped when listing a project: `Pods`, `Carthage`, `node_modules`, `build`, `DerivedData`, hidden folders, `*.xcassets`,
  `*.framework`, `*.xcframework`, `*.app`, `*.bundle`, compiled `.storyboardc` / `.nib` files.

## The window

```
┌ Open…  Project…  − 100% +  ☑ Connections  Settings…   Big Sur – Sequoia · Light ──── Images: 1 · Source files: 5 ┐
├ Main.storyboard × │ MainMenu.xib × │ PreferencesWindow.xib ×  ◄── tabs of the open documents ──────────────────────┤
├─────────────┬─────────────────────────────────┬───────────────────────────────────────────────────────────────┤
│ MacApp · 3  │                                 │ [Selected element] [All scene connections]                     │
│ Filter: ___ │                                 │  Element │ Type │ Property/event │ Target │ File │ Line        │
│  ▾ MacApp   │      rendered scene             │  button  │ action │ touchUpInside │ … :: loginTapped: │ … │ 16  │
│   ▾ Base…   │  (hover = highlight)            ├───────────────────────────────────────────────────────────────┤
│     Main…   │                                 │ Source: MainViewController.swift · line 16                     │
│     Pref…   │                                 │   7  @IBOutlet weak var loginField: NSTextField!  (underlined) │
│ Scenes      │                                 │  16  @IBAction func loginTapped(_ sender: Any) {  (underlined) │
│  Scene: …   │                                 │                                                                │
│   view …    │                                 │                                                                │
├─────────────┴─────────────────────────────────┴───────────────────────────────────────────────────────────────┤
│ status bar: description of the hovered connection(s) with [File:line]                                          │
└────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Top:** the toolbar and, under it, the **tab bar** with the open documents.
- **Left, top:** the **project panel** (Xcode project, filter, only storyboards and xibs). **Left, bottom:** the **scene tree** of the active
  document (`↔` marks elements with connections).
- **Middle:** the rendered scene. Orange dashed outlines mark elements that have connections (toggle: *Connections*).
  Select an element: blue outline, **green** = what it points at, **purple** = who points at it. Hover: **yellow** outlines and
  arrows between the connected elements.
- **Right, top:** *Selected element* (details and all of its connections) and *All scene connections*. Both tables have
  **File** and **Line** columns. Click a row to open its source, double-click to jump to the element.
- **Right, bottom:** the **source viewer** – line numbers, every line that holds a connection of this document is underlined.
- **Bottom:** a status bar with a description of whatever you are hovering over.

### Source linking

Open your Xcode project with **Project…** (or `--project PATH`): its folder is where images and source code are looked up. Without
a project the folder is detected: the nearest parent of the file that contains an `.xcodeproj`, `.xcworkspace` or `.xcassets`. Source files are indexed (class name → files), then every
connection is searched in the class that owns it:

| Connection | Searched in | Pattern |
|------------|-------------|---------|
| `outlet` / `outletCollection` | class of the *owner* object (`customClass`) | `@IBOutlet … name` (Swift, one line or the attribute on the line above), `IBOutlet … *name;` (Objective-C) |
| `action` | class of the *target* (`destination` in iOS, `target` in macOS) | `func name`, `- (IBAction)name:`, `def name`, `void name`, `fun name` |
| `segue` with an `identifier` | class of the nearest view controller | the `"identifier"` string literal |

- When an element has connections but no source line is found, the **source viewer says why** instead of staying empty: the project is still
  being indexed; the class is not in the opened project (open the right one with **Project…**); or the class was found but the declaration
  of the outlet / action / segue was not. Apple classes (`NSResponder`, `UIViewController` …) need no source and are not reported.
- Objective-C: the implementation (`.m`) is preferred over the header (`.h`); the header line is kept as a second reference.
- Properties inherited from system classes (`window`, `delegate` of a text field, …) and relationship segues have no source – they
  simply show empty cells.
- Skipped: `Pods`, `Carthage`, `node_modules`, `build`, `DerivedData`, hidden folders, files over 2 MB (at most 40 000 files).

## Installation

Requirements: Python ≥ 3.9, **tkinter** (window) and **Pillow ≥ 10.1** (drawing) – on **Windows, Linux and macOS**.
The full step-by-step guide with troubleshooting is **[docs/INSTALL.md](docs/INSTALL.md)**.

| | Windows | Linux (Debian / Ubuntu) | macOS |
|-|---------|-------------------------|-------|
| Python + tkinter | [python.org](https://www.python.org/downloads/) installer (keep *tcl/tk and IDLE*) | `sudo apt install python3 python3-tk` | python.org installer or `brew install python python-tk` |
| Pillow | `py -m pip install pillow` | `sudo apt install python3-pil` | `python3 -m pip install pillow` (in a venv) |
| Run | `scripts\run.bat Main.storyboard` | `./scripts/run.sh Main.storyboard` | `./scripts/run.sh Main.storyboard` |

```bash
git clone https://github.com/<your-login>/storyboard-viewer.git
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard      # Windows: scripts\run.bat examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

The start scripts work from any folder; they use your Python when it has Pillow and otherwise create a private `.venv` with it.
Other ways to run (no installation needed):

```bash
python3 src/storyboard_viewer Main.storyboard                  # Windows: py src\storyboard_viewer Main.storyboard
PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard    # as a module
pip install . && storyboard-viewer Main.storyboard             # installed as a command (use a venv or pipx)
```

> **Fonts.** SF Pro does not exist outside Apple platforms, so the closest available typeface is used (Inter, Segoe UI, Arial,
> Cantarell, Noto Sans … DejaVu Sans). The closer to SF, the more faithful the look – install Inter, or point
> `STORYBOARD_VIEWER_FONT` at any `.ttf`.

## Usage

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard             # open the window
storyboard-viewer PreferencesWindow.xib                        # XIBs too
storyboard-viewer Main.storyboard --project ~/Projects/MyApp   # open the Xcode project (panel) and a file (tab)

storyboard-viewer --list-themes                                # the available looks
storyboard-viewer Main.storyboard --dump                       # view tree + connections as text
storyboard-viewer Main.storyboard --png scene.png --scene 1 --zoom 2 \
                  --theme tiger --appearance dark --accent graphite
storyboard-viewer --lang de Main.storyboard                    # another interface language
```

| Option | Meaning |
|--------|---------|
| `--project DIR` (`--assets`) | folder with source code and images (default: detected from the file location) |
| `--dump` | print scenes, views and connections as text, no GUI; `[File:line]` marks the source line |
| `--png FILE` | render a scene to PNG, no GUI |
| `--scene N` | scene number for `--png` (starting at 0; a `.xib` has a single scene) |
| `--zoom X` | zoom for `--png` |
| `--theme ID` | look for `--png`: `tiger`, `leopard`, `lion`, `yosemite`, `bigsur` (default), `tahoe` |
| `--appearance light\|dark` | light or dark mode for `--png` (`--dark` is a shortcut) |
| `--accent NAME` | accent color for `--png`: blue, purple, pink, red, orange, yellow, green, graphite |
| `--no-chrome` | no macOS window frame for `--png` |
| `--open-menu NAME` | menu or menu item to show open for `--png` (for example `File`) |
| `--list-themes` | list the looks and exit |
| `--lang CODE` | interface language: `auto`, `en`, `pl`, `de`, `es`, `fr` |

Example `--dump` output:

```
Scene: viewController (MainViewController) "My App"
  viewController (MainViewController) "My App"
    -> outlet loginField -> textField "jdoe"  [MainViewController.swift:7]
    -> outlet loginButton -> button "Log In"  [MainViewController.swift:8]
    view  frame=(0, 0, 760, 460)
      ...
      button "Log In"  frame=(650, 416, 96, 32)
        -> action  -> viewController (MainViewController) "My App"  ::  loginTapped:  [MainViewController.swift:16]
        -> segue/show identifier=toHome -> viewController (HomeViewController)  [MainViewController.swift:17]
```

### Settings

The **Settings…** button (or `Ctrl+,`) opens a window where you can change – with an instant effect – the look, light / dark mode,
accent color, the macOS window frame (automatic / always / never), the connection outlines and the **language**.
They are stored in `~/.config/storyboard-viewer/settings.json` on Linux, `~/Library/Application Support/storyboard-viewer/settings.json` on macOS
and `%APPDATA%\storyboard-viewer\settings.json` on Windows (`$XDG_CONFIG_HOME` overrides the base folder on every platform):

```json
{
  "theme": "tahoe",
  "appearance": "dark",
  "accent": "blue",
  "chrome": null,
  "zoom": 1.0,
  "show_connections": true,
  "language": "auto"
}
```

A broken file or unknown values are ignored (the defaults are used), so the settings can never stop the program from starting.
A theme that no longer exists (for example from an older version) falls back to the default look.

### Languages

The interface language is `auto` by default: it follows `LC_ALL` / `LC_MESSAGES` / `LANGUAGE` / `LANG` and falls back to English.
Available: **English**, **Polski**, **Deutsch**, **Español**, **Français**. Change it in *Settings → Language* (the window is rebuilt
immediately) or with `--lang`.

To add a language, create `src/storyboard_viewer/locales/<code>.py` with a `STRINGS` dict that has **exactly the same keys** as
`locales/en.py` and register the code in `LANGUAGES` (`i18n.py`). The test-suite checks that every catalog has the same keys and the
same `{placeholders}` as the English one.

## How it works

```
 .storyboard / .xib (XML)
        │  model.py        parser: scenes → nodes (Node) → connections (Conn)
        ▼
 Storyboard ── ImageIndex (images.py: scan Assets.xcassets)
        │  ── SourceIndex (sources.py: class → files, connection → file:line)
        │  renderer.py     coordinate system → controls (d_button, d_tableView …)
        │  menus.py / menubar.py   menu structure, shortcuts → menu bar and drop-downs
        │  painter.py      theme-aware primitives: gel, gradient, glass, window lights, pinstripe
        │  themes.py       6 looks: metrics + light/dark palettes;  style.py: colors and accents
        ▼                  (drawn at 2–3× scale, then LANCZOS = smooth edges)
  PNG image + hit boxes ──► gui.py (tkinter: tree, preview, tables, settings) + sourceview.py (code viewer)
                       └──► cli.py (--png / --dump);  i18n.py + locales/ (translations);  settings.py
```

1. **Parser (`model.py`)** reads the XML and builds a tree of `Node`s (every element with an `id`). A `.storyboard` has one scene
   per `<scene>`; in a `.xib` all objects of `<objects>` form a single scene (*File's Owner* and friends are ordinary nodes with outlets).
   Cells (`textFieldCell`, `buttonCell` …) are not nodes – their attributes are available through `Node.attr()` / `Node.text()`.
2. **Coordinates.** macOS stores `rect` with the origin in the *bottom-left* corner of the parent, iOS in the top-left. The parser
   converts everything to a top-left system, except for children of *flipped* views (e.g. `NSTableView`). A window uses `contentRect`.
3. **Connections.** `outlet` / `outletCollection` (property → object), `action` (event → selector on `destination` in iOS or
   `target` in macOS) and `segue`. References are resolved in both directions (`Node.out` and `Node.inc`).
4. **Sources.** `SourceIndex` maps class names to files and locates each connection (`Conn.refs`, best match in `Conn.src`).
5. **Images.** `ImageIndex` picks the `@2x` file from `*.imageset` and skips “dark” variants. When a file is missing, a placeholder
   is drawn and the details panel tells you what is missing.
6. **Looks.** A `Theme` describes the *style* (`gel` / `grad` / `flat` / `modern` / `glass`), metrics (button height, window
   radius, title bar, window lights …) and palette overrides. Every control is drawn through shared primitives
   (`Painter.face`, `check_box`, `traffic_lights` …), so a new look is one entry in `themes.py`.

### Supported controls

| Family | Elements |
|--------|----------|
| Text | `textField` / `label` (plain label and bezeled field), `searchField`, `datePicker` |
| Buttons | push (also the default one), check, radio, disclosure, help, square / inline, buttons with an image or system icon |
| Choice | `popUpButton`, `comboBox`, `segmentedControl`, `tabView`, `slider`, `stepper`, `switch`, `colorWell` |
| Progress | `progressIndicator` (bar, also the striped Aqua one, and spinner) |
| Containers | `box` (also a separator), `scrollView`, `tableView` / `outlineView` with a header, `visualEffectView`, `view`, `stackView` |
| Images | `imageView` (from a file or a placeholder) |
| Menus | the main menu bar and drop-down menus (separators, state marks, disabled items, shortcuts, cascading submenus) |
| Other | any other view is drawn as an outlined placeholder with its type name |

## Limitations

- **The looks are approximations** of the real systems (shapes, proportions, colors), not pixel-exact copies. Tahoe follows the
  publicly described Liquid Glass design (taller capsule controls, strongly rounded windows).
- **Dark mode in the older looks** (Tiger – High Sierra) is a “what it would look like” variant – those systems had no dark mode
  (it arrived in macOS 10.14 Mojave).
- The frames stored in the file are used; **Auto Layout is not solved**.
- Source linking is text based (regular expressions, no real parsing): unusual declarations, selectors with several arguments in
  Swift or generated code may not be found.
- No vector images (PDF / SVG), SF Symbols or named colors from the asset catalog (standard system colors work).
- Menus: the Apple menu itself is provided by the system, so only the logo is drawn; items that macOS adds at run time (the list of
  windows, recent documents, Services entries), status-bar icons and the notch are not shown. When the system font has no
  ⌘ ⇧ ⌥ ⌃ symbols the shortcuts are written as `Cmd+Q`.
- Compiled `.nib` files are not supported, only the source `.storyboard` and `.xib`.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
python tools/make_gallery.py      # refresh the screenshots in docs/
```

```
src/storyboard_viewer/
├── cli.py          # argparse, --dump / --png / --theme / --lang, starts the GUI
├── constants.py    # XML tag lists and mappings
├── fonts.py        # system font selection (fontconfig)
├── gui.py          # tkinter window + settings dialog
├── i18n.py         # t(), language detection and selection
├── osutil.py       # platform helpers: config folder, shortcut key, DPI awareness, install hints
├── images.py       # ImageIndex: Assets scan and image loading
├── locales/        # en.py (reference), pl.py, de.py, es.py, fr.py
├── menubar.py      # drawing of the menu bar and drop-down menus (mixin of the Renderer)
├── menus.py        # menu helpers: main menu, items, key equivalents, finding items
├── document.py     # Document (one tab) and IndexCache (indexes shared by the documents of a folder)
├── model.py        # Node, Conn, Storyboard (.storyboard and .xib parser)
├── painter.py      # theme-aware drawing primitives (Pillow)
├── project.py      # Project: an Xcode project and its storyboard / xib files (project panel data)
├── renderer.py     # Renderer: scene layout and the d_<tag> controls
├── settings.py     # Settings: load/save ~/.config/storyboard-viewer/settings.json
├── sourceview.py   # source code viewer widget (line numbers, underline, hover)
├── sources.py      # SourceIndex: classes → files, connections → file:line
├── style.py        # palette (look × mode × accent), colors and fonts from the XML
├── tabbar.py       # the tab strip of the open documents
└── themes.py       # definitions of the 6 looks and the accents
tests/              # unittest (run through pytest), 370+ tests
examples/MacApp/    # sample macOS project: storyboard, XIB, Swift and Objective-C sources, images
scripts/            # run.sh (Linux, macOS) and run.bat (Windows) start scripts
tools/              # screenshot generator
docs/               # INSTALL guides (EN, PL) and screenshots for the README
```

The tests cover: the parser (coordinates, connections, macOS and iOS `.xib`), colors / fonts / looks, settings (saving, broken files,
validation), the image index, **the source index (Swift, Objective-C, other languages, ranking, limits)**, the renderer (sizes, hit
boxes, images, **every look × mode**, differences between looks, pinstripe, window radii, window lights, accents, **menu bar and drop-downs**), the CLI
(including `--lang`), **translations (identical keys and placeholders in every language)**, and a GUI test on tkinter mocks
(**tabs, project panel and its filter, File / Line columns, source viewer, hover in all directions, menu bar selection**, settings dialog, language switching) that runs without a display.

A new control is a method `d_<tag>(self, n, b)` in `Renderer`; a new look is an entry in `THEMES`; a new language is a file in `locales/`.

## License

[MIT](LICENSE)
