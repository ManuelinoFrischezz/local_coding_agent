import os
from pathlib import Path

from dotenv import load_dotenv

CONFIG_FILE = Path.home() / ".config" / "local-agent" / "config.env"
load_dotenv(CONFIG_FILE)

MODEL_NAME = os.getenv("MODEL_NAME", "deepseek-r1:8b")
NUM_CTX = int(os.getenv("NUM_CTX", "16384"))
WORKSPACE = Path.cwd().resolve()
