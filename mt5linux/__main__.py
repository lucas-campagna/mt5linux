"""Command-line entrypoint for the mt5linux RPyC classic server and Linux CLI."""

from __future__ import annotations

import sys

if sys.platform == "win32":
    # Windows/Wine path: run the existing RPyC ClassicServer
    from rpyc.cli.rpyc_classic import ClassicServer

    if __name__ == "__main__":
        ClassicServer.run()
else:
    # Linux path: run the Docker CLI
    from mt5linux._cli import main

    if __name__ == "__main__":
        main()