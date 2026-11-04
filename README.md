# storyboard-viewer

Podgląd plików **Xcode `.storyboard`** na Linuxie – w stylu macOS.
Pokazuje, jak wygląda interfejs, **jakie obrazki są użyte** i **do czego (i jak) podłączona jest każda kontrolka**:
outlety, akcje (`target` → selektor), segue. Powstało przy przepisywaniu aplikacji z macOS/iOS na Linuxa,
gdzie nie ma Interface Buildera.

| Jasny | Ciemny |
|:-----:|:------:|
| ![jasny](docs/screenshot-light.png) | ![ciemny](docs/screenshot-dark.png) |

*Sceny wyrenderowane poleceniem `storyboard-viewer --png` z przykładowego projektu `examples/MacApp`.*

## Funkcje

- **Wygląd macOS (Big Sur+)**: okna z paskiem tytułu i „semaforem", cienie, przyciski (w tym domyślny w kolorze akcentu),
  checkboxy, radio, pop-upy, segmenty, suwaki, paski postępu, spinner, pole wyszukiwania, `NSBox`, tabele z nagłówkiem.
- **Tryb jasny i ciemny** oraz zoom (przyciski, `Ctrl +/−`, `Ctrl` + kółko myszy).
- **Obrazki** z `Assets.xcassets` i luźnych plików; skalowanie jak w Xcode (`proportionallyDown`, `scaleAspectFit` itd.).
- **Połączenia**: po kliknięciu kontrolki widać jej `outlet`, `outletCollection`, `action` i `segue`
  (wychodzące i przychodzące). Dwuklik na wierszu skacze do elementu docelowego, także do innej sceny.
  Na podglądzie cele są zaznaczane zieloną, a źródła fioletową ramką ze strzałką.
- **Poprawne współrzędne AppKit** (`y` liczone od dołu rodzica) oraz iOS (od góry).
- Tryby bez GUI: `--dump` (tekst) i `--png` (render do pliku) – wygodne w skryptach i CI.

## Instalacja

Wymagania: Python ≥ 3.9, **tkinter** (okno) i **Pillow** (rysowanie).

```bash
# Debian / Ubuntu
sudo apt install python3-tk python3-pil fontconfig
# Fedora:  sudo dnf install python3-tkinter python3-pillow
# Arch:    sudo pacman -S tk python-pillow

git clone https://github.com/<twoj-login>/storyboard-viewer.git
cd storyboard-viewer
pip install .            # albo: pipx install .   /   pip install -e ".[dev]"  (do developmentu)
```

Bez instalacji też zadziała: `PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard`.

> **Fonty.** SF Pro nie istnieje na Linuxie, więc program wybiera najbliższy dostępny krój
> (Inter, Cantarell, Noto Sans, … DejaVu Sans). Im bliżej SF-a, tym wierniejszy wygląd – np. `sudo apt install fonts-inter`.

## Użycie

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard          # okno
storyboard-viewer Main.storyboard --assets ~/Projects/MyApp # inny katalog z obrazkami

storyboard-viewer Main.storyboard --dump                    # drzewo widoków i połączenia jako tekst
storyboard-viewer Main.storyboard --png scena.png --scene 1 --zoom 2 --dark
```

| Opcja | Znaczenie |
|-------|-----------|
| `--assets DIR` | katalog z obrazkami (domyślnie wykrywany: katalog z `.xcodeproj` / `.xcassets`) |
| `--dump` | wypisz sceny, widoki i połączenia, bez GUI |
| `--png PLIK` | wyrenderuj scenę do PNG, bez GUI |
| `--scene N` | numer sceny dla `--png` (od 0) |
| `--zoom X` | powiększenie dla `--png` |
| `--dark` | tryb ciemny dla `--png` |
| `--no-chrome` | bez ramki okna macOS dla `--png` |

Przykładowy `--dump`:

```
Scena: viewController (MainViewController) "Mój program"
  viewController (MainViewController) "Mój program"
    -> outlet loginField -> textField "konrad"
    -> outlet loginButton -> button "Zaloguj"
    view  frame=(0, 0, 760, 460)
      ...
      button "Zaloguj"  frame=(650, 416, 96, 32)
        -> action  -> viewController (MainViewController) "Mój program"  ::  loginTapped:
        -> segue/show identifier=toHome -> viewController (HomeViewController)
