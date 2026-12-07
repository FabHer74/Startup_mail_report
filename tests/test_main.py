import os
import unittest
from datetime import date
from unittest.mock import patch

import main


class MainEmailTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    @patch("main.log_email_result")
    @patch("main.configure_logging")
    @patch("main.send_report_email")
    @patch("main.search_startup_news", return_value=[])
    @patch("main.recent_date_range", return_value=(date(2026, 12, 5), date(2026, 12, 6)))
    @patch("main.load_email_addresses", return_value=("sender@laposte.net", ""))
    @patch("main.load_search_period_days", return_value=2)
    @patch("main.read_systemd_credential", return_value="test-mistral-key")
    @patch("main.read_startup_names", return_value=["Example Startup"])
    def test_keeps_email_optional_when_no_recipient_is_configured(
        self,
        _read_startup_names,
        read_credential_mock,
        _load_search_period_days,
        _load_email_addresses,
        _recent_date_range,
        _search_startup_news,
        send_email_mock,
        _configure_logging_mock,
        log_email_mock,
    ):
        self.assertEqual(main.main(), 0)
        send_email_mock.assert_not_called()
        self.assertEqual(
            _search_startup_news.call_args.kwargs["mistral_api_key"],
            "test-mistral-key",
        )

    @patch.dict(
        os.environ,
        {
            "SMTP_USERNAME": "smtp-user",
        },
        clear=True,
    )
    @patch("main.log_email_result")
    @patch("main.configure_logging")
    @patch("main.send_report_email")
    @patch("main.search_startup_news", return_value=[])
    @patch("main.recent_date_range", return_value=(date(2026, 12, 5), date(2026, 12, 6)))
    @patch(
        "main.load_email_addresses",
        return_value=("sender@laposte.net", "reader@example.com"),
    )
    @patch("main.load_search_period_days", return_value=2)
    @patch(
        "main.read_systemd_credential",
        side_effect=["test-mistral-key", "test-smtp-password"],
    )
    @patch("main.read_startup_names", return_value=["Example Startup"])
    def test_sends_the_displayed_report_to_configured_recipient(
        self,
        _read_startup_names,
        read_credential_mock,
        _load_search_period_days,
        _load_email_addresses,
        _recent_date_range,
        _search_startup_news,
        send_email_mock,
        _configure_logging_mock,
        log_email_mock,
    ):
        self.assertEqual(main.main(), 0)
        self.assertEqual(
            [call.args[0] for call in read_credential_mock.call_args_list],
            ["mistral_api_key", "smtp_password"],
        )
        self.assertEqual(
            _search_startup_news.call_args.kwargs["mistral_api_key"],
            "test-mistral-key",
        )
        send_email_mock.assert_called_once()
        self.assertEqual(
            send_email_mock.call_args.kwargs["recipient"],
            "reader@example.com",
        )
        self.assertEqual(
            send_email_mock.call_args.kwargs["sender_address"],
            "sender@laposte.net",
        )
        self.assertEqual(
            send_email_mock.call_args.kwargs["username"],
            "smtp-user",
        )
        self.assertIn(
            "Recent startup news (2 days, 2026-12-05 to 2026-12-06)",
            send_email_mock.call_args.kwargs["report"],
        )
        log_email_mock.assert_called_once()
        self.assertEqual(
            log_email_mock.call_args.kwargs["report"],
            send_email_mock.call_args.kwargs["report"],
        )


if __name__ == "__main__":
    unittest.main()
