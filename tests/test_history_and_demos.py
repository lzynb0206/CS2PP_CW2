from contextlib import redirect_stdout
from datetime import datetime, timezone
from io import StringIO
import multiprocessing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qr_app.app import main
from qr_app.services.history import HistoryStore, _writer_lock


def record_request(path, text, ready=None):
    store = HistoryStore(path)
    if ready is not None:
        ready.set()
    store.record(text, successful=True, timestamp=datetime.now(timezone.utc).isoformat(), options={})


class HistoryAndDemoTests(unittest.TestCase):
    def test_concurrent_writers_preserve_every_request(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            record_request(path, "existing request")
            context = multiprocessing.get_context("spawn")
            ready = context.Event()
            writer = context.Process(target=record_request, args=(path, "other window", ready))
            try:
                with _writer_lock(path):
                    writer.start()
                    self.assertTrue(ready.wait(timeout=30))
                    writer.join(timeout=0.2)
                    self.assertTrue(writer.is_alive(), "The second writer should wait for the lock")
                record_request(path, "this window")
                writer.join(timeout=30)
                self.assertEqual(writer.exitcode, 0)
            finally:
                if writer.is_alive():
                    writer.terminate()
                    writer.join()
            frame = HistoryStore(path).read()
            self.assertCountEqual(frame["text"], ["existing request", "this window", "other window"])
            self.assertEqual(frame["id"].nunique(), 3)

    def test_rerunning_demos_removes_only_images_that_now_fail(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            other_file = folder / "my-qr.png"
            other_file.write_bytes(b"keep this image")
            args = ["--demo", "--demo-dir", directory, "--history-file", str(folder / "history.csv")]
            with redirect_stdout(StringIO()):
                self.assertEqual(main(args), 0)
                self.assertTrue((folder / "demo_5.png").is_file())
                self.assertEqual(main([*args, "--qr-version", "1", "--ecc", "L", "--mask", "0"]), 0)
            self.assertEqual(sorted(p.name for p in folder.glob("demo_*.png")),
                             ["demo_1.png", "demo_2.png", "demo_3.png"])
            self.assertIn("Capacity exceeded", (folder / "demo_5.txt").read_text(encoding="utf-8"))
            self.assertEqual(other_file.read_bytes(), b"keep this image")
