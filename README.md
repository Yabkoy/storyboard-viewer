# storyboard-viewer

Podgląd plików **Xcode `.storyboard` i `.xib`** na Linuxie – w stylu macOS, **w siedmiu wyglądach: od Aqua z Mac OS X Tiger
po Liquid Glass z macOS 27 Golden Gate**, w trybie jasnym i ciemnym.
Pokazuje, jak wygląda interfejs, **jakie obrazki są użyte** i **do czego (i jak) podłączona jest każda kontrolka**:
outlety, akcje (`target` → selektor), segue. Powstało przy przepisywaniu aplikacji z macOS/iOS na Linuxa,
gdzie nie ma Interface Buildera.

| Motyw | Jasny | Ciemny |
|---|:---:|:---:|
| **Aqua – Mac OS X Tiger**<br>macOS 10.4<br>`--theme tiger` | <img src="docs/themes/tiger-light.png" width="330"> | <img src="docs/themes/tiger-dark.png" width="330"> |
| **Leopard / Snow Leopard**<br>macOS 10.5–10.6<br>`--theme leopard` | <img src="docs/themes/leopard-light.png" width="330"> | <img src="docs/themes/leopard-dark.png" width="330"> |
| **Lion – Mavericks**<br>macOS 10.7–10.9<br>`--theme lion` | <img src="docs/themes/lion-light.png" width="330"> | <img src="docs/themes/lion-dark.png" width="330"> |
| **Yosemite – Catalina**<br>macOS 10.10–10.15<br>`--theme yosemite` | <img src="docs/themes/yosemite-light.png" width="330"> | <img src="docs/themes/yosemite-dark.png" width="330"> |
| **Big Sur – Sequoia**<br>macOS 11–15<br>`--theme bigsur` | <img src="docs/themes/bigsur-light.png" width="330"> | <img src="docs/themes/bigsur-dark.png" width="330"> |
| **Tahoe – Liquid Glass**<br>macOS 26<br>`--theme tahoe` | <img src="docs/themes/tahoe-light.png" width="330"> | <img src="docs/themes/tahoe-dark.png" width="330"> |
| **Golden Gate**<br>macOS 27<br>`--theme goldengate` | <img src="docs/themes/goldengate-light.png" width="330"> | <img src="docs/themes/goldengate-dark.png" width="330"> |

*Ta sama scena z `examples/MacApp`, wyrenderowana poleceniem `storyboard-viewer --png … --theme <id> [--appearance dark]`.*

## Funkcje

