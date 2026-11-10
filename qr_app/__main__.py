"""Allow `python -m qr_app` to launch the desktop application."""

from qr_app.app import main

raise SystemExit(main())
