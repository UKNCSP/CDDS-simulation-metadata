# (C) British Crown Copyright 2026, Met Office.
# Please see LICENSE.md for license details.
"""Holds common functions used throughout `scripts`"""

from pathlib import Path

import json
import os
import requests
import time
import warnings

from constants import META_FIELDS, CDDS_API_LINK


def read_json(source_path: Path):
    """Opens a single json file and returns the contents as a dictionary.

    Parameters
    ----------
    source_path: Path
        The path to the source JSON file.

    Returns
    -------
    dict
        The JSON file contents as a dictionary.
    """
    with open(source_path, 'r') as f:
        dictionary = json.load(f)

    return dictionary


def get_issue() -> dict[str, str]:
    """Extracts the issue body and number from the submitted issue form.

    Returns
    -------
    dict[str, str]
        The issue body and issue number as a dictionary.
    """
    return {
        "body": os.environ.get("ISSUE_BODY"),
        "number": os.environ.get("ISSUE_NUMBER"),
    }


def process_metadata(match: list) -> dict[str, str]:
    """Generates a dictionary from the loaded issue body and cleans the contents to ensure consistent formatting.

    Parameters
    ----------
    match: list
        The identified key-value pairs from the issue body.

    Returns
    -------
    dict[str, str]
        The dictionary containing the submitted metadata information.
    """
    meta_dict = {}

    # Manually populate base_date, this is a fixed value that should** be the same for all workflows
    match.append(('Base date', '1850-01-01T00:00:00Z'))

    # Clean parsed data
    for key, value in set(match):
        clean = key.strip().lower().replace(" ", "_")
        meta_dict[clean] = value.strip()

    # Re map keys to correct CV format
    for old_key, new_key in META_FIELDS.items():
        meta_dict[new_key] = meta_dict.pop(old_key)

    # Reformat blank fields.
    for key, value in meta_dict.items():
        if meta_dict[key].lower() == "_no response_":
            meta_dict[key] = ""

    return meta_dict


def format_message(msg: dict[str, str], msg_type) -> str:
    """Formats the a human readable warning message to be returned to the user in the comments of the issue but the
    GitHub Actions bot.

    Parameters
    ----------
    msg : dict[str, str]
        A dictionary containing any messages to be returned to the user.
    msg_type: str
        The type of message. Error or warning.

    Returns
    -------
    str
        A human readable message detailing all warnings.
    """
    warnings = []
    for key, value in msg.items():
        clean_key = key.strip().capitalize().replace("_", " ")
        if isinstance(value, list):
            for item in value:
                list_value = item
                clean_value = list_value.strip().replace("_", " ")
                warning = clean_key + " " + msg_type + ": " + clean_value + "."
                warnings.append(warning)
        else:
            clean_value = value.strip().replace("_", " ")
            warning = clean_key + " " + msg_type + ": " + clean_value + "."
            warnings.append(warning)

    warning_str = "\n".join(warnings)

    return warning_str


def get_latest_cdds_release() -> str:
    """Gets the latest CDDS release version in the form `vX.Y.Z`.

    Returns
    -------
    str:
        Latest CDDS release version in the form vX.Y.Z.

    Raises
    ------
    RuntimeError
        If the GitHub rate limit has been exhausted without a reset time
        If GitHub returns 403 error without rate-limit retry information.
        If suggested wait time exceeds the `max_wait_seconds`.
        If the latest release cannot be fetched.
    """
    max_retries = 3  # Prevents indefinate retries overloading GitHub
    max_wait_seconds = 20

    for attempt in range(max_retries):
        try:
            response = requests.get(CDDS_API_LINK, timeout=10)
            response.raise_for_status()  # Raise the error if the request fails.
            latest_release = response.json()[0].get("tag_name")

            return latest_release

        except (requests.RequestException, IndexError, KeyError) as e:
            response = e.response if isinstance(e, requests.exceptions.HTTPError) else None
            # Handle HTTP 403 (rate limit exceeded)responses separately from other failures.
            if response is not None and response.status_code == 403:
                retry_after = response.headers.get("Retry-After")  # GitHub may specify a wait time, use it.
                if retry_after is not None:
                    wait_time = int(retry_after)
                # Remaining == 0 confirms the primary GitHub API quota is exhausted.
                elif response.headers.get("X-RateLimit-Remaining") == "0":
                    reset = response.headers.get("X-RateLimit-Reset")  # Reset time is given in seconds
                    if reset is None:
                        # Without a reset time, a safe quota-based delay cannot be computed.
                        raise RuntimeError("The GitHub rate limit has been exhausted without a reset time. Please "
                                           "contact a member of the CDDS team who will re trigger the action for you.")
                    wait_time = max(0, int(reset) - int(time.time()))  # Prevent negative wait times
                else:
                    raise RuntimeError("GitHub returned 403 without rate-limit retry information. This may indicate a "
                                       f"permissions error: {e}. Please contact a member of the CDDS team.")
            else:
                wait_time = 2 ** attempt  # Use exponential backoff for non-403 request failures

            if attempt < max_retries - 1:
                if wait_time > max_wait_seconds:
                    raise RuntimeError(f"Failed to get latest CDDS release: {e}. Suggested retry wait ({wait_time}s) "
                                       f"exceeds the {max_wait_seconds}s maximum. Please contact a member of the CDDS "
                                       "team.")
                print(f"Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise RuntimeError(f"Failed to get latest CDDS release: {e}")
