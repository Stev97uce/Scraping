from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent


def _read_env(name: str) -> str | None:
    value = os.getenv(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


@dataclass(frozen=True)
class ScraperConfig:
    profile: str
    storage_state_path: Path
    output_dir: Path


def get_config(profile_override: str | None = None) -> ScraperConfig:
    profile = profile_override or _read_env("INSTAGRAM_PROFILE") or "instagram"
    storage_state_path = ROOT_DIR / (_read_env("STORAGE_STATE_PATH") or "storage/instagram-state.json")
    output_dir = ROOT_DIR / (_read_env("OUTPUT_DIR") or "output")

    return ScraperConfig(
        profile=profile.lstrip("@"),
        storage_state_path=storage_state_path,
        output_dir=output_dir,
    )
