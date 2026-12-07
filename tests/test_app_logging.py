import logging
import tempfile
import unittest
from pathlib import Path

from app_logging import configure_logging, log_email_result


class ApplicationLoggingTests(unittest.TestCase):
    def tearDown(self):
        for logger in (
            logging.getLogger(),
            logging.getLogger("startup_news.email_results"),
        ):
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)
                handler.close()

    def test_writes_execution_and_sent_email_to_separate_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_directory = Path(temporary_directory)
            application_log_file = log_directory / "application.log"
            email_results_log_file = log_directory / "email_results.log"

            configure_logging(application_log_file, email_results_log_file)
            logging.getLogger("test.application").info("Search started.")
            log_email_result(
                sender_address="sender@example.com",
                recipient_address="reader@example.com",
                subject="Startup report",
                report="Recent startup news.",
            )

            application_log = application_log_file.read_text(encoding="utf-8")
            email_log = email_results_log_file.read_text(encoding="utf-8")

            self.assertIn("Search started.", application_log)
            self.assertNotIn("Recent startup news.", application_log)
            self.assertIn("Email successfully sent", email_log)
            self.assertIn("To: reader@example.com", email_log)
            self.assertIn("Recent startup news.", email_log)


if __name__ == "__main__":
    unittest.main()
