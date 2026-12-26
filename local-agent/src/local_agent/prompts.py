from pathlib import Path

import yaml

from local_agent.config import CONFIG_FILE, WORKSPACE

DEFAULT_FILE = Path(__file__).parent / "prompts" / "system.yaml"
USER_FILE = CONFIG_FILE.parent / "prompts" / "system.yaml"


def load_system_prompt() -> str:
    path = USER_FILE if USER_FILE.exists() else DEFAULT_FILE
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data["system_prompt"].replace("{workspace}", str(WORKSPACE))
