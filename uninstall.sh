#!/usr/bin/env bash
# Remove only the integration managed by the OuSen installer.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
cd "$ROOT"
case "${1:-}" in
    '') remove_venv=0 ;;
    --remove-venv) remove_venv=1 ;;
    -h|--help)
        printf '%s\n' 'Usage: bash uninstall.sh [--remove-venv]' \
            'Remove managed Zsh integration; optionally delete the local virtual environment.'
        exit 0 ;;
    *) printf 'Unknown option: %s\n' "$1" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo 'Too many arguments.' >&2; exit 2; }
[[ $EUID -ne 0 ]] || { echo 'Do not run this uninstaller as root or with sudo.' >&2; exit 1; }
PYTHON=${PYTHON:-python3}
command -v "$PYTHON" >/dev/null || { echo 'Python 3 is required.' >&2; exit 1; }
if [[ $remove_venv == 1 && ( -e .venv || -L .venv ) ]]; then
    [[ ! -L .venv && -d .venv && -f .venv/pyvenv.cfg ]] || {
        echo 'Refusing to remove an unexpected .venv path.' >&2; exit 1;
    }
fi
"$PYTHON" integrations/setup_zsh.py uninstall
if [[ $remove_venv == 1 && -d .venv ]]; then
    rm -rf -- .venv
    echo 'Removed the local virtual environment.'
fi
printf '%s\n' 'Open a new Zsh session to unload the integration.' \
    'The source checkout and Kitty settings were preserved.' \
    'Manually added source lines are not removed.'
