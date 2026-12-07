"""Load and validate application settings from config.json."""

import json
from pathlib import Path


CONFIG_FILE = Path(__file__).resolve().parent / "config.json"
MAX_SEARCH_PERIOD_DAYS = 365


def _load_config(config_file: Path) -> dict[str, object]:
    """Read the JSON configuration object."""
    try:
        config = json.loads(config_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{config_file.name} must contain valid JSON.") from error

    if not isinstance(config, dict):
        raise ValueError(f"{config_file.name} must contain a JSON object.")
    return config


def load_search_period_days(config_file: Path = CONFIG_FILE) -> int:
    """Load a positive search period of no more than one year."""
    config = _load_config(config_file)

    days = config.get("search_period_days")
    if type(days) is not int or not 1 <= days <= MAX_SEARCH_PERIOD_DAYS:
        raise ValueError(
            f"Set search_period_days in {config_file.name} to an integer "
            f"between 1 and {MAX_SEARCH_PERIOD_DAYS}."
        )
    return days


def load_email_addresses(
    config_file: Path = CONFIG_FILE,
) -> tuple[str, str]:
    """Load optional sender and recipient addresses from the configuration."""
    config = _load_config(config_file)
    email_config = config.get("email", {})
    if not isinstance(email_config, dict):
        raise ValueError(f"The email setting in {config_file.name} must be an object.")

    sender_address = email_config.get("sender_address", "")
    recipient_address = email_config.get("recipient_address", "")
    if not isinstance(sender_address, str) or not isinstance(recipient_address, str):
        raise ValueError("Email sender_address and recipient_address must be strings.")

    sender_address = sender_address.strip()
    recipient_address = recipient_address.strip()
    if recipient_address and not sender_address:
        raise ValueError(
            "Set email.sender_address in config.json when a recipient is configured."
        )
    return sender_address, recipient_address
