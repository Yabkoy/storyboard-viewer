# Changelog

## 1.1.0
- **Pliki `.xib`**: macOS i iOS (okna, widoki, *File's Owner*, *First Responder*, outlety i akcje) – w GUI, `--dump` i `--png`.
- **Motywy wyglądu**: Tiger, Leopard/Snow Leopard, Lion–Mavericks, Yosemite–Catalina, Big Sur–Sequoia, Tahoe (Liquid Glass)
  i Golden Gate (macOS 27). Wybór w nowym oknie **Ustawienia** (`Ctrl+,`) lub przez `--theme`.
- **Tryb ciemny** w każdym motywie (`--appearance dark`) oraz 8 kolorów akcentu (`--accent`).
- Ustawienia zapisywane w `~/.config/storyboard-viewer/settings.json` (motyw, tryb, akcent, ramka okna, zoom).
- Refaktoryzacja: `painter.py` (prymitywy rysowania), `themes.py`, `settings.py`; `--list-themes`.
- Testy: 100+ (każdy motyw × tryb, `.xib`, ustawienia, okno ustawień GUI), generator galerii `tools/make_gallery.py`.

## 1.0.0
- Renderer w stylu macOS (Pillow): okna z paskiem tytułu, przyciski, pola tekstowe, checkboxy/radio,
  pop-upy, segmenty, suwaki, paski postępu, `NSBox`, tabele, tryb jasny i ciemny.
- Obrazki z `Assets.xcassets` i luźnych plików (`@2x`/`@3x`, pomijanie wariantów „dark").
- Poprawna obsługa współrzędnych AppKit (`y` od dołu) oraz `action target=`.
- Panel połączeń: outlet, outletCollection, action, segue; skok do celu dwuklikiem.
- CLI: `--dump`, `--png`, `--assets`, `--zoom`, `--dark`.
