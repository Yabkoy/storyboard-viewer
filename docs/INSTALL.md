# Installing and running storyboard-viewer

**English** · [Polski](INSTALL.pl.md)

Step-by-step guides for **Windows**, **Linux** and **macOS**. The program is plain Python, so the only things you need are
Python, tkinter (the window toolkit that ships with Python) and Pillow (drawing).

- [Quick start](#quick-start)
- [Requirements](#requirements)
- [Get the code](#get-the-code)
- [Windows](#windows) · [Linux](#linux) · [macOS](#macos)
- [Check that it works](#check-that-it-works)
- [Using it day to day](#using-it-day-to-day)
- [Settings, fonts and environment variables](#settings-fonts-and-environment-variables)
- [Troubleshooting](#troubleshooting)
- [Headless use, CI and WSL](#headless-use-ci-and-wsl)
- [Updating and uninstalling](#updating-and-uninstalling)

## Quick start

| | Windows | Linux (Debian / Ubuntu) | macOS |
|-|---------|-------------------------|-------|
| 1. Python + tkinter | [python.org](https://www.python.org/downloads/) installer, keep **tcl/tk and IDLE** ticked | `sudo apt install python3 python3-tk` | [python.org](https://www.python.org/downloads/) installer, or `brew install python python-tk` |
| 2. Pillow | `py -m pip install pillow` | `sudo apt install python3-pil` | `python3 -m pip install pillow` (inside a venv with Homebrew) |
| 3. Run | `scripts\run.bat Main.storyboard` | `./scripts/run.sh Main.storyboard` | `./scripts/run.sh Main.storyboard` |

The start scripts (`scripts/run.sh`, `scripts/run.bat`) work from any folder, use your Python when it already has Pillow and
otherwise create a private `.venv` next to the code and install Pillow there. Nothing is installed system-wide.

## Requirements

| What | Version | Why |
|------|---------|-----|
| Python | 3.9 or newer | the program |
| tkinter | comes with Python (Tk 8.6) | the window. Not needed for `--dump` and `--png` |
| Pillow | 10.1 or newer | drawing the interface |
| A TrueType font | optional | the closest available typeface is chosen automatically (see [fonts](#settings-fonts-and-environment-variables)) |
| Your project folder | optional | enables images and **source linking** (file and line of every outlet / action / segue) |

## Get the code

```bash
git clone https://github.com/<your-login>/storyboard-viewer.git
cd storyboard-viewer
```

or download the ZIP, unpack it and open a terminal in the unpacked folder (the one that contains `src`, `scripts` and `examples`).
Throughout this guide `storyboard-viewer` is the folder with the code.

## Windows

Tested layout: Windows 10 and 11, Python from python.org. Use **PowerShell** or **Command Prompt**.

### 1. Install Python with tkinter

1. Download the installer from <https://www.python.org/downloads/windows/> (or run `winget install Python.Python.3.12`).
2. In the installer keep **tcl/tk and IDLE** ticked (it is on by default) – that is tkinter. Tick **Add python.exe to PATH**
   if you want to type `python`; the **`py`** launcher is installed in any case and is used below.
3. Check it:

   ```powershell
   py --version
   py -c "import tkinter; print('tkinter OK, Tk', tkinter.TkVersion)"
   ```

   If the second line fails, run the installer again, choose **Modify** and tick *tcl/tk and IDLE*.

The Python from the Microsoft Store works as well and already contains tkinter.

### 2. Install Pillow

```powershell
py -m pip install pillow
```

(Use `py -m pip install --user pillow` if you have no permission to write to the Python folder.)

### 3. Run it – pick one way

**a) The start script (easiest).** It also works when you drop a `.storyboard` or `.xib` file onto `scripts\run.bat`:

```powershell
cd storyboard-viewer
scripts\run.bat examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

**b) Straight from the folder, no setup:**

```powershell
py src\storyboard_viewer examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

**c) As a module** (set `PYTHONPATH` once per window):

```powershell
$env:PYTHONPATH = "src"                       # PowerShell
py -m storyboard_viewer Main.storyboard
```

```bat
set PYTHONPATH=src                            & rem Command Prompt
py -m storyboard_viewer Main.storyboard
```

**d) Installed as a command** (optional):

```powershell
py -m pip install .
storyboard-viewer Main.storyboard             # if Python's Scripts folder is on PATH, otherwise: py -m storyboard_viewer
```

Notes for Windows:

- Quote paths with spaces: `scripts\run.bat "C:\My Projects\App\Main.storyboard"`.
- The program turns on **DPI awareness**, so the window stays sharp on displays scaled to 125 % / 150 %.
- The interface font is *Segoe UI* and the preview uses Segoe UI (or Arial) unless you install **Inter** or set
  `STORYBOARD_VIEWER_FONT` (see below).
- Settings are stored in `%APPDATA%\storyboard-viewer\settings.json`.
- If a console shows `?` instead of accented letters, run `chcp 65001` or set `PYTHONIOENCODING=utf-8`; the program never crashes
  on such characters.
- Double-clicking a `.py` file does nothing useful – use `run.bat` or the commands above.

## Linux

### 1. Install the dependencies

| Distribution | Command |
|--------------|---------|
| Debian / Ubuntu / Mint | `sudo apt install python3 python3-tk python3-pil fontconfig` |
| Fedora | `sudo dnf install python3 python3-tkinter python3-pillow fontconfig` |
| Arch / Manjaro | `sudo pacman -S python tk python-pillow fontconfig` |
| openSUSE | `sudo zypper install python3 python3-tk python3-Pillow fontconfig` |
| Alpine | `sudo apk add python3 py3-tkinter py3-pillow fontconfig` |

Optional, for a look closer to macOS: a font such as Inter (`sudo apt install fonts-inter` on Debian / Ubuntu).

Prefer not to touch system packages? Install only Python and tkinter from the table and let the start script create a
virtual environment with Pillow.

### 2. Run it

```bash
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

Other ways (all equivalent):

```bash
python3 src/storyboard_viewer Main.storyboard                 # straight from the folder
PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard   # as a module
pip install . && storyboard-viewer Main.storyboard             # installed (use a venv or pipx on newer distributions)
```

`PYTHON=python3.12 ./scripts/run.sh …` selects another interpreter.

### Notes for Linux

- Works on **X11 and Wayland** (through XWayland). No compositor features are needed.
- Settings are stored in `~/.config/storyboard-viewer/settings.json` (or `$XDG_CONFIG_HOME/…`).
- The interface language follows `LC_ALL` / `LC_MESSAGES` / `LANGUAGE` / `LANG`; override it with `--lang de` or in Settings.
- Optional menu entry – save as `~/.local/share/applications/storyboard-viewer.desktop` and fix the path:

  ```ini
  [Desktop Entry]
  Type=Application
  Name=Storyboard Viewer
  Exec=/home/you/storyboard-viewer/scripts/run.sh %f
  Terminal=false
  Categories=Development;
  MimeType=application/xml;text/xml;
  ```

## macOS

### 1. Install Python with tkinter

Use **one** of these. Do not use `/usr/bin/python3` from the Xcode command line tools – it links an old Tk 8.5 that can show a
blank window on current macOS versions.

- **python.org installer** (simplest): download it from <https://www.python.org/downloads/macos/>. It includes Tk 8.6.
- **Homebrew**: `brew install python python-tk` (the `python-tk` part is the tkinter module).

Check it:

```bash
python3 --version
python3 -c "import tkinter; print('tkinter OK, Tk', tkinter.TkVersion)"
```

### 2. Run it

```bash
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

The first run creates `.venv` and installs Pillow automatically when your Python does not have it yet. To use a specific Python:

```bash
PYTHON=/opt/homebrew/bin/python3 ./scripts/run.sh Main.storyboard      # Homebrew on Apple silicon
PYTHON=/usr/local/bin/python3 ./scripts/run.sh Main.storyboard         # python.org or Homebrew on Intel
```

By hand, with a virtual environment (recommended with Homebrew, which does not allow `pip install` into its Python):

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install pillow
PYTHONPATH=src python -m storyboard_viewer Main.storyboard
```

### Notes for macOS

- Shortcuts use **⌘**: `⌘O` open, `⌘,` settings, `⌘+` / `⌘−` zoom, `⌘` + scroll wheel zoom.
- On Retina displays the preview is drawn at the logical resolution; press `⌘+` a few times (200 %) for a crisp image.
- The preview font is Arial (or Inter when installed: `brew install --cask font-inter`). The Apple system font *SF* cannot be used
  by Pillow directly; point `STORYBOARD_VIEWER_FONT` at any `.ttf` if you want another typeface.
- Settings are stored in `~/Library/Application Support/storyboard-viewer/settings.json`.

## Check that it works

```bash
storyboard-viewer --version                 # or: ./scripts/run.sh --version   /   scripts\run.bat --version
storyboard-viewer --list-themes
storyboard-viewer examples/MacApp/MacApp/Base.lproj/Main.storyboard --dump
```

`--dump` and `--png` need no window, so they are a good first test even on a server. Then open the window:

```bash
storyboard-viewer examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

You should see the tree of scenes on the left, the rendered interface in the middle and – on the right – the connection tables
with **File** and **Line** columns and the source viewer. Select the `button "Log In"` and the source of `loginTapped` opens.
Open the fourth scene (*Application*) to see the **menu bar**. Press `Ctrl+,` (`⌘,` on macOS) for the look settings.

## Using it day to day

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard                  # a storyboard
storyboard-viewer MyApp/Base.lproj/MainMenu.xib                     # a xib, e.g. the main menu
storyboard-viewer Main.storyboard --project ~/Projects/MyApp        # choose the folder with sources and images
storyboard-viewer Main.storyboard --png scene.png --scene 1 --theme tahoe --appearance dark
storyboard-viewer MainMenu.xib --png menu.png --open-menu File
```

- **Open…** opens one file in a tab; **Project…** opens an Xcode project (the `.xcodeproj` or its folder) and lists its storyboards and xibs in the
  project panel – click one to open it in a tab.
- Without a project the folder is detected automatically (the nearest parent folder with an `.xcodeproj`, `.xcworkspace` or `.xcassets`).
  If images or source lines are missing, open your project with **Project…** (or `--project`).
- Everything about the look (theme, light / dark, accent, window frame, language) is in **Settings…**.
- See the main [README](../README.md) for all features and options.

## Settings, fonts and environment variables

| Platform | Settings file |
|----------|---------------|
| Windows | `%APPDATA%\storyboard-viewer\settings.json` |
| macOS | `~/Library/Application Support/storyboard-viewer/settings.json` |
| Linux | `~/.config/storyboard-viewer/settings.json` |

`XDG_CONFIG_HOME`, when set, replaces the base folder on every platform. Delete the file to reset all settings.

| Variable | Meaning |
|----------|---------|
| `LC_ALL`, `LC_MESSAGES`, `LANGUAGE`, `LANG` | decide the interface language when it is set to *auto* |
| `XDG_CONFIG_HOME` | base folder of the settings file |
| `STORYBOARD_VIEWER_FONT` | path to a `.ttf` / `.otf` used for drawing (regular weight) |
| `STORYBOARD_VIEWER_FONT_BOLD` | optional bold file that goes with it (otherwise the regular one is used) |
| `PYTHONPATH` | `src` when you run the module from the code folder without installing |
| `PYTHON` | interpreter used by `scripts/run.sh` |

**Fonts.** SF Pro does not exist outside Apple platforms, so the closest available typeface is used: Inter, Segoe UI, Arial,
Helvetica Neue, Cantarell, Noto Sans, Liberation Sans or DejaVu Sans, whichever is found first. Windows and macOS look in the usual
system and user font folders; Linux asks fontconfig. When the font has no ⌘ ⇧ ⌥ ⌃ symbols, menu shortcuts are written as
`Cmd+Q`.

## Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| `No module named storyboard_viewer` | You are not in the code folder or `PYTHONPATH` is not set – use `scripts/run.sh` / `scripts\run.bat`, `python src/storyboard_viewer …`, or `PYTHONPATH=src python -m storyboard_viewer …`. Check the spelling: **viewer**. |
| `attempted relative import with no known parent package` | Old copy of `__main__.py`. Update the code, or run it as a module with `-m storyboard_viewer`. |
| `No module named 'tkinter'` | Install tkinter: Windows – re-run the Python installer, *Modify*, tick *tcl/tk and IDLE*; Debian / Ubuntu – `sudo apt install python3-tk`; Fedora – `python3-tkinter`; Arch – `tk`; macOS – python.org Python or `brew install python-tk`. |
| `No module named 'PIL'` | `py -m pip install pillow` (Windows), `python3 -m pip install pillow` (in a venv), or let `run.sh` / `run.bat` do it. |
| Blank or crashing window on macOS | You are using Apple's old `/usr/bin/python3` (Tk 8.5). Use python.org Python or Homebrew `python-tk`. |
| `externally-managed-environment` when running `pip` | Newer Linux / Homebrew Pythons forbid system-wide pip. Use a virtual environment (`python3 -m venv .venv`) or the start scripts. |
| Blurry window on Windows | The program enables DPI awareness itself; make sure you run it with a current Python (3.9+). |
| Text looks plain or very small | Install a font such as Inter or set `STORYBOARD_VIEWER_FONT`; use the zoom buttons. |
| Menu shortcuts shown as `Cmd+Q` instead of `⌘Q` | The chosen font has no ⌘ glyph – harmless; set `STORYBOARD_VIEWER_FONT` to a font that has it. |
| No images in the preview / empty File and Line columns | The project folder was not found. Open your Xcode project with **Project…** (or `--project PATH`). |
| The status bar says *Indexing …* for a long time | A very big folder is being scanned in the background; the window stays usable and links appear when it is done. Open the Xcode project itself (not a parent folder with many projects) with **Project…**. |
| The source viewer says *No source file declares the class …* | The class of the selected element is not inside the opened project. Open the Xcode project that contains it with **Project…** (or check the `customClass` in Interface Builder). |
| Interface in the wrong language | Settings → Language, or `--lang en`. |
| Strange characters in the console on Windows | `chcp 65001`, or set `PYTHONIOENCODING=utf-8`. |
| The window is larger than my screen | Maximize or move it; the preview scrolls. Use the zoom buttons for smaller scenes. |

## Headless use, CI and WSL

- `--dump` and `--png` need neither a display nor tkinter – only Pillow for `--png`. They run on servers, in Docker and in CI.
- **WSL 2 on Windows 11** shows Linux windows through WSLg: `wsl --install`, then follow the [Linux](#linux) steps inside WSL.
  Your Windows files are under `/mnt/c/...`.
- Over SSH use `ssh -X` (X11 forwarding) for the window, or render with `--png` and copy the picture.

## Updating and uninstalling

- **Update:** pull the new code (`git pull`) or unpack the new ZIP over the old folder. If you installed with pip: `pip install -U .`.
- **Uninstall:** delete the code folder (it contains the optional `.venv`), run `pip uninstall storyboard-viewer` if you installed
  it, and delete the [settings file](#settings-fonts-and-environment-variables).
