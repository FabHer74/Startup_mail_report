"""Print recent, source-backed news for startups listed in the local CSV."""

import logging
import os
import smtplib
import sys
from datetime import date

from app_config import load_email_addresses, load_search_period_days
from app_logging import configure_logging, log_email_result
from email_sender import send_report_email
from mistral_research import (
    NewsItem,
    recent_date_range,
    search_startup_news,
)
from startup_csv import read_startup_names
from systemd_credentials import read_systemd_credential


def _format_report(
    search_period_days: int,
    start_date: date,
    end_date: date,
    results: dict[str, list[NewsItem]],
) -> str:
    """Format the console and email report as plain text."""
    lines = [
        f"Recent startup news ({search_period_days} days, "
        f"{start_date.isoformat()} to {end_date.isoformat()})"
    ]
    has_news = False
    for startup, news_items in results.items():
        if not news_items:
            continue
        has_news = True
        lines.extend(("", startup))
        for item in news_items:
            lines.extend(
                (
                    f"- [{item.published_date.isoformat()}] {item.headline}",
                    f"  {item.summary}",
                    f"  Source: {item.source_url}",
                )
            )
    if not has_news:
        lines.append("No verified news was found within the date range.")
    return "\n".join(lines)


def main() -> int:
    """Research recent news for each startup in the CSV."""
    try:
        configure_logging()
    except OSError as error:
        print(f"Error configuring log files: {error}", file=sys.stderr)
        return 1

    logger = logging.getLogger(__name__)
    logger.info("Application started.")
    try:
        startups = read_startup_names()
        if not startups:
            print("No startup names were found in the CSV file.", file=sys.stderr)
            logger.error("No startup names were found in the CSV file.")
            return 1

        search_period_days = load_search_period_days()
        sender_address, recipient_address = load_email_addresses()
        mistral_api_key = read_systemd_credential("mistral_api_key")
        model = os.getenv("MISTRAL_MODEL", "mistral-medium-latest")
        start_date, end_date = recent_date_range(search_period_days)
        logger.info("Loaded %s startup names.", len(startups))
        logger.info("Searching the date range %s through %s.", start_date, end_date)

        results = {}
        for startup in startups:
            print(f"Searching for recent news: {startup}", file=sys.stderr)
            logger.info("Searching for startup: %s", startup)
            results[startup] = search_startup_news(
                startup,
                model,
                start_date,
                end_date,
                mistral_api_key=mistral_api_key,
            )
            logger.info(
                "Search completed for %s with %s news items.",
                startup,
                len(results[startup]),
            )
    except (OSError, ValueError, RuntimeError) as error:
        logger.exception("Application failed during startup or news research.")
        print(f"Error: {error}", file=sys.stderr)
        return 1

    report = _format_report(search_period_days, start_date, end_date, results)
    print(report)
    logger.info("Report generated and printed.")

    if not recipient_address:
        if sender_address:
            print(
                "Email not sent: set email.recipient_address in config.json.",
                file=sys.stderr,
            )
        logger.info("Email delivery skipped because no recipient is configured.")
        return 0

    username = os.getenv("SMTP_USERNAME")
    if not username:
        logger.error("Email delivery is configured but SMTP_USERNAME is missing.")
        print(
            "Error: Set SMTP_USERNAME to send the email.",
            file=sys.stderr,
        )
        return 1

    try:
        smtp_password = read_systemd_credential("smtp_password")
    except RuntimeError as error:
        logger.exception("Unable to load the systemd SMTP password credential.")
        print(f"Email delivery failed: {error}", file=sys.stderr)
        return 1

    subject = (
        f"Startup news report ({start_date.isoformat()} to "
        f"{end_date.isoformat()})"
    )
    logger.info("Sending report email.")
    try:
        send_report_email(
            report=report,
            subject=subject,
            sender_address=sender_address,
            recipient=recipient_address,
            username=username,
            password=smtp_password,
        )
    except (OSError, smtplib.SMTPException, ValueError) as error:
        logger.exception("Report email delivery failed.")
        print(f"Email delivery failed: {error}", file=sys.stderr)
        return 1

    log_email_result(
        sender_address=sender_address,
        recipient_address=recipient_address,
        subject=subject,
        report=report,
    )
    logger.info("Report email sent and recorded in the email results log.")
    print("Report email sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
