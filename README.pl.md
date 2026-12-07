# storyboard-viewer

[English](README.md) · **Polski**

Podgląd plików Xcode **`.storyboard` i `.xib`** na Linuxie – w stylu macOS, w **sześciu wyglądach: od Aqua (Mac OS X Tiger) po
Liquid Glass (macOS Tahoe)**, w trybie jasnym i ciemnym, z interfejsem w **pięciu językach**.

Pokazuje, jak wygląda interfejs, **jakich używa obrazków**, **do czego podłączona jest każda kontrolka** (outlety, akcje, segue)
oraz – gdy obok leży kod źródłowy – **dokładny plik i linię każdego połączenia**, ze źródłem, które reaguje na myszkę.
Powstało przy przenoszeniu aplikacji macOS / iOS na Linuxa, gdzie nie ma Interface Buildera.

| Wygląd | Jasny | Ciemny |
|---|:---:|:---:|
| **Aqua – Mac OS X Tiger**<br>macOS 10.4<br>`--theme tiger` | <img src="docs/themes/tiger-light.png" width="330"> | <img src="docs/themes/tiger-dark.png" width="330"> |
| **Leopard / Snow Leopard**<br>macOS 10.5–10.6<br>`--theme leopard` | <img src="docs/themes/leopard-light.png" width="330"> | <img src="docs/themes/leopard-dark.png" width="330"> |
| **Lion – Mavericks**<br>macOS 10.7–10.9<br>`--theme lion` | <img src="docs/themes/lion-light.png" width="330"> | <img src="docs/themes/lion-dark.png" width="330"> |
| **Yosemite – Catalina**<br>macOS 10.10–10.15<br>`--theme yosemite` | <img src="docs/themes/yosemite-light.png" width="330"> | <img src="docs/themes/yosemite-dark.png" width="330"> |
| **Big Sur – Sequoia**<br>macOS 11–15<br>`--theme bigsur` | <img src="docs/themes/bigsur-light.png" width="330"> | <img src="docs/themes/bigsur-dark.png" width="330"> |
| **Tahoe – Liquid Glass**<br>macOS 26<br>`--theme tahoe` | <img src="docs/themes/tahoe-light.png" width="330"> | <img src="docs/themes/tahoe-dark.png" width="330"> |

*Ta sama scena z `examples/MacApp`, wyrenderowana poleceniem `storyboard-viewer --png … --theme <id> [--appearance dark]`.*

## Funkcje

