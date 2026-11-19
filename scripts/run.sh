#!/usr/bin/env sh
# Start storyboard-viewer straight from a source checkout (Linux and macOS).
#
#   ./scripts/run.sh path/to/Main.storyboard [options]
#
# Uses the system Python when it already has Pillow; otherwise it creates a private virtual
# environment in ./.venv and installs Pillow there (tkinter must come from your Python install).
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python3}"

if ! "$PY" -c "import PIL" >/dev/null 2>&1; then
  if [ ! -x "$HERE/.venv/bin/python" ]; then
    echo "Creating $HERE/.venv and installing Pillow ..." >&2
    "$PY" -m venv "$HERE/.venv"
  fi
  "$HERE/.venv/bin/python" -m pip install --quiet pillow
  PY="$HERE/.venv/bin/python"
fi

PYTHONPATH="$HERE/src${PYTHONPATH:+:$PYTHONPATH}" exec "$PY" -m storyboard_viewer "$@"
