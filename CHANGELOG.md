# Changelog

Notable changes to OuSen CLI are documented here.

## [0.1.0] — Initial release

### Added

- Standalone terminal learning interface built with Textual and Rich.
- Read-only live command guidance in Kitty with a Zsh line-editor hook.
- Session-aware Unix domain socket IPC with a persistent local Python bridge.
- Commands for starting, stopping, toggling, inspecting, and listing the guide.
- Optional keyboard shortcut that preserves the shell command buffer.
- Versioned JSON database covering 18 tools and 32 subcommand definitions across cybersecurity, Linux, networking, and DevOps.
- Known-option and alias recognition, positional argument detection, missing-value checks, and sticky validation status.
- Installation and uninstallation scripts with opt-in managed Zsh integration and configuration backups.
- A regression suite of 21 automated tests.

### Security and reliability

- Sanitized metadata-only command updates over local IPC.
- Per-user socket directory permissions, restricted socket permissions, session identifier checks, and duplicate-server locking.
- Protocol-version and message structure checks with a message-size limit.
- Random Kitty remote-control passwords with user authorization instead of a shared test password.
- Thread-safe shutdown signaling for the IPC server lifecycle.

### Known limitations

- Live integration is limited to Kitty and Zsh on Linux.
- Metadata-based validation is not a full shell parser or an execution/safety guarantee.
- Combined short flags, nested subcommands, multiline buffers, and some alternative argument forms are not supported.
- Reference command definitions are not exhaustively runtime-tested across upstream tool versions.
- The release is installed from a local checkout; no PyPI distribution is provided.
