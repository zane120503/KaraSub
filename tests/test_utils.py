"""
Unit tests for utils
"""

import unittest
from src.utils import (
    rgb_to_bgr,
    rgb_to_ass_color,
    frames_to_timestamp,
    seconds_to_ass_timestamp,
    timestamp_to_seconds
)


class TestUtils(unittest.TestCase):

    def test_rgb_to_bgr(self):
        self.assertEqual(rgb_to_bgr((255, 0, 0)), (0, 0, 255))
        self.assertEqual(rgb_to_bgr((0, 255, 0)), (0, 255, 0))
        self.assertEqual(rgb_to_bgr((0, 0, 255)), (255, 0, 0))

    def test_rgb_to_ass_color(self):
        # White RGB -> BGR in ASS format
        result = rgb_to_ass_color((255, 255, 255))
        self.assertEqual(result, "&HFFFFFF")

    def test_seconds_to_ass_timestamp(self):
        self.assertEqual(seconds_to_ass_timestamp(0), "0:00:00.00")
        self.assertEqual(seconds_to_ass_timestamp(65.5), "0:01:05.50")
        self.assertEqual(seconds_to_ass_timestamp(3661.25), "1:01:01.25")


if __name__ == "__main__":
    unittest.main()

