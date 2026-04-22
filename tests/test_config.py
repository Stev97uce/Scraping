import os
from pathlib import Path

from src.config import get_config


def test_get_config_reads_environment_defaults() -> None:
    previous_profile = os.environ.get("INSTAGRAM_PROFILE")
    previous_state = os.environ.get("STORAGE_STATE_PATH")
    previous_output = os.environ.get("OUTPUT_DIR")

    os.environ["INSTAGRAM_PROFILE"] = "demo_user"
    os.environ["STORAGE_STATE_PATH"] = "storage/custom-state.json"
    os.environ["OUTPUT_DIR"] = "results"

    config = get_config()

    assert config.profile == "demo_user"
    assert config.storage_state_path.parts[-2:] == ("storage", "custom-state.json")
    assert config.output_dir.name == "results"

    if previous_profile is None:
        os.environ.pop("INSTAGRAM_PROFILE", None)
    else:
        os.environ["INSTAGRAM_PROFILE"] = previous_profile

    if previous_state is None:
        os.environ.pop("STORAGE_STATE_PATH", None)
    else:
        os.environ["STORAGE_STATE_PATH"] = previous_state

    if previous_output is None:
        os.environ.pop("OUTPUT_DIR", None)
    else:
        os.environ["OUTPUT_DIR"] = previous_output


def test_get_config_accepts_profile_override() -> None:
    config = get_config("override_user")
    assert config.profile == "override_user"
