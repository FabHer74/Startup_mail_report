"""Read credentials exposed to a systemd service."""

import os
from pathlib import Path


CREDENTIALS_DIRECTORY_ENV = "CREDENTIALS_DIRECTORY"


def read_systemd_credential(name: str) -> str:
    """Read one text credential from systemd's private credentials directory."""
    if not name or Path(name).name != name:
        raise ValueError("Credential name must be a plain filename.")

    credentials_directory = os.getenv(CREDENTIALS_DIRECTORY_ENV)
    if not credentials_directory:
        raise RuntimeError(
            f"{CREDENTIALS_DIRECTORY_ENV} is not set; run this application "
            "as a systemd service with credentials configured."
        )

    credential_path = Path(credentials_directory) / name
    try:
        value = credential_path.read_text(encoding="utf-8").rstrip("\r\n")
    except OSError as error:
        raise RuntimeError(
            f"Unable to read required systemd credential '{name}'."
        ) from error

    if not value.strip():
        raise RuntimeError(f"Systemd credential '{name}' is empty.")
    return value
