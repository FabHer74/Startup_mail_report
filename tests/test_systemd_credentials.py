import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from systemd_credentials import read_systemd_credential


class SystemdCredentialTests(unittest.TestCase):
    def test_reads_credential_from_systemd_directory(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            credential_file = Path(temporary_directory) / "smtp_password"
            credential_file.write_text("test-password\n", encoding="utf-8")

            with patch.dict(
                os.environ,
                {"CREDENTIALS_DIRECTORY": temporary_directory},
                clear=True,
            ):
                value = read_systemd_credential("smtp_password")

        self.assertEqual(value, "test-password")

    def test_reports_missing_systemd_credentials_without_exposing_values(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "CREDENTIALS_DIRECTORY"):
                read_systemd_credential("mistral_api_key")

    def test_rejects_empty_or_non_filename_credentials(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            empty_file = Path(temporary_directory) / "mistral_api_key"
            empty_file.write_text("\n", encoding="utf-8")

            with patch.dict(
                os.environ,
                {"CREDENTIALS_DIRECTORY": temporary_directory},
                clear=True,
            ):
                with self.assertRaisesRegex(RuntimeError, "is empty"):
                    read_systemd_credential("mistral_api_key")
                with self.assertRaisesRegex(ValueError, "plain filename"):
                    read_systemd_credential("../mistral_api_key")


if __name__ == "__main__":
    unittest.main()
