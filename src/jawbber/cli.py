"""The `jawbber` command: start the server and open the dashboard."""

import argparse
import threading
import webbrowser

import uvicorn

from jawbber.api import Services, create_app
from jawbber.workspace import Workspace


def main() -> None:
    parser = argparse.ArgumentParser(prog="jawbber", description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true", help="don't open the dashboard")
    options = parser.parse_args()

    workspace = Workspace()
    url = f"http://127.0.0.1:{options.port}"
    print(f"Jawbber is running at {url}. Press Ctrl+C to stop.\nYour data is in {workspace.root}.")
    if not options.no_browser:
        threading.Timer(1, webbrowser.open, [url]).start()
    app = create_app(Services(workspace), options.port)
    uvicorn.run(app, host="127.0.0.1", port=options.port, log_level="warning")
