# OuSen CLI

**Learn commands as you type.**

![Release](https://img.shields.io/badge/version-0.1.0-455B39)
![Platform](https://img.shields.io/badge/platform-Linux-455B39)
![License](https://img.shields.io/badge/license-MIT-B39B65)

OuSen CLI is a local, read-only terminal learning companion for Linux. It displays command syntax, option descriptions, positional arguments, and metadata-based validation as you type. It is designed for learners and practitioners in cybersecurity, Linux administration, networking, and DevOps who want to understand commands without repeatedly switching to documentation.

The live guide runs beside your shell in a Kitty split. A standalone terminal interface is also available without shell integration. OuSen does not execute the commands you enter.

## Screenshots

**Live mode — guidance beside the active shell**

![OuSen CLI Live Mode](docs/images/live-mode.png)

**Standalone mode — independent command learning interface**

![OuSen CLI Standalone Mode](docs/images/standalone-mode.png)

## Features

- Live, event-driven guidance through Zsh's Line Editor (ZLE).
- A read-only Kitty side panel with a standalone TUI alternative.
- A sticky validation bar showing recognized, incomplete, and unsupported input, as well as warnings.
- Recognition of known options, aliases, subcommands, and positional arguments.
- An extensible, versioned JSON command database covering 18 tools and 32 subcommand definitions.
- Local, session-aware Unix domain socket communication; no cloud service or API key is required.
- Opt-in shell integration, installation and uninstallation scripts, and 21 regression tests.

## Supported tools

| Area | Tools |
| --- | --- |
| Cybersecurity | `nmap`, `gobuster`, `hydra`, `ffuf`, `nikto`, `sqlmap`, `john`, `hashcat` |
| Linux | `find`, `grep`, `chmod`, `tar` |
| Networking | `curl`, `ssh`, `ss` |
| DevOps | `docker`, `kubectl`, `git` |

Support is based on curated command metadata, not a complete implementation of every tool's manual. Nmap and Gobuster entries carry specific reference versions; other entries are marked as reference-only or unverified. The application does not detect the locally installed tool version or require the referenced tools to be installed.

## Installation

### Requirements

- Linux and Bash for the installer.
- Python 3.10+ with `venv` and `pip` (the installer checks this minimum; the confirmed development environment is Python 3.14 on Ubuntu).
- For live mode: Zsh, Kitty with the `kitten` executable, and an available `XDG_RUNTIME_DIR`.
- Internet access or a suitable local package cache for the initial dependency installation. The guide itself works offline.

### Download

Clone the repository:

```bash
git clone https://github.com/YunusEmreDere/ousen-cli.git
cd ousen-cli
```

Keep the checkout in its intended permanent location.

### Install

For standalone mode only:

```bash
bash install.sh
```

For standalone and Zsh live integration:

```bash
bash install.sh --enable-zsh
```

The installer creates or reuses `.venv`, installs pinned Python dependencies, checks dependency consistency, and verifies the application version and command database. With `--enable-zsh`, it also adds a managed startup block to `.zshrc` (under `ZDOTDIR` when set), backing up existing content before a change. Repeated installations do not duplicate an unchanged managed block.

Do not run the installer with `sudo`. Kitty settings are never modified by the installer. A moved checkout requires reinstalling or updating the managed shell configuration.

### Kitty configuration (live mode only)

Review your existing Kitty configuration before editing `~/.config/kitty/kitty.conf` (or your custom configuration path). Enable password-based remote control:

```conf
allow_remote_control password
```

Ensure the `splits` layout is among your enabled layouts, for example:

```conf
enabled_layouts splits, tall, stack
```

Preserve other layouts and settings you already use. Optionally bind a keyboard shortcut to the guide toggle:

```conf
map ctrl+shift+o send_text all \x1b[99;6~
```

Choose another binding if this conflicts with an existing shortcut. Restart Kitty or reload its configuration before testing. OuSen generates a fresh random remote-control password for each panel launch; choose **Allow request** when Kitty prompts for authorization. Do not grant unrestricted remote control just to use OuSen.

## Usage

### Live mode

Open a new Kitty window running Zsh after installation. Alternatively, from the repository root in the current Zsh session, load the integration manually:

```zsh
source ./integrations/shells/zsh.zsh
```

Start the guide:

```bash
ousen start
```

Type a command in the original shell without pressing Enter, for example `nmap -sV -p` or `git status -s`. The guide updates as you type. The original shell remains responsible for command execution if you subsequently press Enter.

| Command | Description |
| --- | --- |
| `ousen start` | Open the guide and enable the shell integration. |
| `ousen stop` | Disable the integration and request panel shutdown. |
| `ousen toggle` | Open or close the guide. |
| `ousen status` | Inspect the session, IPC, shell hook, and bridge status. |
| `ousen list` | List tools in the command database. |
| `ousen --version` | Print the OuSen version. |
| `ousen --help` | Show available commands. |

The optional `Ctrl+Shift+O` shortcut toggles the guide while preserving the command buffer and cursor position. Use `ousen stop` to stop live monitoring when you no longer need it.

### Standalone mode

From the repository root:

```bash
.venv/bin/python main.py
```

Enter commands in the TUI input field to inspect their metadata. No Kitty remote control or shell hook is needed. Press `Ctrl+Q` to quit.

### Validation

| Status | Meaning |
| --- | --- |
| `READY` | Waiting for input. |
| `RECOGNIZED` | Known requirements are satisfied, or an informational option was recognized. |
| `INCOMPLETE` | A known required element or option value is missing. |
| `WARNING` | Some input cannot be fully assessed against the database. |
| `UNSUPPORTED` | The command is not in the database. |

**Recognized does not mean valid, safe, or guaranteed to execute successfully.** OuSen checks only the metadata it knows; consult the tool's documentation for authoritative syntax and behavior.

## Architecture

```mermaid
flowchart LR
    Z[Zsh ZLE hook] -->|Local command buffer| B[Python bridge]
    B --> P[Command parser]
    D[(JSON command database)] --> P
    P -->|Recognized metadata| E[IPC encoder]
    E -->|Unix domain socket| S[IPC server]
    S --> V[Validator and guide]
    D --> V
    V --> T[Textual and Rich TUI]
    I[Standalone input] --> P2[Local command parser]
    D --> P2
    P2 --> V
    K[Kitty launcher] -.->|Opens live panel| T
```

In standalone mode, the input is parsed within the application before validation and rendering. In live mode, a persistent Python bridge parses the local shell buffer and sends sanitized metadata to the panel. The panel resolves known definitions, validates them, and renders the guide. Textual manages the UI and events; Rich provides styled terminal text. The IPC server runs in a separate thread and hands UI updates back to the application thread.

| Component | Responsibility |
| --- | --- |
| `core/` | JSON loading, schema-version checks, tokenization, parsing, validation. |
| `commands/` | Command definitions, option metadata, syntax, examples, documentation references. |
| `ipc/` | Versioned JSON protocol, Unix socket client/server, session paths, readiness checks. |
| `integrations/` | Zsh hook, persistent bridge, terminal adapters, panel lifecycle, setup tooling. |
| `ui/` | Textual application, Rich rendering and terminal theme. |
| `tests/` | Regression tests and IPC demonstration scripts. |

The core command model is independent of the Kitty launcher. The current live integration targets Kitty and Zsh; other adapters are not implemented in this release.

## Privacy and security

- The guide does not execute entered commands, upload command text, or use a remote analytics service.
- When live mode is enabled, the Zsh hook forwards the raw single-line buffer to a **local** Python bridge. Normal IPC command updates contain known command/subcommand names, canonical options, argument names, and status indicators rather than raw argument values or unknown command names. The standalone input also stays local.
- Session sockets use a per-user runtime directory (`0700`) and socket permissions (`0600`). A session lock prevents duplicate IPC servers for the same session.
- The versioned protocol checks message structure and imposes a 16 KiB message size limit. The panel filters recognized metadata against the command database.
- The Kitty launcher uses a fresh random password rather than a shared hardcoded credential. The user retains control over the remote-control request.

These protections reduce exposure; they do not make OuSen a sandbox or protect against malicious code already running under your user account. Secrets typed into a shell can still be exposed through shell history, process arguments, terminal logging, or other local tools. Stop the guide before entering sensitive commands if you do not want the bridge to process the buffer. The application does not provide a guarantee of secret isolation.

Security-related reference material is intended for learning and authorized assessments only. Always obtain appropriate permission before testing systems.

## Extending the command database

Add a JSON file to `commands/` using schema version `1`. For a minimal example:

```json
{
  "schema_version": 1,
  "name": "pwd",
  "title": "Print Working Directory",
  "version": "Reference (not runtime-tested)",
  "category": "Linux",
  "description": "Print the current working directory.",
  "syntax": "pwd [options]",
  "documentation": "https://www.gnu.org/software/coreutils/manual/html_node/pwd-invocation.html",
  "arguments": [],
  "flags": [
    {
      "flag": "-P",
      "aliases": [],
      "description": "Print the physical directory without symbolic links.",
      "category": "Path resolution",
      "takes_value": false,
      "required": false,
      "priority": 3
    }
  ],
  "subcommands": [],
  "examples": []
}
```

Use the existing JSON definitions as a reference for optional fields, value hints, positional arguments, and subcommands. Priority controls the display order; it is not a measured usage frequency. Keep command names unique, use trusted documentation, and restart the guide to reload definitions. Run the tests after any database changes. Schema-version validation is not exhaustive field-level validation.

## Testing

After installing dependencies, run from the repository root:

```bash
.venv/bin/python -m unittest discover -s tests -v
```

The regression suite covers parsing, validation, protocol serialization, privacy checks, message limits, and IPC lifecycle behavior. The 21 tests passed in the development environment. Live Kitty/Zsh interaction and installation workflows were checked manually; they are not covered by the automated suite.

## Uninstallation

Stop active OuSen sessions before uninstalling. From the repository root:

```bash
bash uninstall.sh
```

To also remove the local virtual environment:

```bash
bash uninstall.sh --remove-venv
```

Open a new Zsh session afterward. The uninstaller removes the managed shell startup block and optionally `.venv`; it preserves the source checkout and Kitty settings. Manually added shell source lines and Kitty shortcuts must be removed manually if no longer wanted. Configuration backups are retained.

## Known limitations

- Linux is the current target. Live mode requires Zsh and Kitty; Bash, Fish, tmux, macOS and WSL support are not verified or implemented as dedicated integrations.
- The parser is not a full shell interpreter. Combined short options, attached short-option values, nested subcommands, complex pipelines, shell expansions, and alternative required-option groups are not fully supported.
- Multiline buffers are skipped in live mode. Zsh coprocess-based plugins may conflict with the bridge.
- The command database is curated rather than exhaustive. Reference definitions may differ from the installed tool's version; no runtime tool-version detection is provided.
- Command values are not semantically validated, and a recognized command is not a safety verdict.
- Kitty approval is required for each new panel launch in the tested configuration.
- The initial installer relies on a local checkout rather than a PyPI distribution or system-wide executable.

## License

Released under the [MIT License](LICENSE). See [CHANGELOG.md](CHANGELOG.md) for release history.
