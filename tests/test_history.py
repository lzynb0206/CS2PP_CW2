"""Persistence, request accounting, corruption protection and pandas aggregation."""

from datetime import datetime
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID

from qr_app.services.generation import generate
from qr_app.services.history import HistoryError, HistoryStore, _writer_lock, summarize


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "data" / "history.csv"
        self.store = HistoryStore(self.path)

    def test_restart_preserves_exact_text_and_required_fields(self):
        texts = ["known", "NA", "", ' a,"b"\n\u00a0ñ ', "α中文", "=SUM(A1:A2)", "001", "x\x00y", "a\rb", "a\r\nb"]
        for text in texts:
            generate(text, history=self.store)
        frame = HistoryStore(self.path).read()
        self.assertEqual(frame["text"].tolist(), texts)
        self.assertEqual(frame["success"].tolist(), ["true", "true", "false", "true", "false", "true", "true", "true", "true", "true"])
        self.assertEqual(frame["id"].nunique(), len(texts))
        for row in frame.to_dict("records"):
            self.assertEqual(UUID(row["id"]).version, 4)
            self.assertIsNotNone(datetime.fromisoformat(row["timestamp"]).tzinfo)
            self.assertEqual((row["version"], row["ecc_level"]), ("1", "L") if row["success"] == "true" else ("", ""))
            if row["success"] == "true":
                self.assertIn(row["mask"], list(map(str, range(8))))
            else:
                self.assertEqual(row["mask"], "")
            self.assertEqual(json.loads(row["options"])["source"], "desktop")
        self.assertEqual(frame.iloc[4]["input_bytes"], "")
        self.assertNotEqual(frame.iloc[4]["error"], "")

    def test_atomic_failure_preserves_old_history_and_qr(self):
        generate("known", history=self.store)
        original = self.path.read_bytes()
        with patch("qr_app.services.files.os.replace", side_effect=OSError("disk full")):
            outcome = generate("next", history=self.store)
        self.assertTrue(outcome.successful)
        self.assertIn("disk full", outcome.history_error)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(list(self.path.parent.glob(".history.csv.*")), [])

    def test_corrupt_history_is_reported_without_overwriting(self):
        generate("known", history=self.store)
        valid = self.path.read_text()
        for damaged in ("", "wrong,columns\n1,2\n", valid.replace("true", "unknown"),
                        valid.replace("ISO-8859-1", "bad\"quote")):
            with self.subTest(damaged=damaged[:30]):
                self.path.write_text(damaged)
                with self.assertRaises(HistoryError):
                    self.store.read()
                outcome = generate("known", history=self.store)
                self.assertTrue(outcome.successful)
                self.assertIsNotNone(outcome.history_error)
                self.assertEqual(self.path.read_text(), damaged)

    def test_writer_contention_does_not_lose_existing_requests(self):
        generate("first", history=self.store)
        with _writer_lock(self.path):
            blocked = generate("blocked", history=HistoryStore(self.path))
        self.assertTrue(blocked.successful)
        self.assertIsNotNone(blocked.history_error)
        generate("second", history=HistoryStore(self.path))
        self.assertEqual(self.store.read()["text"].tolist(), ["first", "second"])

    def test_render_failure_is_recorded_once(self):
        with patch("qr_app.services.generation.png_bytes", side_effect=RuntimeError("render failed")):
            outcome = generate("known", history=self.store)
        self.assertFalse(outcome.successful)
        frame = self.store.read()
        self.assertEqual(len(frame), 1)
        self.assertEqual(frame.iloc[0]["success"], "false")
        self.assertEqual(frame.iloc[0]["error"], "render failed")

    def test_empty_and_mixed_day_analytics(self):
        summary = summarize(self.store.read())
        self.assertEqual(summary.total, 0)
        self.assertTrue(summary.daily.empty)
        cases = [("2026-11-10", "L", True), ("2026-11-10", "M", False),
                 ("2026-11-12", "Q", True), ("2026-11-12", "L", True)]
        for date, level, success in cases:
            self.store.record("known", successful=success, timestamp=date + "T23:30:00-05:00",
                              options={}, ecc_level=level)
        summary = summarize(self.store.read())
        self.assertEqual((summary.total, summary.succeeded, summary.failed), (4, 3, 1))
        self.assertEqual(summary.ecc_counts.tolist(), [2, 1, 1, 0])
        self.assertEqual(summary.daily.index.tolist(), ["2026-11-10", "2026-11-12"])
        self.assertEqual(summary.daily["true"].tolist(), [1, 2])
        self.assertEqual(summary.daily["false"].tolist(), [1, 0])
