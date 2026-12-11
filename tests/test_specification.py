"""Check byte limits and automatic versus restricted selection."""

import unittest

from qr_app.core.specification import QRInputError, select_specification


class SpecificationTests(unittest.TestCase):
    def test_exact_capacity_and_one_byte_over(self):
        # Byte-mode limits from https://www.thonky.com/qr-code-tutorial/character-capacities
        limits = {1: (17, 14, 11, 7), 2: (32, 26, 20, 14)}
        for version, capacities in limits.items():
            for level, limit in zip("LMQH", capacities):
                with self.subTest(version=version, level=level):
                    spec = select_specification(limit, version, level)
                    self.assertEqual((spec.version, spec.ecc_level, spec.capacity), (version, level, limit))
                    with self.assertRaises(QRInputError):
                        select_specification(limit + 1, version, level)

    def test_automatic_selection_switches_versions_at_18_bytes(self):
        for count, version in ((1, 1), (17, 1), (18, 2), (32, 2)):
            with self.subTest(count=count):
                spec = select_specification(count)
                self.assertEqual((spec.version, spec.ecc_level), (version, "L"))
        with self.assertRaises(QRInputError):
            select_specification(33)

    def test_partial_restrictions_are_preserved(self):
        spec = select_specification(12, ecc_level="Q")
        self.assertEqual((spec.version, spec.ecc_level), (2, "Q"))
        with self.assertRaises(QRInputError):
            select_specification(21, ecc_level="Q")
        with self.assertRaises(QRInputError):
            select_specification(18, version=1)
