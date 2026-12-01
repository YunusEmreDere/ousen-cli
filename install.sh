#!/usr/bin/env bash
# Install OuSen CLI in its current checkout.
set -euo pipefail

ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd "$ROOT"

case "${1:-}" in
    '') enable_zsh=0 ;;
    --enable-zsh) enable_zsh=1 ;;
    -h|--help)
        printf '%s\n' 'Usage: bash install.sh [--enable-zsh]' \
            'Install dependencies locally; optionally register the Zsh integration.'
        exit 0 ;;
    *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo 'Too many arguments.' >&2; exit 2; }
[[ $EUID -ne 0 ]] || { echo 'Do not run this installer as root or with sudo.' >&2; exit 1; }
[[ $(uname -s) == Linux ]] || { echo 'OuSen CLI v0.1.0 targets Linux.' >&2; exit 1; }
PYTHON=${PYTHON:-python3}
command -v "$PYTHON" >/dev/null || { echo 'Python 3 is required.' >&2; exit 1; }
"$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else "Python 3.10 or newer is required.")'
[[ -f main.py && -f requirements.txt && -f integrations/shells/zsh.zsh ]] || {
    echo 'Run this installer from a complete OuSen CLI checkout.' >&2; exit 1;
}
if [[ $enable_zsh == 1 ]]; then
    command -v zsh >/dev/null || { echo 'Zsh is required for --enable-zsh.' >&2; exit 1; }
fi
if [[ -L .venv || ( -e .venv && ! -f .venv/pyvenv.cfg ) ]]; then
    echo 'Refusing to use an unexpected .venv path.' >&2; exit 1
fi
if [[ ! -e .venv ]]; then
    "$PYTHON" -m venv .venv || { echo 'Unable to create venv. Install your distribution Python venv package.' >&2; exit 1; }
fi
VENV_PY="$ROOT/.venv/bin/python"
[[ -x "$VENV_PY" ]] || { echo 'Existing .venv is incomplete. Repair or recreate it manually.' >&2; exit 1; }
"$VENV_PY" -c 'import sys; sys.exit(0 if sys.prefix != sys.base_prefix and sys.version_info >= (3, 10) else "Invalid or unsupported virtual environment.")'
"$VENV_PY" -m pip install -r requirements.txt
"$VENV_PY" -m pip check
"$VENV_PY" main.py --version
"$VENV_PY" -m integrations.list_commands
if [[ $enable_zsh == 1 ]]; then
    "$VENV_PY" integrations/setup_zsh.py install
fi
printf '\n%s\n' 'Installation complete.' 'Keep this checkout at its current location.'
printf 'Standalone: %q %q\n' "$VENV_PY" "$ROOT/main.py"
printf 'Current Zsh session: source %s\n' "$("$VENV_PY" -c 'import shlex,sys; print(shlex.quote(sys.argv[1]))' "$ROOT/integrations/shells/zsh.zsh")"
printf '%s\n' 'For live mode, review Kitty configuration first, then run: ousen start' 'No Kitty settings were changed.'
