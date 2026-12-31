"""
Configuration module for local agent settings.

This module loads environment variables from a config file and provides
global configuration constants used throughout the application.
"""

import os
from pathlib import Path

from dotenv import load_dotenv


# Configuration file path: ~/.config/local-agent/config.env
CONFIG_FILE = Path.home() / ".config" / "local-agent" / "config.env"
load_dotenv(CONFIG_FILE)

# Default Ollama model name for the agent
MODEL_NAME = os.getenv("MODEL_NAME", "deepseek-r1:8b")

REASONING = os.getenv("REASONING", "false") == "true"

# Context window size for the LLM (number of tokens)
NUM_CTX = int(os.getenv("NUM_CTX", "16384"))

# Working directory where the agent operates
WORKSPACE = Path.cwd().resolve()
