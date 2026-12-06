#!/usr/bin/env sh
set -eu

REPO_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
MANAGE_HOOK="$REPO_ROOT/scripts/manage_hook.py"
CODEX_HOME_DIR=${CODEX_HOME:-"$HOME/.codex"}

if [ -x "$CODEX_HOME_DIR/image-context-compressor/venv/bin/python" ]; then
    PYTHON="$CODEX_HOME_DIR/image-context-compressor/venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
    PYTHON=python3
elif command -v python >/dev/null 2>&1; then
    PYTHON=python
else
    echo "Python 3 was not found." >&2
    exit 1
fi

"$PYTHON" "$MANAGE_HOOK" --remove

if command -v codex >/dev/null 2>&1; then
    codex plugin remove "image-context-compressor@image-context-tools" || true
    codex plugin marketplace remove "image-context-tools" || true
fi

printf 'Uninstall complete. Restart Codex to reload hooks.\n'
