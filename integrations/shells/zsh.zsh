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

    # Verify the Python environment.
    if [[ ! -x "$python_path" ]]; then
        print "Error: Python environment not found."
        return 1
    fi

    # Automatically discover the session socket.
    if [[ -z "$socket_path" ]]; then
        socket_path=$(
            cd "$_OUSEN_ROOT" &&
            "$python_path" -m integrations.resolve socket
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

ousen() {
    emulate -L zsh

    local action="${1:---help}"
    local python_path="$_OUSEN_ROOT/.venv/bin/python"

    if [[ ! -x "$python_path" ]]; then
        print "Error: Python environment not found."
        return 1
    fi

    case "$action" in

        start)
            (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -m integrations.launcher
            ) || return 1

            ousen_enable
            ;;

        stop)
            ousen_disable

            (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -m integrations.stop
            )
            ;;

        toggle)
            local socket_path

            socket_path=$(
                cd "$_OUSEN_ROOT" &&
                "$python_path" -m integrations.resolve socket
            ) || return 1

            if (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -c '
        import sys
        from pathlib import Path
        from ipc.readiness import is_server_ready

        sys.exit(
            0 if is_server_ready(Path(sys.argv[1])) else 1
        )
        ' "$socket_path"
            ); then

                ousen stop

            else

                ousen_disable
                ousen start

            fi
            ;;

        status)
            (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -m integrations.status
            ) || return 1

            if [[ "$_OUSEN_ENABLED" == 1 ]] &&
                kill -0 "$_OUSEN_BRIDGE_PID" 2>/dev/null; then

                print "Shell Hook  : Enabled"
                print "Bridge      : Running"

            else

                print "Shell Hook  : Inactive"
                print "Bridge      : Stopped"

            fi
            ;;

        list)
            (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -m integrations.list_commands
            )
            ;;

        --version|-v)
            (
                cd "$_OUSEN_ROOT" &&
                "$python_path" -c \
                    'from version import __version__; print(f"OuSen CLI {__version__}")'
            )
            ;;

        --help|-h|help)
            print "OuSen CLI"
            print "Learn commands as you type."
            print ""
            print "Usage: ousen <command>"
            print ""
            print "Commands:"
            print "  start       Launch the guide and enable integration"
            print "  stop        Stop the guide and disable integration"
            print "  toggle      Toggle the guide panel"
            print "  status      Display session and connection status"
            print "  list        List supported command-line tools"
            print ""
            print "Options:"
            print "  -h, --help      Show this help message"
            print "  -v, --version   Show application version"
            ;;

        *)
            print "Error: Unknown command '$action'."
            print "Run 'ousen --help' for available commands."
            return 1
            ;;

    esac
}

# Toggle the OuSen guide without executing the command buffer.
_ousen_toggle_widget() {
    emulate -L zsh

    local saved_buffer="$BUFFER"
    local saved_cursor="$CURSOR"

    zle -I

    ousen toggle

    BUFFER="$saved_buffer"
    CURSOR="$saved_cursor"

    zle reset-prompt
}

# Register the custom ZLE widget.
zle -N _ousen_toggle_widget

# Bind the OuSen toggle shortcut.
bindkey $'\e[99;6~' _ousen_toggle_widget