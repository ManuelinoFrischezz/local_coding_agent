"""
Prompts module for loading system prompts.

This module handles loading the system prompt configuration from YAML files,
supporting both default and user-defined prompts with workspace substitution.
"""

from pathlib import Path

import yaml

from local_agent.config import CONFIG_FILE, WORKSPACE

DEFAULT_FILE = Path(__file__).parent / "prompts" / "system.yaml"
USER_FILE = CONFIG_FILE.parent / "prompts" / "system.yaml"

def load_system_prompt() -> str:
    """
    Load the system prompt for the agent.

    Attempts to load from the user's custom configuration file first.
    Falls back to the default system prompt if the user file doesn't exist.
    Replaces '{workspace}' placeholder with the actual workspace path.

    Returns:
        str: The formatted system prompt string ready for use by the agent.
    """
    # Determine which file to use (user config or default)
    path = USER_FILE if USER_FILE.exists() else DEFAULT_FILE

    # Load YAML configuration from the selected file
    data = yaml.safe_load(path.read_text(encoding="utf-8"))

    # Replace workspace placeholder with actual working directory path
    return data["system_prompt"].replace("{workspace}", str(WORKSPACE))
