# Changelog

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
