"""Verify readable settings, exact modules/margins and accurate history options."""

from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from matplotlib.image import imread

from qr_app.core.appearance import Appearance, PRESETS, luminance, rgb
from qr_app.core.encoder import generate_qr
from qr_app.core.render import png_bytes
from qr_app.services.generation import generate
from qr_app.services.history import HistoryStore


class AppearanceTests(unittest.TestCase):
    def test_contrast_and_invalid_settings(self):
        self.assertEqual(luminance("#000000"), 0)
        self.assertEqual(luminance("#ffffff"), 1)
        self.assertEqual(Appearance().contrast, 21)
        invalid = [Appearance("#ffffff", "#000000"), Appearance("#777777"),
                   Appearance("#000000", "#000000"), Appearance("red"),
                   Appearance(scale=3), Appearance(scale=65), Appearance(scale=True),
                   Appearance(quiet_zone=3), Appearance(quiet_zone=13), Appearance(frame="yes")]
        for style in invalid:
            with self.subTest(style=style), self.assertRaises(ValueError):
                style.validate()

    def test_warnings_explain_supported_risky_choices(self):
        self.assertIn("对比度", " ".join(Appearance("#767676").warnings()))
        self.assertIn("背景偏暗", " ".join(Appearance(background="#bbbbbb").warnings()))
        self.assertIn("较小", " ".join(Appearance(scale=4).warnings()))
        self.assertEqual(Appearance().warnings(), [])

    def test_all_presets_and_frames_preserve_every_module_and_quiet_zone(self):
        matrix = generate_qr("known").matrix
        original = matrix.copy()
        for preset in PRESETS.values():
            for frame in (False, True):
                style = replace(preset.appearance, frame=frame)
                with self.subTest(preset=preset.name, frame=frame):
                    image = np.rint(imread(BytesIO(png_bytes(matrix, appearance=style)), format="png") * 255).astype(np.uint8)
                    self.assertEqual(image.shape[:2], (style.pixels, style.pixels))
                    self.assertTrue((image[:, :, 3] == 255).all())
                    cells = np.zeros((style.modules, style.modules), dtype=int)
                    offset = style.quiet_zone + (2 if frame else 0)
                    cells[offset:offset + 21, offset:offset + 21] = original
                    if frame:
                        cells[0, :] = cells[-1, :] = 1
                        cells[:, 0] = cells[:, -1] = 1
                    expected = np.array([rgb(style.background), rgb(style.foreground)], dtype=np.uint8)[cells]
                    expected = np.repeat(np.repeat(expected, style.scale, axis=0), style.scale, axis=1)
                    np.testing.assert_array_equal(image[:, :, :3], expected)
                    np.testing.assert_array_equal(matrix, original)

    def test_unsafe_render_is_rejected_and_recorded_as_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoryStore(Path(directory) / "history.csv")
            style = Appearance("#ffffff", "#000000")
            outcome = generate("known", history=store, appearance=style)
            self.assertFalse(outcome.successful)
            self.assertIsNone(outcome.png)
            self.assertIn("反色", outcome.error)
            row = store.read().iloc[0]
            self.assertEqual(row["success"], "false")
            self.assertEqual(json.loads(row["options"])["appearance"]["foreground"], "#ffffff")

    def test_successful_history_contains_actual_render_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoryStore(Path(directory) / "history.csv")
            style = replace(PRESETS["warm"].appearance, frame=True)
            outcome = generate("known", history=store, appearance=style, options={"large_text": True})
            self.assertTrue(outcome.successful)
            options = json.loads(store.read().iloc[0]["options"])
            self.assertEqual(options["appearance"], style.options())
            self.assertEqual(options["image_scale"], style.scale)
            self.assertEqual(options["quiet_zone"], style.quiet_zone)
            self.assertTrue(options["large_text"])
