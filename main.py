"""Run without arguments to open the desktop application; use --help for CLI options."""

from qr_app.app import main

if __name__ == "__main__":
    raise SystemExit(main())
