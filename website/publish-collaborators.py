#!/usr/bin/env python3
"""Publish an opt-in snapshot of repository collaborators to the static site."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

OUTPUT = Path(__file__).resolve().parent / "_site" / "collaborators.json"


def main():
    token = os.environ.get("ORUST_COLLABORATORS_TOKEN")
    if not token:
        raise SystemExit("ORUST_COLLABORATORS_TOKEN is required")
    repository = "Whales-Group/Orust"
    profiles = []
    page = 1
    while True:
        request = Request(
            f"https://api.github.com/repos/{repository}/collaborators?per_page=100&page={page}",
            headers={"Accept": "application/vnd.github+json",
                     "Authorization": f"Bearer {token}", "User-Agent": "ORust-website"},
        )
        with urlopen(request, timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise SystemExit("Unexpected GitHub collaborator response")
        profiles.extend({"login": user["login"]} for user in batch if user.get("login"))
        if len(batch) < 100:
            break
        page += 1
    OUTPUT.write_text(json.dumps({"mode": "collaborators", "repository": repository,
                                  "people": profiles}) + "\n", encoding="utf-8")
    print(f"Published {len(profiles)} collaborator profiles")


if __name__ == "__main__":
    main()
