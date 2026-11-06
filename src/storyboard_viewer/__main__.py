"""Run with `python -m storyboard_viewer` or directly with `python src/storyboard_viewer`."""
import os
import sys

if __package__ in (None, ""):
    # started as a script/directory (without -m): put the parent directory on the import path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from storyboard_viewer.cli import main
else:
    from .cli import main

sys.exit(main())
