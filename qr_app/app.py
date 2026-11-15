"""Application entry point: desktop by default, explicit CLI and demo modes."""

import argparse
from pathlib import Path
import sys

from qr_app import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"QR Workbench {__version__}: native desktop + CLI")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--gui", action="store_true", help="Open the desktop window (default)")
    mode.add_argument("--cli", action="store_true", help="Read text interactively at the command line")
    mode.add_argument("--text", help="Encode exact text using the CLI")
    mode.add_argument("--demo", action="store_true", help="Generate five coursework demonstration logs")
    mode.add_argument("--decode", type=Path, help="Decode a V1/V2 L/M/Q/H byte-mode QR image (PNG/JPEG/BMP)")
    parser.add_argument("--decoded-output", type=Path, help="Save decoded text verbatim as UTF-8 (with --decode)")
    parser.add_argument("--output", type=Path, default=Path("output/qr.png"))
    parser.add_argument("--log", type=Path, help="Explicitly save the encoding/decoding trace, including text")
    parser.add_argument("--demo-dir", type=Path, default=Path("output/demos"))
    parser.add_argument("--mask", choices=["auto", *map(str, range(8))], default="auto", help="Lowest-penalty mask by default, or a manual mask 0–7")
    parser.add_argument("--qr-version", choices=["auto", "1", "2"], default="auto", help="Smallest fitting QR version by default (1 or 2)")
    parser.add_argument("--ecc", choices=["auto", "L", "M", "Q", "H"], default="auto", help="Lowest fitting ECC by default, or explicitly L/M/Q/H")
    parser.add_argument("--history-file", type=Path, help="CSV history path (default: project/data/generation_history.csv)")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    if args.decoded_output is not None and args.decode is None:
        parser.error("--decoded-output requires --decode")
    mask = None if args.mask == "auto" else int(args.mask)
    version = None if args.qr_version == "auto" else int(args.qr_version)
    ecc_level = None if args.ecc == "auto" else args.ecc
    try:
        # Codex-assisted reverse-decoding entry point; no generation history entry.
        if args.decode is not None:
            from qr_app.cli import run_decode
            return run_decode(args.decode, args.decoded_output, args.log)
        from qr_app.services.history import HistoryStore
        history = HistoryStore(args.history_file) if args.history_file else HistoryStore()
        if args.demo:
            from qr_app.cli import run_demos
            return run_demos(args.demo_dir, history, mask, version, ecc_level)
        if args.cli or args.text is not None:
            from qr_app.cli import run_cli
            return run_cli(args.text, args.output, args.log, history, mask, version, ecc_level)
        from qr_app.gui.application import run_desktop
        return run_desktop(history, mask, version, ecc_level)
    except ModuleNotFoundError as exc:
        print(f"Missing dependency: {exc.name}. Run: python -m pip install -r requirements.txt", file=sys.stderr)
        return 1
    except (OSError, EOFError) as exc:
        print(f"Unable to complete request: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130