- **Storyboardy i XIB-y.** `.storyboard` (wiele scen) oraz `.xib` (okna, widoki, *File's Owner*, *First Responder*) – macOS i iOS.
- **Projekty i zakładki.** **Projekt…** otwiera projekt Xcode we własnym panelu, który wypisuje tylko jego storyboardy i xiby (z filtrem);
  każdy otwarty plik dostaje zakładkę na pasku nad obszarem roboczym. Zob. [Projekty i zakładki](#projekty-i-zakładki).
- **Powiązanie ze źródłem.** Każdy outlet, akcja i segue jest dopasowywany do linii kodu, która go deklaruje
  (Swift, Objective-C, a także metody w Java / Kotlin / C# / Python / C++). Tabele połączeń mają kolumny **Plik** i **Linia**,
  a **podgląd źródła** pokazuje plik ze wszystkimi liniami połączeń podkreślonymi.
- **Interaktywne podświetlanie.** Najedź na element w podglądzie – albo na linię kodu, albo na wiersz tabeli połączeń – a podświetlą
  się: element, elementy z nim połączone, strzałki między nimi, odpowiednie linie kodu i opis połączeń.
  Kliknięcie linii kodu zaznacza jej element.
- **Sześć wyglądów** do wyboru w **Ustawieniach** (`Ctrl+,`), z podglądem na żywo:

  | Id | Wygląd | Cechy |
  |----|--------|-------|
  | `tiger` | Aqua – Mac OS X Tiger (10.4) | żelowe kapsułowe przyciski, prążkowane tło okien, błyszczące kulki okna, niebieskie paski w tabelach |
  | `leopard` | Leopard / Snow Leopard (10.5–10.6) | ujednolicony szary pasek tytułu, żelowe przyciski, gładkie tło |
  | `lion` | Lion – Mavericks (10.7–10.9) | spłaszczone gradienty zamiast żelu, przyciski z małym promieniem, połyskujące kulki |
  | `yosemite` | Yosemite – Catalina (10.10–10.15) | płaski design: białe przyciski z cienką ramką, płaskie kulki okna |
  | `bigsur` | Big Sur – Sequoia (11–15) | zaokrąglone kontrolki z delikatnym cieniem *(domyślny)* |
  | `tahoe` | Tahoe – Liquid Glass (26) | wysokie, kapsułowe kontrolki „ze szkła”, mocno zaokrąglone okna |

- **Podgląd paska menu.** Menu systemowe ze storyboardu (scena *Application*) albo z `MainMenu.xib` jest rysowane jak na Macu –
  logo Apple, nazwa aplikacji pogrubiona, tytuły menu – razem z otwartym menu rozwijanym: separatory, znaczniki ✓ / –, pozycje
  wyłączone, skróty klawiszowe (⇧⌘Z), kaskadowe podmenu. Zaznacz menu lub pozycję w drzewie (albo kliknij tytuł w podglądzie), aby je otworzyć.
  Pozycje menu biorą udział w powiązaniu ze źródłem i podświetlaniu tak samo jak inne kontrolki.
- **Tryb jasny i ciemny** w każdym wyglądzie oraz **8 kolorów akcentu**. Ustawienia są zapamiętywane.
- **Pięć języków interfejsu**: English (domyślny), Polski, Deutsch, Español, Français – wybierany automatycznie z ustawień systemu
  albo w Ustawieniach. Tłumaczone jest wszystko: okno, dialogi, `--help` i komunikaty.
- **Obrazki** z `Assets.xcassets` i luźnych plików, skalowane jak w Xcode.
- **Poprawne współrzędne**: AppKit (`y` od dołu rodzica) i iOS (od góry).
- **Windows, Linux i macOS**: natywne skróty (`Ctrl` / `⌘`), świadomość DPI na Windowsie, fonty systemowe każdej platformy, skrypty startowe
  i [poradnik krok po kroku](docs/INSTALL.pl.md).
- Tryby bez GUI: `--dump` (tekst, z `[Plik.swift:linia]`) i `--png` (render do pliku) – wygodne w skryptach i CI.

![XIB w wyglądzie Tahoe](docs/xib-tahoe.png)

## Pasek menu

Sceny z menu głównym (`<menu systemMenu="main">` – w storyboardzie to scena *Application*, w xibie zwykle `MainMenu.xib`) są rysowane
jako mały „pulpit” z **paskiem menu** i **otwartym menu**. Samodzielne menu (np. menu kontekstowe z `.xib`) są rysowane jako listy rozwijane.
Galeria wszystkich wyglądów jest w [README.md](README.md#menu-bar).

- **Otwieranie menu:** zaznacz menu lub pozycję w drzewie scen (albo kliknij tytuł w podglądzie). Zaznaczenie pozycji podmenu otwiera
  całą kaskadę aż do niej, a wybrana pozycja jest podświetlona. Bez zaznaczenia otwarte jest menu aplikacji. W wierszu poleceń:
  `--open-menu NAZWA` (np. `--open-menu File` albo tytuł dowolnej zagnieżdżonej pozycji).
- **Co jest rysowane:** logo Apple, nazwa aplikacji, tytuły, panele z separatorami, znaczniki ✓ / –, pozycje wyłączone (`enabled="NO"`),
  skróty (`⌘N`, `⇧⌘Z`, `⌥⌘H`, `⌃⌘F`) i strzałki podmenu. Pozycje ukryte i alternatywne są pomijane.
- **Wygląd:** każdy wygląd ma własny pasek i panele (gradient Aqua z niebieskim zaznaczeniem w Tigerze i Leopardzie, szary w Lionie,
  płaski półprzezroczysty w Yosemite, zaokrąglone panele w Big Sur, szklany pasek z kapsułowym zaznaczeniem w Tahoe), jasne i ciemne.
- **Połączenia:** pozycje z akcją (`<action selector=… target=…>`) mają pomarańczową ramkę, podświetlanie i **Plik / Linię** jak przyciski –
  np. `Preferences…` → `AppDelegate.swift:showPreferences`. Akcje wysyłane do *First Responder* (`terminate:`, `copy:` …) nie mają
  źródła, bo metodę dostarcza AppKit.
- Drzewo pokazuje `menuItem "Quit My App" [Cmd+Q]` oraz `menuItem (separator)`; `--dump` drukuje to samo.

## Projekty i zakładki

- **Zakładki.** Każdy otwarty storyboard lub xib dostaje **zakładkę** na pasku nad obszarem roboczym. Zakładka pamięta scenę i zaznaczenie,
  więc możesz porównywać pliki bez gubienia miejsca. Kliknij zakładkę, aby przełączyć; **×** (albo środkowy przycisk myszy, albo `Ctrl+W`)
  ją zamyka, a `Ctrl+Tab` / `Ctrl+Shift+Tab` przełączają kolejne zakładki. Otwarcie pliku, który już jest otwarty, tylko wysuwa jego zakładkę.
  (Na macOS skróty używają `⌘` zamiast `Ctrl`, poza `Ctrl+Tab`.)
- **Otwórz…** otwiera pojedynczy storyboard lub xib w nowej zakładce.
- **Projekt…** (`Ctrl+Shift+O`) otwiera **projekt Xcode**: wskaż `.xcodeproj` (lub `.xcworkspace`) albo folder, w którym leży.
  **Panel projektu** po lewej wypisuje pliki projektu **przefiltrowane do samych `.storyboard` i `.xib`** – foldery pojawiają się tylko wtedy,
  gdy prowadzą do takiego pliku, foldery są pierwsze, wszystko posortowane po nazwie. Kliknij plik, aby otworzyć go w zakładce; pole
  **Filtr** zawęża listę po nazwie pliku. Panel jest oddzielony od **drzewa scen** aktywnego dokumentu, które leży pod nim.
- Folder projektu jest też miejscem, w którym szukane są obrazki i kod źródłowy, więc każdy dokument projektu pokazuje swoje obrazki
  i dostaje powiązania **Plik / Linia**. Dokumenty spoza projektu działają dalej z folderem wykrytym wokół nich.
  **×** obok nazwy projektu zamyka projekt (zakładki zostają).
- Z wiersza poleceń `--project ŚCIEŻKA` (`.xcodeproj`, `.xcworkspace` lub folder) otwiera panel projektu, a nazwa pliku otwiera zakładkę:
  `storyboard-viewer MyApp/Main.storyboard --project MyApp.xcodeproj`.
- **Duże projekty nie blokują okna.** Projekt oraz obrazki i kod folderu są skanowane w tle: zakładka otwiera się od razu, pasek stanu pokazuje
  *Indeksowanie …*, a obrazki i powiązania **Plik / Linia** pojawiają się, gdy skan się skończy.
- Przy wypisywaniu projektu pomijane są: `Pods`, `Carthage`, `node_modules`, `build`, `DerivedData`, foldery ukryte, `*.xcassets`,
  `*.framework`, `*.xcframework`, `*.app`, `*.bundle` oraz skompilowane pliki `.storyboardc` / `.nib`.

## Okno programu

- **Góra:** pasek narzędzi, a pod nim **pasek zakładek** z otwartymi dokumentami.
- **Lewo, góra:** **panel projektu** (projekt Xcode, filtr, tylko storyboardy i xiby). **Lewo, dół:** **drzewo scen** aktywnego dokumentu
  (`↔` oznacza elementy z połączeniami).
- **Środek:** wyrenderowana scena. Pomarańczowe przerywane ramki to elementy z połączeniami (przełącznik *Połączenia*).
  Zaznaczony element: niebieska ramka, **zielona** = na co wskazuje, **fioletowa** = kto na niego wskazuje.
  Najechanie: **żółte** ramki i strzałki między połączonymi elementami.
- **Prawo, góra:** *Wybrany element* (szczegóły i wszystkie jego połączenia) oraz *Wszystkie połączenia sceny*. Obie tabele mają
  kolumny **Plik** i **Linia**. Klik na wierszu otwiera źródło, dwuklik skacze do elementu.
- **Prawo, dół:** **podgląd źródła** – numery linii, a każda linia z połączeniem tego dokumentu jest podkreślona.
- **Dół:** pasek stanu z opisem tego, nad czym jest kursor.

### Powiązanie ze źródłem

Projekt Xcode otwierasz przyciskiem **Projekt…** (lub `--project ŚCIEŻKA`): jego folder to miejsce, w którym szukane są obrazki i kod
źródłowy. Bez projektu folder jest wykrywany: najbliższy folder nadrzędny pliku, w którym leży `.xcodeproj`, `.xcworkspace` lub `.xcassets`. Pliki źródłowe są indeksowane (nazwa klasy → pliki),
a każde połączenie jest wyszukiwane w klasie, do której należy:

| Połączenie | Szukane w | Wzorzec |
|------------|-----------|---------|
| `outlet` / `outletCollection` | klasa obiektu-*właściciela* (`customClass`) | `@IBOutlet … nazwa` (Swift, w jednej linii lub atrybut linię wyżej), `IBOutlet … *nazwa;` (Objective-C) |
| `action` | klasa *celu* (`destination` w iOS, `target` w macOS) | `func nazwa`, `- (IBAction)nazwa:`, `def nazwa`, `void nazwa`, `fun nazwa` |
| `segue` z `identifier` | klasa najbliższego kontrolera widoku | literał `"identifier"` |

- Gdy element ma połączenia, a nie znaleziono dla nich linii kodu, **podgląd źródła mówi dlaczego** zamiast pozostać pusty: projekt jest jeszcze
  indeksowany; klasy nie ma w otwartym projekcie (otwórz właściwy przyciskiem **Projekt…**); albo klasa została znaleziona, ale nie ma w niej deklaracji
  outletu / akcji / segue. Klasy Apple (`NSResponder`, `UIViewController` …) nie potrzebują źródła i nie są zgłaszane.
- Objective-C: implementacja (`.m`) ma pierwszeństwo przed nagłówkiem (`.h`); linia z nagłówka zostaje jako druga referencja.
- Właściwości odziedziczone z klas systemowych (`window`, `delegate` pola tekstowego …) i segue typu relationship nie mają źródła –
  pokazują puste komórki.
- Pomijane: `Pods`, `Carthage`, `node_modules`, `build`, `DerivedData`, foldery ukryte, pliki powyżej 2 MB (maks. 40 000 plików).

## Instalacja

Wymagania: Python ≥ 3.9, **tkinter** (okno) i **Pillow ≥ 10.1** (rysowanie) – na **Windowsie, Linuxie i macOS**.
Pełny poradnik krok po kroku z rozwiązywaniem problemów: **[docs/INSTALL.pl.md](docs/INSTALL.pl.md)**.

| | Windows | Linux (Debian / Ubuntu) | macOS |
|-|---------|-------------------------|-------|
| Python + tkinter | instalator z [python.org](https://www.python.org/downloads/) (zostaw *tcl/tk and IDLE*) | `sudo apt install python3 python3-tk` | instalator z python.org albo `brew install python python-tk` |
| Pillow | `py -m pip install pillow` | `sudo apt install python3-pil` | `python3 -m pip install pillow` (w venv) |
| Uruchomienie | `scripts\run.bat Main.storyboard` | `./scripts/run.sh Main.storyboard` | `./scripts/run.sh Main.storyboard` |

```bash
git clone https://github.com/<twoj-login>/storyboard-viewer.git
cd storyboard-viewer
./scripts/run.sh examples/MacApp/MacApp/Base.lproj/Main.storyboard      # Windows: scripts\run.bat examples\MacApp\MacApp\Base.lproj\Main.storyboard
```

Skrypty startowe działają z dowolnego folderu; używają Twojego Pythona, jeśli ma Pillow, a w przeciwnym razie tworzą prywatne `.venv`.
Inne sposoby (bez instalacji):

```bash
python3 src/storyboard_viewer Main.storyboard                  # Windows: py src\storyboard_viewer Main.storyboard
PYTHONPATH=src python3 -m storyboard_viewer Main.storyboard    # jako moduł
pip install . && storyboard-viewer Main.storyboard             # zainstalowany jako komenda (użyj venv lub pipx)
```

> **Fonty.** SF Pro nie istnieje poza platformami Apple, więc używany jest najbliższy dostępny krój (Inter, Segoe UI, Arial,
> Cantarell, Noto Sans … DejaVu Sans). Im bliżej SF-a, tym wierniejszy wygląd – zainstaluj Inter albo wskaż dowolny `.ttf`
> w `STORYBOARD_VIEWER_FONT`.

## Użycie

```bash
storyboard-viewer MyApp/Base.lproj/Main.storyboard             # okno
storyboard-viewer PreferencesWindow.xib                        # XIB też
storyboard-viewer Main.storyboard --project ~/Projects/MyApp   # otwórz projekt Xcode (panel) i plik (zakładka)

storyboard-viewer --list-themes                                # dostępne wyglądy
storyboard-viewer Main.storyboard --dump                       # drzewo widoków i połączenia jako tekst
storyboard-viewer Main.storyboard --png scena.png --scene 1 --zoom 2 \
                  --theme tiger --appearance dark --accent graphite
storyboard-viewer --lang pl Main.storyboard                    # inny język interfejsu
```

| Opcja | Znaczenie |
|-------|-----------|
| `--project DIR` (`--assets`) | folder z kodem źródłowym i obrazkami (domyślnie wykrywany z położenia pliku) |
| `--dump` | wypisz sceny, widoki i połączenia jako tekst, bez GUI; `[Plik:linia]` wskazuje linię kodu |
| `--png PLIK` | wyrenderuj scenę do PNG, bez GUI |
| `--scene N` | numer sceny dla `--png` (od 0; `.xib` ma jedną scenę) |
| `--zoom X` | powiększenie dla `--png` |
| `--theme ID` | wygląd dla `--png`: `tiger`, `leopard`, `lion`, `yosemite`, `bigsur` (domyślny), `tahoe` |
| `--appearance light\|dark` | tryb jasny/ciemny dla `--png` (`--dark` to skrót) |
| `--accent NAZWA` | kolor akcentu dla `--png`: blue, purple, pink, red, orange, yellow, green, graphite |
| `--no-chrome` | bez ramki okna macOS dla `--png` |
| `--open-menu NAZWA` | menu lub pozycja menu pokazana jako otwarta dla `--png` (np. `File`) |
| `--list-themes` | wypisz wyglądy i zakończ |
| `--lang KOD` | język interfejsu: `auto`, `en`, `pl`, `de`, `es`, `fr` |

### Ustawienia

Przycisk **Ustawienia…** (albo `Ctrl+,`) otwiera okno, w którym zmienisz – ze skutkiem natychmiastowym – wygląd, tryb jasny/ciemny,
kolor akcentu, ramkę okna macOS (automatycznie / zawsze / nigdy), ramki połączeń oraz **język**. Zapisują się w
`~/.config/storyboard-viewer/settings.json` na Linuxie, `~/Library/Application Support/storyboard-viewer/settings.json` na macOS
i `%APPDATA%\storyboard-viewer\settings.json` na Windowsie (`$XDG_CONFIG_HOME` zastępuje folder bazowy w każdym systemie). Uszkodzony plik albo nieznane
wartości są ignorowane (wracają domyślne), a wygląd, który już nie istnieje, wraca do domyślnego.

### Języki

Język interfejsu to domyślnie `auto`: program czyta `LC_ALL` / `LC_MESSAGES` / `LANGUAGE` / `LANG`, a w razie braku używa angielskiego.
Dostępne: **English**, **Polski**, **Deutsch**, **Español**, **Français**. Zmienisz go w *Ustawienia → Język* (okno jest od razu
budowane na nowo) albo przez `--lang`.

Nowy język to plik `src/storyboard_viewer/locales/<kod>.py` ze słownikiem `STRINGS` o **dokładnie tych samych kluczach** co `locales/en.py`
oraz wpis w `LANGUAGES` (`i18n.py`). Testy sprawdzają, że każdy katalog ma te same klucze i te same `{placeholdery}` co angielski.

## Jak to działa

Pełny opis architektury (parser, współrzędne, połączenia, źródła, obrazki, wyglądy, renderer) znajdziesz w angielskim
[README.md](README.md#how-it-works). W skrócie: `model.py` czyta XML do drzewa węzłów i połączeń, `sources.py` dopasowuje połączenia
do linii kodu, `renderer.py` i `painter.py` rysują scenę w Pillow według motywu z `themes.py`, a `gui.py` pokazuje to w tkinterze
razem z podglądem źródła (`sourceview.py`). Tłumaczenia są w `locales/`, a ustawienia w `settings.py`.

## Ograniczenia

- **Wyglądy są przybliżeniami** prawdziwych systemów (kształty, proporcje, kolory), nie pikselowymi kopiami.
- **Tryb ciemny w starszych wyglądach** (Tiger – High Sierra) to wariant „jak by to wyglądało” – tamte systemy go nie miały
  (pojawił się w macOS 10.14 Mojave).
- Używane są ramki zapisane w pliku; **Auto Layout nie jest przeliczany**.
- Powiązanie ze źródłem opiera się na tekście (wyrażenia regularne, bez prawdziwego parsowania) – nietypowe deklaracje,
  selektory z wieloma argumentami w Swifcie czy kod generowany mogą nie zostać znalezione.
- Brak obrazków wektorowych (PDF / SVG), symboli SF Symbols i nazwanych kolorów z katalogu zasobów.
- Menu: samo menu Apple dostarcza system, więc rysowane jest tylko logo; pozycje dodawane przez macOS w czasie działania (lista okien,
  ostatnie dokumenty, Services), ikony paska stanu i wycięcie ekranu nie są pokazywane. Gdy font systemowy nie ma symboli ⌘ ⇧ ⌥ ⌃,
  skróty są zapisywane jako `Cmd+Q`.
- Skompilowane `.nib` nie są obsługiwane, tylko źródłowe `.storyboard` i `.xib`.

## Rozwój

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest
python tools/make_gallery.py      # odśwież screenshoty w docs/
```

Struktura katalogów i opis testów: [README.md](README.md#development). Nowa kontrolka = metoda `d_<tag>(self, n, b)` w `Renderer`,
nowy wygląd = wpis w `THEMES`, nowy język = plik w `locales/`.

## Licencja

[MIT](LICENSE)
