"""Uruchomienie: `python -m storyboard_viewer` albo bezposrednio `python src/storyboard_viewer`."""
import os
import sys

if __package__ in (None, ""):
    # uruchomiono jako skrypt/katalog (bez -m): dodaj katalog nadrzedny do sciezki importu
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from storyboard_viewer.cli import main
else:
    from .cli import main

sys.exit(main())
