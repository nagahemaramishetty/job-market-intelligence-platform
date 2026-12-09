import json
from datetime import date
from pathlib import Path

import requests

from companies import GREENHOUSE_COMPANIES

GREENHOUSE_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
RAW_DIR = Path("data/raw")


def fetch_greenhouse(token):
    """Call the Greenhouse API for one company and return the JSON response."""
    url = GREENHOUSE_URL.format(token=token)
    response = requests.get(url, params={"content": "true"}, timeout=30)
    response.raise_for_status()
    return response.json()


def save_raw(source, token, payload):
    """Save the raw API response as a JSON file, organized by source and date."""
    folder = RAW_DIR / source / date.today().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{token}.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return file_path


def main():
    for token in GREENHOUSE_COMPANIES:
        payload = fetch_greenhouse(token)
        file_path = save_raw("greenhouse", token, payload)
        print(f"{token}: {len(payload['jobs'])} jobs saved to {file_path}")


if __name__ == "__main__":
    main()