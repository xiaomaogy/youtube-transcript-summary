import unittest

import generate_pdf


class TimestampTests(unittest.TestCase):
    def test_ts_to_seconds_mm_ss(self):
        self.assertEqual(generate_pdf.ts_to_seconds("05:30"), 330)

    def test_ts_to_seconds_hh_mm_ss(self):
        self.assertEqual(generate_pdf.ts_to_seconds("01:15:00"), 4500)

    def test_make_yt_link(self):
        self.assertEqual(
            generate_pdf.make_yt_link("dQw4w9WgXcQ", "00:42"),
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s",
        )


class ValidationTests(unittest.TestCase):
    def test_validate_data_rejects_missing_fields(self):
        with self.assertRaises(ValueError):
            generate_pdf.validate_data({"video_id": "dQw4w9WgXcQ"})

    def test_safe_text_normalizes_curly_punctuation(self):
        self.assertEqual(generate_pdf.safe_text("“hello”—‘world’"), '"hello"-\'world\'')


if __name__ == "__main__":
    unittest.main()
