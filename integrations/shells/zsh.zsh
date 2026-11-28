# OuSen CLI - Zsh integration

autoload -Uz add-zle-hook-widget

typeset -g _OUSEN_ROOT="${${(%):-%N}:A:h:h:h}"
typeset -g _OUSEN_LAST_BUFFER=""
typeset -g _OUSEN_BRIDGE_PID=""
typeset -g _OUSEN_ENABLED=0


_ousen_on_redraw() {
    emulate -L zsh

    [[ "$_OUSEN_ENABLED" == 1 ]] || return 0

    if [[ "$BUFFER" == "$_OUSEN_LAST_BUFFER" ]]; then
        return 0
    fi

    _OUSEN_LAST_BUFFER="$BUFFER"

    # Skip multiline buffers in the initial implementation.
    if [[ "$BUFFER" == *$'\n'* ]]; then
        return 0
    fi

    # Stop forwarding if the bridge is unavailable.
    if ! kill -0 "$_OUSEN_BRIDGE_PID" 2>/dev/null; then
        _OUSEN_ENABLED=0
        return 0
    fi

    print -r -p -- "$BUFFER" 2>/dev/null || true

    return 0
}


ousen_enable() {
    emulate -L zsh

    if [[ "$_OUSEN_ENABLED" == 1 ]]; then
        print "OuSen CLI integration is already enabled."
        return 0
    fi

    local socket_path="${1:-}"
    local python_path="$_OUSEN_ROOT/.venv/bin/python"

    if [[ ! -x "$python_path" ]]; then
        print "Error: Python environment not found."
        return 1
    fi

    # Automatically discover the session socket.
    if [[ -z "$socket_path" ]]; then
        socket_path=$(
            cd "$_OUSEN_ROOT" || exit 1

            "$python_path" - <<'PY'
import os

from ipc.session import get_socket_path
from integrations.terminals import kitty

session_id = os.environ.get("OUSEN_SESSION_ID")

if not session_id and kitty.is_available():
    session_id = kitty.get_session_id()

print(get_socket_path(session_id))
PY
        ) || {
            print "Error: Unable to discover OuSen session."
            return 1
        }
    fi

    # Verify that the session socket exists.
    if [[ ! -S "$socket_path" ]]; then
        print "Error: Invalid OuSen socket path."
        return 1
    fi

    # Start the persistent Python bridge.
    coproc (
        cd "$_OUSEN_ROOT" || exit 1

        exec "$python_path" \
            -m integrations.bridge \
            "$socket_path" \
            >/dev/null 2>&1
    )

    _OUSEN_BRIDGE_PID=$!
    _OUSEN_LAST_BUFFER=""
    _OUSEN_ENABLED=1

    add-zle-hook-widget -d line-pre-redraw _ousen_on_redraw
    add-zle-hook-widget line-pre-redraw _ousen_on_redraw

    print "OuSen CLI integration enabled."
}


ousen_disable() {
    emulate -L zsh

    _OUSEN_ENABLED=0

    add-zle-hook-widget -d line-pre-redraw _ousen_on_redraw

    if [[ -n "$_OUSEN_BRIDGE_PID" ]]; then
        kill "$_OUSEN_BRIDGE_PID" 2>/dev/null
    fi

    _OUSEN_BRIDGE_PID=""
    _OUSEN_LAST_BUFFER=""

    print "OuSen CLI integration disabled."
}