# Instalacja i uruchamianie storyboard-viewer

[English](INSTALL.md) · **Polski**

Poradnik krok po kroku dla **Windowsa**, **Linuxa** i **macOS**. Program to zwykły Python, więc potrzebujesz tylko Pythona,
tkintera (biblioteki okien dołączanej do Pythona) i Pillow (rysowanie).

- [Szybki start](#szybki-start)
- [Wymagania](#wymagania)
- [Pobranie kodu](#pobranie-kodu)
- [Windows](#windows) · [Linux](#linux) · [macOS](#macos)
- [Sprawdzenie, czy działa](#sprawdzenie-czy-działa)
- [Codzienne użycie](#codzienne-użycie)
- [Ustawienia, fonty i zmienne środowiskowe](#ustawienia-fonty-i-zmienne-środowiskowe)
- [Rozwiązywanie problemów](#rozwiązywanie-problemów)
- [Tryb bez okna, CI i WSL](#tryb-bez-okna-ci-i-wsl)
- [Aktualizacja i usunięcie](#aktualizacja-i-usunięcie)

## Szybki start

| | Windows | Linux (Debian / Ubuntu) | macOS |
|-|---------|-------------------------|-------|
| 1. Python + tkinter | instalator z [python.org](https://www.python.org/downloads/), zostaw zaznaczone **tcl/tk and IDLE** | `sudo apt install python3 python3-tk` | instalator z [python.org](https://www.python.org/downloads/) albo `brew install python python-tk` |
| 2. Pillow | `py -m pip install pillow` | `sudo apt install python3-pil` | `python3 -m pip install pillow` (w venv przy Homebrew) |
| 3. Uruchomienie | `scripts\run.bat Main.storyboard` | `./scripts/run.sh Main.storyboard` | `./scripts/run.sh Main.storyboard` |

Skrypty startowe (`scripts/run.sh`, `scripts/run.bat`) działają z dowolnego folderu, używają Twojego Pythona, jeśli ma już Pillow,
a w przeciwnym razie tworzą prywatne `.venv` obok kodu i instalują tam Pillow. Nic nie jest instalowane w całym systemie.

## Wymagania

| Co | Wersja | Po co |
|----|--------|-------|
| Python | 3.9 lub nowszy | sam program |
| tkinter | dołączony do Pythona (Tk 8.6) | okno. Niepotrzebny dla `--dump` i `--png` |
| Pillow | 10.1 lub nowszy | rysowanie interfejsu |
| Font TrueType | opcjonalnie | najbliższy dostępny krój jest wybierany automatycznie (zob. [fonty](#ustawienia-fonty-i-zmienne-środowiskowe)) |
| Folder Twojego projektu | opcjonalnie | włącza obrazki i **powiązanie ze źródłem** (plik i linia każdego outletu / akcji / segue) |

## Pobranie kodu

```bash
git clone https://github.com/<twoj-login>/storyboard-viewer.git
cd storyboard-viewer
```

albo pobierz ZIP, rozpakuj go i otwórz terminal w rozpakowanym folderze (tym, w którym leżą `src`, `scripts` i `examples`).
W całym poradniku `storyboard-viewer` to folder z kodem.

## Windows

Sprawdzone na Windows 10 i 11, z Pythonem z python.org. Używaj **PowerShella** lub **Wiersza polecenia**.

### 1. Instalacja Pythona z tkinterem

1. Pobierz instalator z <https://www.python.org/downloads/windows/> (albo wykonaj `winget install Python.Python.3.12`).
2. W instalatorze zostaw zaznaczone **tcl/tk and IDLE** (domyślnie jest) – to właśnie tkinter. Zaznacz **Add python.exe to PATH**,
   jeśli chcesz pisać `python`; launcher **`py`** instaluje się zawsze i jest używany poniżej.
3. Sprawdź:

   ```powershell
   py --version
   py -c "import tkinter; print('tkinter OK, Tk', tkinter.TkVersion)"
   ```

   Jeśli druga komenda zgłasza błąd, uruchom instalator ponownie, wybierz **Modify** i zaznacz *tcl/tk and IDLE*.

Python z Microsoft Store też działa i ma już tkintera.

### 2. Instalacja Pillow

```powershell
py -m pip install pillow
```

(Gdy nie masz uprawnień do zapisu w folderze Pythona: `py -m pip install --user pillow`.)

### 3. Uruchomienie – wybierz jeden sposób

**a) Skrypt startowy (najprościej).** Działa też, gdy przeciągniesz plik `.storyboard` lub `.xib` na `scripts\run.bat`:

```powershell
cd storyboard-viewer
scripts\run.bat examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

**b) Prosto z folderu, bez żadnej konfiguracji:**

```powershell
py src\storyboard_viewer examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

**c) Jako moduł** (`PYTHONPATH` ustawiasz raz na okno):

```powershell
$env:PYTHONPATH = "src"                       # PowerShell
py -m storyboard_viewer Main.storyboard
```

```bat
set PYTHONPATH=src                            & rem Wiersz polecenia
py -m storyboard_viewer Main.storyboard
```

**d) Zainstalowany jako komenda** (opcjonalnie):

```powershell
py -m pip install .
storyboard-viewer Main.storyboard             # jeśli folder Scripts Pythona jest w PATH, inaczej: py -m storyboard_viewer
```

Uwagi dla Windowsa:

- Ścieżki ze spacjami ujmij w cudzysłów: `scripts\run.bat "C:\Moje projekty\App\Main.storyboard"`.
- Program włącza **świadomość DPI**, więc okno jest ostre także przy skalowaniu ekranu 125 % / 150 %.
- Font okna to *Segoe UI*, a podgląd używa Segoe UI (lub Arial), dopóki nie zainstalujesz **Inter** albo nie ustawisz
  `STORYBOARD_VIEWER_FONT` (niżej).
- Ustawienia są w `%APPDATA%\storyboard-viewer\settings.json`.
- Jeśli konsola pokazuje `?` zamiast polskich liter, wpisz `chcp 65001` albo ustaw `PYTHONIOENCODING=utf-8`; program nigdy
  nie przewraca się na takich znakach.
- Dwuklik na pliku `.py` nic sensownego nie robi – użyj `run.bat` albo komend powyżej.

## Linux

### 1. Instalacja zależności

| Dystrybucja | Polecenie |
|-------------|-----------|
| Debian / Ubuntu / Mint | `sudo apt install python3 python3-tk python3-pil fontconfig` |
| Fedora | `sudo dnf install python3 python3-tkinter python3-pillow fontconfig` |
| Arch / Manjaro | `sudo pacman -S python tk python-pillow fontconfig` |
| openSUSE | `sudo zypper install python3 python3-tk python3-Pillow fontconfig` |
| Alpine | `sudo apk add python3 py3-tkinter py3-pillow fontconfig` |

Opcjonalnie, dla wyglądu bliższego macOS: font taki jak Inter (`sudo apt install fonts-inter` w Debianie / Ubuntu).

Wolisz nie ruszać pakietów systemowych? Zainstaluj z tabeli tylko Pythona i tkintera, a skrypt startowy utworzy
środowisko wirtualne z Pillow.

### 2. Uruchomienie

```bash
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

Inne sposoby (równoważne):

```bash
python3 src/storyboard_viewer Main.storyboard                 # prosto z folderu
PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard   # jako moduł
pip install . && storyboard-viewer Main.storyboard             # zainstalowany (w nowszych dystrybucjach użyj venv lub pipx)
```

`PYTHON=python3.12 ./scripts/run.sh …` wybiera inny interpreter.

### Uwagi dla Linuxa

- Działa na **X11 i Waylandzie** (przez XWayland). Nie są potrzebne żadne funkcje kompozytora.
- Ustawienia są w `~/.config/storyboard-viewer/settings.json` (lub `$XDG_CONFIG_HOME/…`).
- Język interfejsu wynika z `LC_ALL` / `LC_MESSAGES` / `LANGUAGE` / `LANG`; zmienisz go przez `--lang de` albo w Ustawieniach.
- Opcjonalny wpis w menu – zapisz jako `~/.local/share/applications/storyboard-viewer.desktop` i popraw ścieżkę:

  ```ini
  [Desktop Entry]
  Type=Application
  Name=Storyboard Viewer
  Exec=/home/ty/storyboard-viewer/scripts/run.sh %f
  Terminal=false
  Categories=Development;
  MimeType=application/xml;text/xml;
  ```

## macOS

### 1. Instalacja Pythona z tkinterem

Użyj **jednego** z poniższych. Nie używaj `/usr/bin/python3` z narzędzi wiersza poleceń Xcode – jest zlinkowany ze starym Tk 8.5,
który na obecnych wersjach macOS potrafi pokazać puste okno.

- **Instalator z python.org** (najprościej): <https://www.python.org/downloads/macos/>. Ma w środku Tk 8.6.
- **Homebrew**: `brew install python python-tk` (`python-tk` to moduł tkinter).

Sprawdź:

```bash
python3 --version
python3 -c "import tkinter; print('tkinter OK, Tk', tkinter.TkVersion)"
```

### 2. Uruchomienie

```bash
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

Przy pierwszym uruchomieniu skrypt tworzy `.venv` i instaluje Pillow, jeśli Twój Python jeszcze go nie ma. Aby użyć konkretnego Pythona:

```bash
PYTHON=/opt/homebrew/bin/python3 ./scripts/run.sh Main.storyboard      # Homebrew na Apple silicon
PYTHON=/usr/local/bin/python3 ./scripts/run.sh Main.storyboard         # python.org lub Homebrew na Intelu
```

Ręcznie, ze środowiskiem wirtualnym (zalecane przy Homebrew, który nie pozwala na `pip install` do swojego Pythona):

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install pillow
PYTHONPATH=src python -m storyboard_viewer Main.storyboard
```

### Uwagi dla macOS

- Skróty używają **⌘**: `⌘O` otwórz, `⌘,` ustawienia, `⌘+` / `⌘−` powiększenie, `⌘` + kółko myszy – zoom.
- Na ekranach Retina podgląd jest rysowany w rozdzielczości logicznej; naciśnij `⌘+` kilka razy (200 %), aby obraz był ostry.
- Font podglądu to Arial (albo Inter, gdy jest zainstalowany: `brew install --cask font-inter`). Systemowego fontu Apple *SF* Pillow
  nie potrafi użyć bezpośrednio; wskaż dowolny `.ttf` w `STORYBOARD_VIEWER_FONT`, jeśli chcesz inny krój.
- Ustawienia są w `~/Library/Application Support/storyboard-viewer/settings.json`.

## Sprawdzenie, czy działa

```bash
storyboard-viewer --version                 # albo: ./scripts/run.sh --version   /   scripts\run.bat --version
storyboard-viewer --list-themes
storyboard-viewer examples/MacApp/MacApp/Base.lproj/Main.storyboard --dump
```

`--dump` i `--png` nie potrzebują okna, więc to dobry pierwszy test nawet na serwerze. Potem otwórz okno:

```bash
storyboard-viewer examples/MacApp/MacApp/Base.lproj/Main.storyboard
```

Powinieneś zobaczyć drzewo scen po lewej, wyrenderowany interfejs pośrodku, a po prawej tabele połączeń z kolumnami **Plik** i **Linia**
oraz podgląd źródła. Zaznacz `button "Log In"`, a otworzy się źródło `loginTapped`. Otwórz czwartą scenę (*Application*), aby zobaczyć
**pasek menu**. Naciśnij `Ctrl+,` (`⌘,` na macOS), aby zmienić wygląd.

## Codzienne użycie

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard                  # storyboard
storyboard-viewer MyApp/Base.lproj/MainMenu.xib                     # xib, np. menu główne
storyboard-viewer Main.storyboard --project ~/Projects/MyApp        # folder z kodem i obrazkami
storyboard-viewer Main.storyboard --png scene.png --scene 1 --theme tahoe --appearance dark
storyboard-viewer MainMenu.xib --png menu.png --open-menu File
```

- Folder projektu jest wykrywany automatycznie (najbliższy folder nadrzędny z `.xcodeproj`, `.xcworkspace` lub `.xcassets`).
  Gdy brakuje obrazków albo linii źródła, otwórz swój projekt przyciskiem **Projekt…** (lub `--project`).
- **Otwórz…** otwiera jeden plik w zakładce; **Projekt…** otwiera projekt Xcode (`.xcodeproj` albo jego folder) i wypisuje jego storyboardy i xiby
  w panelu projektu – kliknij jeden, aby otworzyć go w zakładce.
- Cały wygląd (motyw, jasny / ciemny, akcent, ramka okna, język) jest w **Ustawieniach…**.
- Wszystkie funkcje i opcje opisuje główny [README](../README.pl.md).

## Ustawienia, fonty i zmienne środowiskowe

| System | Plik ustawień |
|--------|---------------|
| Windows | `%APPDATA%\storyboard-viewer\settings.json` |
| macOS | `~/Library/Application Support/storyboard-viewer/settings.json` |
| Linux | `~/.config/storyboard-viewer/settings.json` |

Ustawione `XDG_CONFIG_HOME` zastępuje folder bazowy w każdym systemie. Usuń plik, aby zresetować wszystkie ustawienia.

| Zmienna | Znaczenie |
|---------|-----------|
| `LC_ALL`, `LC_MESSAGES`, `LANGUAGE`, `LANG` | wyznaczają język interfejsu, gdy ustawiono *auto* |
| `XDG_CONFIG_HOME` | folder bazowy pliku ustawień |
| `STORYBOARD_VIEWER_FONT` | ścieżka do `.ttf` / `.otf` używanego do rysowania (zwykła waga) |
| `STORYBOARD_VIEWER_FONT_BOLD` | opcjonalny plik pogrubiony do pary (inaczej używany jest zwykły) |
| `PYTHONPATH` | `src`, gdy uruchamiasz moduł z folderu z kodem bez instalacji |
| `PYTHON` | interpreter używany przez `scripts/run.sh` |

**Fonty.** SF Pro nie istnieje poza platformami Apple, więc używany jest najbliższy dostępny krój: Inter, Segoe UI, Arial,
Helvetica Neue, Cantarell, Noto Sans, Liberation Sans lub DejaVu Sans – pierwszy znaleziony. Windows i macOS przeszukują zwykłe
systemowe i użytkownika foldery fontów; Linux pyta fontconfig. Gdy font nie ma symboli ⌘ ⇧ ⌥ ⌃, skróty menu są zapisywane jako `Cmd+Q`.

## Rozwiązywanie problemów

| Objaw | Przyczyna i rozwiązanie |
|-------|-------------------------|
| `No module named storyboard_viewer` | Nie jesteś w folderze z kodem albo nie ustawiono `PYTHONPATH` – użyj `scripts/run.sh` / `scripts\run.bat`, `python src/storyboard_viewer …` albo `PYTHONPATH=src python -m storyboard_viewer …`. Sprawdź pisownię: **viewer**. |
| `attempted relative import with no known parent package` | Stara kopia `__main__.py`. Zaktualizuj kod albo uruchom jako moduł: `-m storyboard_viewer`. |
| `No module named 'tkinter'` | Zainstaluj tkinter: Windows – uruchom instalator Pythona, *Modify*, zaznacz *tcl/tk and IDLE*; Debian / Ubuntu – `sudo apt install python3-tk`; Fedora – `python3-tkinter`; Arch – `tk`; macOS – Python z python.org albo `brew install python-tk`. |
| `No module named 'PIL'` | `py -m pip install pillow` (Windows), `python3 -m pip install pillow` (w venv) albo pozwól zrobić to `run.sh` / `run.bat`. |
| Puste lub wywracające się okno na macOS | Używasz starego `/usr/bin/python3` Apple (Tk 8.5). Użyj Pythona z python.org albo `python-tk` z Homebrew. |
| `externally-managed-environment` przy `pip` | Nowsze Pythony w Linuxie / Homebrew zabraniają pip w całym systemie. Użyj środowiska wirtualnego (`python3 -m venv .venv`) albo skryptów startowych. |
| Rozmyte okno na Windows | Program sam włącza świadomość DPI; upewnij się, że używasz aktualnego Pythona (3.9+). |
| Tekst wygląda prosto albo jest bardzo mały | Zainstaluj font taki jak Inter lub ustaw `STORYBOARD_VIEWER_FONT`; użyj przycisków powiększenia. |
| Skróty menu jako `Cmd+Q` zamiast `⌘Q` | Wybrany font nie ma glifu ⌘ – to nieszkodliwe; ustaw `STORYBOARD_VIEWER_FONT` na font, który go ma. |
| Brak obrazków w podglądzie / puste kolumny Plik i Linia | Nie znaleziono folderu projektu. Otwórz swój projekt Xcode przyciskiem **Projekt…** (lub `--project ŚCIEŻKA`). |
| Pasek stanu długo pokazuje *Indeksowanie …* | Bardzo duży folder jest skanowany w tle; okno nadal działa, a powiązania pojawią się po zakończeniu. Otwórz sam projekt Xcode (nie folder nadrzędny z wieloma projektami) przyciskiem **Projekt…**. |
| Podgląd źródła mówi *Żaden plik źródłowy … nie deklaruje klasy …* | Klasy zaznaczonego elementu nie ma w otwartym projekcie. Otwórz projekt Xcode, który ją zawiera, przyciskiem **Projekt…** (lub sprawdź `customClass` w Interface Builderze). |
| Interfejs w złym języku | Ustawienia → Język albo `--lang pl`. |
| Dziwne znaki w konsoli na Windows | `chcp 65001` albo ustaw `PYTHONIOENCODING=utf-8`. |
| Okno jest większe niż ekran | Zmaksymalizuj lub przesuń okno; podgląd się przewija. Dla mniejszych scen użyj przycisków powiększenia. |

## Tryb bez okna, CI i WSL

- `--dump` i `--png` nie potrzebują ani ekranu, ani tkintera – dla `--png` tylko Pillow. Działają na serwerach, w Dockerze i w CI.
- **WSL 2 w Windows 11** pokazuje okna Linuxa przez WSLg: `wsl --install`, potem wykonaj kroki z sekcji [Linux](#linux) wewnątrz WSL.
  Pliki Windowsa są pod `/mnt/c/...`.
- Przez SSH użyj `ssh -X` (przekazywanie X11) dla okna albo wyrenderuj `--png` i skopiuj obraz.

## Aktualizacja i usunięcie

- **Aktualizacja:** pobierz nowy kod (`git pull`) albo rozpakuj nowy ZIP na stary folder. Jeśli instalowałeś przez pip: `pip install -U .`.
- **Usunięcie:** skasuj folder z kodem (zawiera opcjonalne `.venv`), wykonaj `pip uninstall storyboard-viewer`, jeśli instalowałeś,
  i usuń [plik ustawień](#ustawienia-fonty-i-zmienne-środowiskowe).
