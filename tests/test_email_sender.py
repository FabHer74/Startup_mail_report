import unittest
from unittest.mock import patch

from email_sender import send_report_email


class EmailSenderTests(unittest.TestCase):
    @patch("email_sender.ssl.create_default_context")
    @patch("email_sender.smtplib.SMTP")
    def test_sends_plain_text_report_over_authenticated_starttls(
        self, smtp_mock, ssl_context_mock
    ):
        context = object()
        ssl_context_mock.return_value = context
        smtp = smtp_mock.return_value.__enter__.return_value

        send_report_email(
            report="Recent startup news",
            subject="Startup report",
            sender_address="sender@laposte.net",
            recipient="reader@example.com",
            username="smtp-user",
            password="secret",
        )

        smtp_mock.assert_called_once_with(
            "smtp.laposte.net",
            587,
            timeout=30,
        )
        smtp.starttls.assert_called_once_with(context=context)
        smtp.login.assert_called_once_with("smtp-user", "secret")
        message = smtp.send_message.call_args.args[0]
        self.assertEqual(message["To"], "reader@example.com")
        self.assertEqual(message["From"], "sender@laposte.net")
        self.assertEqual(message["Subject"], "Startup report")
        self.assertEqual(message.get_content(), "Recent startup news\n")

    def test_rejects_missing_email_settings(self):
        with self.assertRaises(ValueError):
            send_report_email(
                report="Report",
                subject="Subject",
                sender_address="sender@laposte.net",
                recipient=" ",
                username="smtp-user",
                password="secret",
            )


if __name__ == "__main__":
    unittest.main()
