"""Send the startup news report through Laposte.net SMTP."""

import smtplib
import ssl
from email.message import EmailMessage


SMTP_HOST = "smtp.laposte.net"
SMTP_PORT = 587
SMTP_TIMEOUT_SECONDS = 30


def send_report_email(
    *,
    report: str,
    subject: str,
    sender_address: str,
    recipient: str,
    username: str,
    password: str,
) -> None:
    """Send a plain-text report using authenticated SMTP with STARTTLS."""
    if (
        not sender_address.strip()
        or not recipient.strip()
        or not username.strip()
        or not password
    ):
        raise ValueError(
            "Email sender, recipient, SMTP username, and password are required."
        )

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender_address
    message["To"] = recipient
    message.set_content(report)

    with smtplib.SMTP(
        SMTP_HOST,
        SMTP_PORT,
        timeout=SMTP_TIMEOUT_SECONDS,
    ) as server:
        server.ehlo()
        server.starttls(context=ssl.create_default_context())
        server.ehlo()
        server.login(username, password)
        server.send_message(message)
