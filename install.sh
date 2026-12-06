#!/usr/bin/env sh
set -eu

REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PLUGIN_ROOT="$REPO_ROOT/plugins/image-context-compressor"
COMPRESSOR="$PLUGIN_ROOT/hooks/compress_image.py"
MANAGE_HOOK="$REPO_ROOT/scripts/manage_hook.py"
CODEX_HOME_DIR=${CODEX_HOME:-"$HOME/.codex"}
DATA_ROOT="$CODEX_HOME_DIR/image-context-compressor"

find_python() {
    for candidate in python3 python; do
        if command -v "$candidate" >/dev/null 2>&1; then
            command -v "$candidate"
            return 0
        fi
    done
    return 1
}

PYTHON=$(find_python) || {
    echo "Python 3 was not found." >&2
    exit 1
}

if ! command -v codex >/dev/null 2>&1; then
    echo "Codex CLI was not found on PATH." >&2
    exit 1
fi

if ! "$PYTHON" -c "import PIL" >/dev/null 2>&1; then
    VENV="$DATA_ROOT/venv"
    mkdir -p "$(dirname "$VENV")"
    if [ ! -x "$VENV/bin/python" ]; then
        "$PYTHON" -m venv "$VENV"
    fi
    "$VENV/bin/python" -m pip install --disable-pip-version-check Pillow
    PYTHON="$VENV/bin/python"
fi

mkdir -p "$DATA_ROOT"
printf '%s\n' "$PYTHON" >"$DATA_ROOT/python-path.txt"

codex plugin marketplace add "$REPO_ROOT" --json
codex plugin add "image-context-compressor@image-context-tools" --json
"$PYTHON" "$MANAGE_HOOK" --install --python "$PYTHON" --compressor "$COMPRESSOR"

printf '\nInstallation complete.\n'
printf '1. Restart Codex.\n'
printf '2. Open Settings > Hooks.\n'
printf "3. Review and trust 'Compressing image for context'.\n"
