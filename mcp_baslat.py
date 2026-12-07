"""MCP entry point that works from any working directory (Claude starts servers from its own).

    python D:\\Projects\\pasteguard\\mcp_baslat.py --kok <folder> [--kok <folder>]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pasteguard.mcp_sunucu import main  # noqa: E402

sys.exit(main())
