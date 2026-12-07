"""Configure application and sent-email log files."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOG_DIRECTORY = Path(__file__).resolve().parent / "logs"
APPLICATION_LOG_FILE = LOG_DIRECTORY / "application.log"
EMAIL_RESULTS_LOG_FILE = LOG_DIRECTORY / "email_results.log"
APPLICATION_LOG_MAX_BYTES = 2_000_000
EMAIL_LOG_MAX_BYTES = 5_000_000
LOG_BACKUP_COUNT = 5


def _replace_handlers(
    logger: logging.Logger,
    log_file: Path,
    max_bytes: int,
) -> None:
    """Replace a logger's handlers with one rotating UTF-8 file handler."""
    for existing_handler in logger.handlers[:]:
        logger.removeHandler(existing_handler)
        existing_handler.close()

    handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    )
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def configure_logging(
    application_log_file: Path = APPLICATION_LOG_FILE,
    email_results_log_file: Path = EMAIL_RESULTS_LOG_FILE,
) -> None:
    """Set up separate rotating logs for execution and sent email reports."""
    application_log_file.parent.mkdir(parents=True, exist_ok=True)
    email_results_log_file.parent.mkdir(parents=True, exist_ok=True)

    root_logger = logging.getLogger()
    _replace_handlers(root_logger, application_log_file, APPLICATION_LOG_MAX_BYTES)

    email_logger = logging.getLogger("startup_news.email_results")
    _replace_handlers(email_logger, email_results_log_file, EMAIL_LOG_MAX_BYTES)
    email_logger.propagate = False


def log_email_result(
    *,
    sender_address: str,
    recipient_address: str,
    subject: str,
    report: str,
) -> None:
    """Append the details and body of a successfully sent email to its log."""
    logging.getLogger("startup_news.email_results").info(
        "Email successfully sent\nFrom: %s\nTo: %s\nSubject: %s\n\n%s\n"
        "------------------------------------------------------------------------",
        sender_address,
        recipient_address,
        subject,
        report,
    )
