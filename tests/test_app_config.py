import json
import tempfile
import unittest
from pathlib import Path

from app_config import load_email_addresses, load_search_period_days
from mistral_research import recent_date_range


class SearchPeriodConfigTests(unittest.TestCase):
    def test_reads_search_period_from_json_config(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            config_file = Path(temporary_directory) / "config.json"
            config_file.write_text(
                json.dumps({"search_period_days": 5}),
                encoding="utf-8",
            )

            self.assertEqual(load_search_period_days(config_file), 5)

    def test_rejects_non_positive_or_non_integer_periods(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            config_file = Path(temporary_directory) / "config.json"
            for value in (0, -1, True, 366, "2"):
                with self.subTest(value=value):
                    config_file.write_text(
                        json.dumps({"search_period_days": value}),
                        encoding="utf-8",
                    )
                    with self.assertRaises(ValueError):
                        load_search_period_days(config_file)

    def test_date_range_includes_the_configured_number_of_days(self):
        start_date, end_date = recent_date_range(4)

        self.assertEqual((end_date - start_date).days + 1, 4)

    def test_reads_email_addresses_from_json_config(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            config_file = Path(temporary_directory) / "config.json"
            config_file.write_text(
                json.dumps(
                    {
                        "email": {
                            "sender_address": " sender@example.com ",
                            "recipient_address": " reader@example.com ",
                        }
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                load_email_addresses(config_file),
                ("sender@example.com", "reader@example.com"),
            )

    def test_email_settings_without_recipient_disable_sending(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            config_file = Path(temporary_directory) / "config.json"
            config_file.write_text(
                json.dumps({"email": {"sender_address": "sender@example.com"}}),
                encoding="utf-8",
            )

            self.assertEqual(
                load_email_addresses(config_file),
                ("sender@example.com", ""),
            )


if __name__ == "__main__":
    unittest.main()
