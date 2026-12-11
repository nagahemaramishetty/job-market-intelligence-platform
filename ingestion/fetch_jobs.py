import json
import logging
import sys
from datetime import date
from pathlib import Path

import requests

from companies import GREENHOUSE_COMPANIES, LEVER_COMPANIES

GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
LEVER_URL = "https://api.lever.co/v0/postings/{token}"
RAW_DIR = Path("data/raw")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def fetch_greenhouse(token):
    """Call the Greenhouse API for one company and return the raw JSON."""
    url = GREENHOUSE_URL.format(token=token)
    response = requests.get(url, params={"content": "true"}, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_lever(token):
    """Call the Lever API for one company and return the raw JSON."""
    url = LEVER_URL.format(token=token)
    response = requests.get(url, params={"mode": "json"}, timeout=30)
    response.raise_for_status()
    return response.json()


def count_jobs(source, payload):
    """Greenhouse wraps jobs in {"jobs": [...]}; Lever returns a plain list."""
    if source == "greenhouse":
        return len(payload["jobs"])
    return len(payload)


def save_raw(source, token, payload):
    """Save the raw API response as a JSON file, organized by source and date."""
    folder = RAW_DIR / source / date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{token}.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return file_path


def run_source(source, companies, fetch_fn):
    """Fetch and save every company for one source. One failure never stops the rest."""
    succeeded = 0
    failed = []
    for token in companies:
        try:
            logger.info("%s/%s: fetching...", source, token)
            payload = fetch_fn(token)
            file_path = save_raw(source, token, payload)
            logger.info(
                "%s/%s: %d jobs saved to %s",
                source, token, count_jobs(source, payload), file_path,
            )
            succeeded += 1
        except requests.RequestException as error:
            logger.error("%s/%s: failed (%s)", source, token, error)
            failed.append(f"{source}/{token}")
    return succeeded, failed


def main():
    sources = [
        ("greenhouse", GREENHOUSE_COMPANIES, fetch_greenhouse),
        ("lever", LEVER_COMPANIES, fetch_lever),
    ]

    total_succeeded = 0
    all_failed = []
    for source, companies, fetch_fn in sources:
        succeeded, failed = run_source(source, companies, fetch_fn)
        total_succeeded += succeeded
        all_failed.extend(failed)

    logger.info("Run finished: %d succeeded, %d failed", total_succeeded, len(all_failed))
    if all_failed:
        logger.warning("Failed companies: %s", ", ".join(all_failed))
    if total_succeeded == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()