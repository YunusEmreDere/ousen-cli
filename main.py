import argparse

from ui.app import OuSenApp
from version import __version__


def main():
    parser = argparse.ArgumentParser(
        prog="ousen",
        description="Learn commands as you type."
    )

    parser.add_argument(
        "--live",
        action="store_true",
        help="Start the read-only live guide."
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"OuSen CLI {__version__}"
    )

    args = parser.parse_args()

    app = OuSenApp(live_mode=args.live)
    app.run()


if __name__ == "__main__":
    main()