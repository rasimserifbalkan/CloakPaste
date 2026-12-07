"""Windows start-up entry point (run by pythonw, no console window)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pasteguard.main import main  # noqa: E402

sys.exit(main())
