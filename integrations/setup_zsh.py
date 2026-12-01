"""Manage a single opt-in Zsh startup block without touching other settings."""

import argparse
import os
import shlex
import stat
import tempfile
from pathlib import Path

BEGIN = b"# >>> OuSen CLI >>>"
END = b"# <<< OuSen CLI <<<"
ROOT = Path(__file__).resolve().parents[1]


def managed_block(root: Path) -> bytes:
    script = str(root / "integrations/shells/zsh.zsh")
    if "\n" in script or "\r" in script:
        raise ValueError("Unsupported newline in installation path.")
    source = shlex.quote(script)
    return (
        f"{BEGIN.decode()}\n"
        f"if [[ -r {source} ]]; then\n"
        f"    source {source}\n"
        "fi\n"
        f"{END.decode()}\n"
    ).encode()


def write_config(path: Path, original: bytes, updated: bytes, existed: bool) -> None:
    """Back up existing content and atomically replace the resolved file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(path.stat().st_mode) if existed else 0o600
    if existed:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=path.parent, prefix=".zshrc.ousen-backup-", delete=False
        ) as backup:
            backup.write(original)
            print(f"Backup: {backup.name}")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(updated)
            os.fchmod(stream.fileno(), mode)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def configure(action: str, config: Path, root: Path = ROOT) -> None:
    # Follow an existing dotfile symlink without replacing the symlink itself.
    path = config.resolve()
    existed = path.exists()
    if existed and (not path.is_file() or path.stat().st_uid != os.getuid()):
        raise ValueError(f"Not a regular configuration file owned by the current user: {path}")
    original = path.read_bytes() if existed else b""
    block = managed_block(root)
    markers = BEGIN in original or END in original
    exact = original.count(block) == 1 and original.count(BEGIN) == 1 and original.count(END) == 1
    if markers and not exact:
        raise ValueError("Existing OuSen block differs or belongs to another checkout. Review it manually.")
    if action == "install":
        if exact:
            print("Zsh integration already registered.")
            return
        if b"integrations/shells/zsh.zsh" in original:
            raise ValueError("Possible manually configured OuSen integration. Review it before installing.")
        separator = b"\n" if original and not original.endswith(b"\n") else b""
        updated = original + separator + block
    else:
        if not exact:
            print("No managed Zsh integration found.")
            return
        updated = original.replace(block, b"", 1)
    write_config(path, original, updated, existed)
    print(f"Updated: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("install", "uninstall"))
    args = parser.parse_args()
    config = Path(os.environ.get("ZDOTDIR") or Path.home()) / ".zshrc"
    try:
        configure(args.action, config)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
