"""History persistence and analytics, isolated from the user's CSV."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from qr_app.services.history import HistoryError, HistoryStore, summarize


class HistoryTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "history.csv"
        self.store = HistoryStore(self.path)
        self.stamp = "2026-12-08T00:05:00+08:00"

    def test_csv_preserves_literal_text_and_requested_settings(self):
        options = {"version_requested": "auto"}
        texts = ["NA", 'ñ,"QR"\n ']
        for text in texts:
            self.store.record(text, successful=True, timestamp=self.stamp, options=options)

        rows = HistoryStore(self.path).read()
        self.assertEqual(rows["text"].tolist(), texts)
        self.assertEqual(rows["input_bytes"].tolist(), ["2", "8"])
        self.assertEqual(json.loads(rows.loc[1, "options"]), options)
        self.assertEqual(rows.loc[1, "version"], "1")

    def test_invalid_csv_is_not_replaced_when_appending(self):
        original = b"timestamp,text\n2026-12-08,do not discard\n"
        self.path.write_bytes(original)
        with self.assertRaises(HistoryError):
            self.store.record("new", successful=True, timestamp=self.stamp, options={})
        self.assertEqual(self.path.read_bytes(), original)

    def test_summary_counts_unresolved_failures_on_their_local_day(self):
        self.store.record("ok", successful=True, timestamp=self.stamp, options={}, ecc_level="Q")
        self.store.record("α", successful=False, timestamp="2026-12-07T23:55:00+08:00",
                          options={}, version=None, ecc_level=None, mask=None, error="Unsupported")

        summary = summarize(self.store.read())
        self.assertEqual((summary.total, summary.succeeded, summary.failed), (2, 1, 1))
        self.assertEqual(summary.ecc_counts.to_dict(), {"L": 0, "M": 0, "Q": 1, "H": 0, "Unresolved": 1})
        self.assertEqual(summary.daily.to_dict("index"), {
            "2026-12-07": {"true": 0, "false": 1},
            "2026-12-08": {"true": 1, "false": 0},
        })
