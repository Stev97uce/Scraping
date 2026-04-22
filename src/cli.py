from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .auth import authenticate, _prompt_for_credentials
from .config import get_config
from .scraper import scrape_instagram_profile


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Instagram scraper with persistent Playwright session and JSON output")
    subparsers = parser.add_subparsers(dest="command", required=True)

    auth_parser = subparsers.add_parser("auth", help="Authenticate and save session state")
    auth_parser.add_argument("--profile", help="Instagram profile override")

    scrape_parser = subparsers.add_parser("scrape", help="Scrape the profile and the 10 latest posts")
    scrape_parser.add_argument("--profile", help="Instagram profile override")

    return parser


async def _main_async() -> int:
    parser = _build_parser()
    args = parser.parse_args()
    config = get_config(getattr(args, "profile", None))

    if args.command == "auth":
        credentials = _prompt_for_credentials()
        await authenticate(config, credentials)
        print(f"Session saved at {config.storage_state_path}")
        return 0

    if args.command == "scrape":
        result = await scrape_instagram_profile(config)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0

    parser.error(f"Unknown command: {args.command}")
    return 1


def main() -> None:
    raise SystemExit(asyncio.run(_main_async()))


if __name__ == "__main__":
    main()