- **Storyboardy i XIB-y.** `.storyboard` (wiele scen) oraz `.xib` (okna, widoki, *File's Owner*, *First Responder*) – macOS i iOS.
- **Siedem motywów wyglądu** do wyboru w **Ustawieniach** (`Ctrl+,`), z podglądem na żywo:

  | Id | Motyw | Cechy |
  |----|-------|-------|
  | `tiger` | Aqua – Mac OS X Tiger (10.4) | żelowe kapsułowe przyciski, prążkowane tło okien (pinstripe), błyszczące kulki okna, niebieskie paski w tabelach |
  | `leopard` | Leopard / Snow Leopard (10.5–10.6) | ujednolicony szary pasek tytułu, żelowe przyciski, gładkie tło |
  | `lion` | Lion – Mavericks (10.7–10.9) | gradienty zamiast żelu, przyciski z małym promieniem, połyskujące kulki |
  | `yosemite` | Yosemite – Catalina (10.10–10.15) | płaski design, białe przyciski z cienką ramką, płaskie kulki okna |
  | `bigsur` | Big Sur – Sequoia (11–15) | zaokrąglone kontrolki z delikatnym cieniem *(domyślny)* |
  | `tahoe` | Tahoe – Liquid Glass (26) | wysokie, kapsułowe kontrolki „ze szkła", bardzo zaokrąglone okna |
  | `goldengate` | Golden Gate (27) | dopracowany Liquid Glass: mniej zaokrąglone okna, lepszy kontrast, błyszczące „aquowe" kulki okna |

- **Tryb jasny i ciemny** dla każdego motywu oraz **8 kolorów akcentu** (niebieski, fioletowy, różowy, czerwony, pomarańczowy,
  żółty, zielony, grafitowy). Ustawienia są zapamiętywane między uruchomieniami.
- **Obrazki** z `Assets.xcassets` i luźnych plików; skalowanie jak w Xcode (`proportionallyDown`, `scaleAspectFit` itd.).
- **Połączenia**: po kliknięciu kontrolki widać jej `outlet`, `outletCollection`, `action` i `segue` (wychodzące i przychodzące).
  Dwuklik na wierszu skacze do elementu docelowego, także do innej sceny. Na podglądzie cele są zaznaczane zieloną,
  a źródła fioletową ramką ze strzałką.
- **Poprawne współrzędne AppKit** (`y` od dołu rodzica) i iOS (od góry).
- Tryby bez GUI: `--dump` (tekst) i `--png` (render do pliku) – wygodne w skryptach i CI.

![XIB w motywie Golden Gate](docs/xib-goldengate.png)

*Plik `.xib` (okno preferencji z `examples/`) w motywie Golden Gate.*

## Instalacja

Wymagania: Python ≥ 3.9, **tkinter** (okno) i **Pillow ≥ 10.1** (rysowanie).

```bash
# Debian / Ubuntu
sudo apt install python3-tk python3-pil fontconfig
# Fedora:  sudo dnf install python3-tkinter python3-pillow
# Arch:    sudo pacman -S tk python-pillow

git clone https://github.com/<twoj-login>/storyboard-viewer.git
cd storyboard-viewer
pip install .            # albo: pipx install .   /   pip install -e ".[dev]"  (do developmentu)
```

Bez instalacji też zadziała (z katalogu repozytorium): `python3 src/storyboard_viewer Main.storyboard` albo `PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard`.

> **Fonty.** SF Pro nie istnieje na Linuxie, więc program wybiera najbliższy dostępny krój
> (Inter, Cantarell, Noto Sans, … DejaVu Sans). Im bliżej SF-a, tym wierniejszy wygląd – np. `sudo apt install fonts-inter`.

## Użycie

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard           # okno
storyboard-viewer PreferencesWindow.xib                      # XIB też
storyboard-viewer Main.storyboard --assets ~/Projects/MyApp  # inny katalog z obrazkami

storyboard-viewer --list-themes                              # dostępne motywy
storyboard-viewer Main.storyboard --dump                     # drzewo widoków i połączenia jako tekst
storyboard-viewer Main.storyboard --png scena.png --scene 1 --zoom 2 \
                  --theme tiger --appearance dark --accent graphite
```

| Opcja | Znaczenie |
|-------|-----------|
| `--assets DIR` | katalog z obrazkami (domyślnie wykrywany: katalog z `.xcodeproj` / `.xcassets`) |
| `--dump` | wypisz sceny, widoki i połączenia, bez GUI |
| `--png PLIK` | wyrenderuj scenę do PNG, bez GUI |
| `--scene N` | numer sceny dla `--png` (od 0; `.xib` ma jedną scenę) |
| `--zoom X` | powiększenie dla `--png` |
| `--theme ID` | motyw dla `--png`: `tiger`, `leopard`, `lion`, `yosemite`, `bigsur` (domyślny), `tahoe`, `goldengate` |
| `--appearance light\|dark` | tryb jasny/ciemny dla `--png` (`--dark` to skrót) |
| `--accent NAZWA` | kolor akcentu dla `--png` |
| `--no-chrome` | bez ramki okna macOS dla `--png` |
| `--list-themes` | wypisz motywy i zakończ |

### Ustawienia wyglądu

Przycisk **„Ustawienia…”** (albo `Ctrl+,`) otwiera okno, w którym zmienisz – ze skutkiem natychmiastowym –
motyw, tryb jasny/ciemny, kolor akcentu, ramkę okna (automatycznie / zawsze / nigdy) i pokazywanie ramek połączeń.
Zapisują się w `~/.config/storyboard-viewer/settings.json` (lub `$XDG_CONFIG_HOME/storyboard-viewer/settings.json`):

```json
{
  "theme": "goldengate",
  "appearance": "dark",
  "accent": "blue",
  "chrome": null,
  "zoom": 1.0,
  "show_connections": true
}
```

Uszkodzony plik lub nieznane wartości są ignorowane (wracają domyślne), więc nie da się zepsuć uruchamiania programu.

## Jak to działa

```
 .storyboard / .xib (XML)
        │  model.py        parser: sceny → węzły (Node) → połączenia (Conn)
        ▼
 Storyboard ── ImageIndex (images.py: skan Assets.xcassets)
        │  renderer.py     układ współrzędnych → kontrolki (d_button, d_tableView …)
        │  painter.py      prymitywy zależne od motywu: żel, gradient, szkło, kulki okna, pinstripe
        │  themes.py       7 motywów: metryki + palety jasna/ciemna;  style.py: kolory, akcenty
        ▼                  (rysunek w 2–3× większej skali, potem LANCZOS = gładkie krawędzie)
  obraz PNG + „hit-boxy" ──► gui.py (tkinter: drzewo, podgląd, panel połączeń, ustawienia)
                       └──► cli.py (--png / --dump)
```

1. **Parser (`model.py`)** czyta XML i buduje drzewo `Node` (każdy element z `id`). W `.storyboard` każda `<scene>` to osobna
   scena; w `.xib` wszystkie obiekty z `<objects>` tworzą jedną scenę (*File's Owner* i spółka są zwykłymi węzłami z outletami).
   Komórki (`textFieldCell`, `buttonCell`…) nie są węzłami – ich atrybuty są dostępne przez `Node.attr()`/`Node.text()`.
2. **Współrzędne.** macOS zapisuje `rect` z początkiem w *lewym dolnym* rogu rodzica, iOS w lewym górnym. Parser przelicza
   wszystko na układ „od góry", z wyjątkiem dzieci widoków *flipped* (np. `NSTableView`). Okno używa `contentRect`.
3. **Połączenia.** `outlet` / `outletCollection` (właściwość → obiekt), `action` (zdarzenie → selektor na `destination`
   w iOS lub `target` w macOS) oraz `segue`. Odwołania są rozwiązywane w obie strony (`Node.out` i `Node.inc`).
4. **Obrazki.** `ImageIndex` skanuje katalog projektu (do 80 tys. plików, pomija `.git`, `Pods`, `build`…), z `*.imageset`
   wybiera `@2x` i pomija warianty „dark". Gdy pliku brak, rysowany jest placeholder, a panel szczegółów podpowiada, czego brakuje.
5. **Motywy.** `Theme` opisuje *styl* (`gel` / `grad` / `flat` / `modern` / `glass`), metryki (wysokość przycisku, promień okna,
   pasek tytułu, rodzaj kulek okna…) i nadpisania palety. Renderer rysuje każdą kontrolkę przez wspólne prymitywy
   (`Painter.face`, `check_box`, `traffic_lights`…), więc nowy motyw to wpis w `themes.py` – bez zmian w rysowaniu kontrolek.

### Obsługiwane kontrolki

| Rodzina | Elementy |
|---------|----------|
| Tekst | `textField` / `label` (etykieta i pole z ramką), `searchField`, `datePicker` |
| Przyciski | push (także domyślny), check, radio, disclosure, help, kwadratowe/inline, przyciski z obrazkiem lub ikoną systemową |
| Wybór | `popUpButton`, `comboBox`, `segmentedControl`, `tabView`, `slider`, `stepper`, `switch`, `colorWell` |
| Postęp | `progressIndicator` (pasek, także aquowy z prążkami, i spinner) |
| Kontenery | `box` (także separator), `scrollView`, `tableView` / `outlineView` z nagłówkiem, `visualEffectView`, `view`, `stackView` |
| Obrazy | `imageView` (z pliku lub placeholder) |
| Inne | pozostałe widoki rysowane jako obrysowany placeholder z nazwą typu |

## Ograniczenia

- **Motywy są przybliżeniami** wyglądu systemów (kształty, proporcje, kolory), nie pikselowymi kopiami. Wzorem dla
  Tahoe i Golden Gate są publicznie opisane zmiany Liquid Glass (m.in. mniej zaokrąglone okna i szklane kulki okna w macOS 27
  oraz większe, kapsułowe kontrolki); wygląd Golden Gate może się jeszcze zmieniać wraz z kolejnymi wersjami systemu.
- **Tryb ciemny w starszych motywach** (Tiger–High Sierra) to wariant „jak by to wyglądało" – tamte systemy go nie miały
  (pojawił się w macOS 10.14 Mojave).
- Używane są ramki zapisane w pliku; **Auto Layout nie jest przeliczany**.
- Brak obrazków wektorowych (PDF/SVG), symboli SF Symbols i nazwanych kolorów z katalogu zasobów (standardowe kolory systemowe działają).
- Skompilowane `.nib` nie są obsługiwane, tylko źródłowe `.storyboard` i `.xib`.

## Rozwój

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
python tools/make_gallery.py      # odśwież screenshoty w docs/
```

```
src/storyboard_viewer/
├── cli.py          # argparse, --dump / --png / --theme / uruchomienie GUI
├── constants.py    # listy znaczników XML, mapowania
├── fonts.py        # wybór fontu systemowego (fontconfig)
├── gui.py          # okno tkinter + okno ustawień wyglądu
├── images.py       # ImageIndex: skan Assets i ładowanie obrazków
├── model.py        # Node, Conn, Storyboard (parser .storyboard i .xib)
├── painter.py      # prymitywy rysowania zależne od motywu (Pillow)
├── renderer.py     # Renderer: układ sceny i kontrolki d_<tag>
├── settings.py     # Settings: zapis/odczyt ~/.config/storyboard-viewer/settings.json
├── style.py        # paleta (motyw × tryb × akcent), kolory i fonty z XML
└── themes.py       # definicje 7 motywów i akcentów
tests/              # unittest (uruchamiane przez pytest), 100+ testów
examples/MacApp/    # przykładowy projekt macOS: storyboard, XIB i obrazki
tools/              # generator galerii
docs/               # screenshoty do README
```

Testy obejmują: parser (współrzędne, połączenia, `.xib` macOS i iOS), kolory/fonty/motywy, ustawienia (zapis, uszkodzone pliki,
walidacja), indeks obrazków, renderer (rozmiary, hit-boxy, obrazki, **każdy motyw × tryb**, różnice między motywami, pinstripe,
promienie okien, kulki okna, akcenty), CLI oraz test dymny GUI na atrapach tkintera (okno ustawień, zapis, ponowne wczytanie –
działa bez ekranu).
Nowa kontrolka = metoda `d_<tag>(self, n, b)` w `Renderer`; nowy motyw = wpis w `THEMES`.

## Licencja

[MIT](LICENSE)