```

## Jak to działa

```
 .storyboard (XML)
        │  model.py        parser: sceny → węzły (Node) → połączenia (Conn)
        ▼
 Storyboard ── ImageIndex (images.py: skan Assets.xcassets)
        │  renderer.py     układ współrzędnych → rysowanie kontrolek w Pillow
        ▼                  (rysunek w 2–3× większej skali, potem LANCZOS = gładkie krawędzie)
  obraz PNG + „hit-boxy" ──► gui.py (tkinter: drzewo, podgląd, panel połączeń)
                       └──► cli.py (--png / --dump)
```

1. **Parser (`model.py`)** czyta XML i buduje drzewo `Node` (każdy element z `id`). Komórki (`textFieldCell`, `buttonCell`…)
   nie są węzłami – ich atrybuty (tytuł, typ przycisku, font) są dostępne przez `Node.attr()`/`Node.text()`.
2. **Współrzędne.** macOS zapisuje `rect` z początkiem w *lewym dolnym* rogu rodzica, iOS w lewym górnym.
   Parser przelicza wszystko na układ „od góry", z wyjątkiem dzieci widoków *flipped* (np. `NSTableView`).
   Okno (`<window>`) używa `contentRect`.
3. **Połączenia.** Każdy element może mieć `<connections>`: `outlet` / `outletCollection` (właściwość → obiekt),
   `action` (zdarzenie → selektor na `destination` w iOS lub `target` w macOS) oraz `segue` (przejście do kontrolera).
   Po wczytaniu wszystkie odwołania są rozwiązywane w obie strony (`Node.out` i `Node.inc`).
4. **Obrazki.** `ImageIndex` skanuje katalog projektu (do 80 tys. plików, pomija `.git`, `Pods`, `build`…) i mapuje nazwy
   na pliki. Z `*.imageset` wybiera wariant `@2x` (potem 1x, `@3x`) i pomija warianty „dark". Gdy pliku brak,
   rysowany jest placeholder, a panel szczegółów podpowiada, czego brakuje.
5. **Renderer (`renderer.py`)** rysuje scenę kontrolka po kontrolce (`d_button`, `d_popUpButton`, `d_tableView` …)
   i zwraca obraz oraz prostokąty do wykrywania kliknięć.

### Obsługiwane kontrolki

| Rodzina | Elementy |
|---------|----------|
| Tekst | `textField` / `label` (etykieta i pole z ramką), `searchField`, `datePicker` |
| Przyciski | push (także domyślny), check, radio, disclosure, help, kwadratowe/inline, przyciski z obrazkiem lub ikoną systemową |
| Wybór | `popUpButton`, `comboBox`, `segmentedControl`, `tabView`, `slider`, `stepper`, `switch`, `colorWell` |
| Postęp | `progressIndicator` (pasek i spinner) |
| Kontenery | `box` (także separator), `scrollView`, `tableView` / `outlineView` z nagłówkiem, `visualEffectView`, `view`, `stackView` |
| Obrazy | `imageView` (z pliku lub placeholder) |
| Inne | pozostałe widoki rysowane jako obrysowany placeholder z nazwą typu |

## Ograniczenia

- Używane są ramki zapisane w storyboardzie; **Auto Layout nie jest przeliczany** (widok odpowiada rozmiarowi, dla którego Xcode ostatnio zapisał układ).
- Brak obrazków wektorowych (PDF/SVG), symboli SF Symbols i nazwanych kolorów z katalogu zasobów (standardowe kolory systemowe działają).
- Pliki `.xib` nie są obsługiwane, tylko `.storyboard`.
- To podgląd do portowania, nie emulator – wygląd jest zbliżony do macOS, ale nie pikselowo identyczny.

## Rozwój

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
```

```
src/storyboard_viewer/
├── cli.py          # argparse, --dump / --png / uruchomienie GUI
├── constants.py    # listy znaczników XML, mapowania
├── fonts.py        # wybór fontu systemowego (fontconfig)
├── gui.py          # okno tkinter
├── images.py       # ImageIndex: skan Assets i ładowanie obrazków
├── model.py        # Node, Conn, Storyboard (parser)
├── renderer.py     # Renderer: rysowanie w stylu macOS (Pillow)
└── style.py        # paleta jasna/ciemna, kolory i fonty z XML
tests/              # unittest (uruchamiane przez pytest)
examples/MacApp/    # przykładowy projekt macOS z obrazkami
docs/               # screenshoty do README
```

Testy obejmują parser (współrzędne, połączenia), kolory i fonty, indeks obrazków, renderer (rozmiary, hit-boxy, obrazki,
tryb ciemny), CLI oraz test dymny GUI na atrapach tkintera (działa bez ekranu).
Nowa kontrolka = metoda `d_<tag>(self, n, b)` w `Renderer`, gdzie `<tag>` to nazwa elementu XML.

## Licencja

[MIT](LICENSE)
