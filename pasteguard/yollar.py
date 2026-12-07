"""Where the program keeps its files. Shared by the tray app and the MCP server (no Qt here)."""

import os
from pathlib import Path

from . import AD


def veri_dizini():
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / AD
