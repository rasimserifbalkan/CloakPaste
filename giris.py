"""Release entry point, compiled by araclar/derle.py into one exe (CloakPaste.exe) with two roles.
Not named after the package (the product was PasteGuard, like the package pasteguard): on a case-insensitive disk that shadows the pasteguard package for tools
such as setuptools.

    CloakPaste.exe                  tray app
    CloakPaste.exe --mcp --kok ...  MCP server for Claude (stdio)

One exe means one integrity signature and one license check for both.
"""

import sys

if __name__ == "__main__":
    if "--mcp" in sys.argv[1:]:
        sys.argv.remove("--mcp")
        from pasteguard.mcp_sunucu import main
    else:
        from pasteguard.main import main
    sys.exit(main())
