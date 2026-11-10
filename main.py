"""CLI entry point: interactive input, full trace, PNG output, demos, or local web UI."""

import argparse
from pathlib import Path

from qr_core import DEMO_TEXTS, EncodingLog, QRInputError, generate_qr
from qr_image import save_png


def run_demos(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for index, text in enumerate(DEMO_TEXTS, start=1):
        log = EncodingLog()
        try:
            result = generate_qr(text, log)
            save_png(result.matrix, directory / f"demo_{index}.png")
            status = "SUCCESS"
        except QRInputError as exc:
            status = f"EXPECTED FAILURE: {exc}"
        (directory / f"demo_{index}.txt").write_text(log.text(), encoding="utf-8")
        print(f"demo_{index}: {status}")


def main() -> int:
    parser = argparse.ArgumentParser(description="QR application 1.0: Version 1-L, byte mode, mask 0")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--text", help="Exact text to encode; otherwise prompt at the command line")
    mode.add_argument("--demo", action="store_true", help="Write the five specified demonstration logs")
    mode.add_argument("--web", action="store_true", help="Start the local browser interface")
    parser.add_argument("--output", type=Path, default=Path("output/qr.png"))
    parser.add_argument("--log", type=Path, help="Optionally save the trace (includes your text)")
    parser.add_argument("--demo-dir", type=Path, default=Path("demos"))
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open-browser", action="store_true", help="Open the browser after the local server is ready")
    args = parser.parse_args()
    try:
        if args.web:
            from web_app import serve
            serve(args.port, open_browser=args.open_browser)
            return 0
        if args.demo:
            run_demos(args.demo_dir)
            return 0
        text = args.text if args.text is not None else input("Text (ISO-8859-1, 1-17 bytes): ")
        log = EncodingLog()
        try:
            result = generate_qr(text, log)
        except QRInputError as exc:
            print(log.text())
            print(f"Cannot generate QR: {exc}")
            return 2
        finally:
            if args.log:
                args.log.parent.mkdir(parents=True, exist_ok=True)
                args.log.write_text(log.text(), encoding="utf-8")
        print(log.text())
        save_png(result.matrix, args.output)
        print(f"Saved PNG: {args.output.resolve()}")
        return 0
    except (OSError, EOFError) as exc:
        print(f"Unable to complete request: {exc}")
        return 1
    except KeyboardInterrupt:
        print("\nStopped.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
