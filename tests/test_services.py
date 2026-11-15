"""Shared service behavior, explicit exports and CLI entry-point compatibility."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from qr_app.app import main
from qr_app.services.files import export_image, export_log
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


class ServiceTests(unittest.TestCase):
    def test_success_and_failure_exports(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            success = generate("known")
            export_image(success, folder / "known.png")
            self.assertEqual((folder / "known.png").read_bytes(), success.png)
            failure = generate("From α to ɷ...")
            self.assertFalse(failure.successful)
            export_log(failure, folder / "failure.txt")
            self.assertIn("Encodable prefix", (folder / "failure.txt").read_text())
            with self.assertRaises(ValueError):
                export_image(failure, folder / "invalid.png")
            self.assertFalse((folder / "invalid.png").exists())

    def test_failed_replace_preserves_existing_file_and_cleans_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "saved.png"
            path.write_bytes(b"previous file")
            with patch("qr_app.services.files.os.replace", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    export_image(generate("known"), path)
            self.assertEqual(path.read_bytes(), b"previous file")
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_cli_input_and_error_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            folder = Path(directory)
            with patch("builtins.input", return_value="known"):
                self.assertEqual(main(["--cli", "--output", str(folder / "qr.png"), "--history-file", str(folder / "history.csv")]), 0)
            self.assertTrue((folder / "qr.png").exists())
            self.assertEqual(main(["--text", "α", "--log", str(folder / "error.txt"), "--history-file", str(folder / "history.csv")]), 2)
            self.assertIn("ERROR", (folder / "error.txt").read_text())
            records = HistoryStore(folder / "history.csv").read()
            self.assertEqual(records["success"].tolist(), ["true", "false"])

    def test_manual_zero_demo_images_match_v1_and_logs_include_scores(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(StringIO()):
            self.assertEqual(main(["--demo", "--qr-version", "1", "--ecc", "L", "--mask", "0", "--demo-dir", directory, "--history-file", str(Path(directory) / "history.csv")]), 0)
            for source in (root / "demos").glob("*.png"):
                self.assertEqual((Path(directory) / source.name).read_bytes(), source.read_bytes())
            for index in range(1, 6):
                log = (Path(directory) / f"demo_{index}.txt").read_text()
                self.assertIn("All mask penalties" if index <= 3 else "ERROR", log)
            self.assertEqual(len(HistoryStore(Path(directory) / "history.csv").read()), 5)
