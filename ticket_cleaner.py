#!/usr/bin/env python3
"""Delete Inspire Evolve Front Office tickets from the command line."""

from __future__ import annotations

import argparse
import sys
from calendar import monthrange
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

import requests
import yaml

DEFAULT_CONFIG_FILE = "config.yml"
CREATED_FORMATS = ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%dT%H:%M:%S.%fZ")


def load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file does not exist: {path}")

    with path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle) or {}

    if not isinstance(config, dict):
        raise ValueError("Config file must contain a YAML mapping.")

    environment = config.get("environment")
    if not isinstance(environment, dict):
        raise ValueError("Config file is missing the environment section.")

    if "cloudUrl" not in environment or "apiKey" not in environment:
        raise ValueError("Config must contain environment.cloudUrl and environment.apiKey.")

    return config


def build_ticket_url(cloud_url: str) -> str:
    return cloud_url.rstrip("/") + "/frontoffice/api/system/v1/tickets"


def retention_cutoff(now: datetime) -> datetime:
    now = now.astimezone(timezone.utc)
    year, month = (now.year - 1, 12) if now.month == 1 else (now.year, now.month - 1)
    return now.replace(year=year, month=month, day=min(now.day, monthrange(year, month)[1]))


def parse_created(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    for fmt in CREATED_FORMATS:
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def created_before_filter(cutoff: datetime) -> str:
    """Server-side `created` query filter, format [lt:yyyy-MM-dd'T'HH:mm:ssXXX]."""
    return "lt:" + cutoff.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def select_expired_tickets(
    tickets: List[Dict[str, Any]], now: datetime
) -> List[Dict[str, Any]]:
    """Return tickets created before the one-month cutoff; others are kept."""
    cutoff = retention_cutoff(now)
    expired = []
    for ticket in tickets:
        created = parse_created(ticket.get("created"))
        if created is not None and created < cutoff:
            expired.append(ticket)
    return expired


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Delete Inspire Evolve Front Office tickets older than one month. "
            "Tickets created within the last month are kept."
        )
    )
    parser.add_argument(
        "-c",
        "--config",
        default=DEFAULT_CONFIG_FILE,
        help="Path to the YAML configuration file (default: config.yml).",
    )

    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "-u",
        "--user",
        metavar="EMAIL",
        help="Delete old tickets belonging to the specified user email.",
    )
    scope.add_argument(
        "-a",
        "--all",
        action="store_true",
        help="Delete old tickets for all users.",
    )

    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="List tickets that would be deleted without deleting them.",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompts.",
    )
    parser.add_argument(
        "--page-size",
        type=int,
        default=100,
        help="Fetch page size when listing tickets (default: 100).",
    )

    return parser.parse_args()


def confirm(prompt: str) -> bool:
    return input(prompt).strip().lower() in {"y", "yes"}


def fetch_tickets(
    url: str,
    headers: Dict[str, str],
    holder: Optional[str],
    page_size: int,
    created_before: Optional[datetime] = None,
) -> Iterator[Dict[str, Any]]:
    offset = 0

    while True:
        params = {"offset": offset, "limit": page_size}
        if holder is not None:
            params["holder"] = holder
        if created_before is not None:
            params["created"] = created_before_filter(created_before)

        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()

        payload = response.json()
        tickets = payload.get("tickets", [])
        if not tickets:
            break

        yield from tickets
        if len(tickets) < page_size:
            break

        offset += page_size


def delete_ticket(url: str, headers: Dict[str, str], guid: str) -> int:
    delete_url = f"{url.rstrip('/')}/{guid}"
    response = requests.delete(delete_url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.status_code


def main() -> int:
    args = parse_args()
    config_path = Path(args.config)

    try:
        config = load_config(config_path)
    except (FileNotFoundError, ValueError) as exc:
        print(f"Configuration error: {exc}")
        return 1

    ticket_url = build_ticket_url(config["environment"]["cloudUrl"])
    headers = {"Authorization": f"Bearer {config['environment']['apiKey']}"}

    target_holder: Optional[str]
    if args.user:
        target_holder = args.user
        scope_description = f'user "{target_holder}"'
    elif args.all:
        target_holder = None
        scope_description = "all users"
    else:
        print("You must specify --user EMAIL or --all.")
        return 1

    print(f"Environment: {config['environment']['cloudUrl']}")

    if args.all and not args.yes:
        if not confirm("Deleting tickets older than one month for all users! Are you sure? (y/n) "):
            print("Aborted.")
            return 0

    if target_holder is not None and not args.yes:
        if not confirm(f"Delete tickets older than one month for {scope_description}? (y/n) "):
            print("Aborted.")
            return 0

    now = datetime.now(timezone.utc)
    cutoff = retention_cutoff(now)
    print(
        f"Loading tickets created before {cutoff:%Y-%m-%d %H:%M} UTC "
        f"for {scope_description}..."
    )
    try:
        tickets = list(
            fetch_tickets(ticket_url, headers, target_holder, args.page_size, cutoff)
        )
    except requests.exceptions.RequestException as exc:
        print(f"Request failed: {exc}")
        return 2

    if not tickets:
        print("No tickets older than one month found.")
        return 0

    found = len(tickets)
    tickets = select_expired_tickets(tickets, now)
    print(
        f"Found {found} ticket(s); keeping {found - len(tickets)} "
        f"(created in the last month or undated), "
        f"{len(tickets)} older ticket(s) to delete."
    )
    if not tickets:
        return 0

    if args.dry_run:
        for ticket in tickets:
            print(
                f"- {ticket.get('guid')}  created={ticket.get('created')}  "
                f"holder={ticket.get('holder')}"
            )
        return 0

    deleted = 0
    for ticket in tickets:
        guid = ticket.get("guid")
        if not guid:
            print("Skipping ticket with missing guid:", ticket)
            continue

        try:
            status = delete_ticket(ticket_url, headers, guid)
            print(f"Deleted {guid} => {status}")
            deleted += 1
        except requests.exceptions.RequestException as exc:
            print(f"Failed to delete {guid}: {exc}")

    print(f"Deleted {deleted} of {len(tickets)} ticket(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
