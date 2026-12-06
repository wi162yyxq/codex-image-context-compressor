#!/usr/bin/env sh

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
CODEX_HOME_DIR=${CODEX_HOME:-"$HOME/.codex"}
VENV_PYTHON="$CODEX_HOME_DIR/image-context-compressor/venv/bin/python"
CONFIGURED_PYTHON_FILE="$CODEX_HOME_DIR/image-context-compressor/python-path.txt"

if [ -f "$CONFIGURED_PYTHON_FILE" ]; then
    CONFIGURED_PYTHON=$(sed -n '1p' "$CONFIGURED_PYTHON_FILE")
    if [ -n "$CONFIGURED_PYTHON" ] && [ -x "$CONFIGURED_PYTHON" ]; then
        exec "$CONFIGURED_PYTHON" "$SCRIPT_DIR/compress_image.py"
    fi
fi

if [ -x "$VENV_PYTHON" ]; then
    exec "$VENV_PYTHON" "$SCRIPT_DIR/compress_image.py"
fi

for python in python3 python; do
    if command -v "$python" >/dev/null 2>&1; then
        exec "$python" "$SCRIPT_DIR/compress_image.py"
    fi
done

printf '{}\n'
exit 0
