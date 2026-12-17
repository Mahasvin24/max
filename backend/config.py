# config.py 
# Global variables

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent # aka, backend folder
load_dotenv(BASE_DIR / ".env")
PROMPTS_DIR = BASE_DIR / "prompts"

DATABASE = Path(os.environ.get("MAX_DATABASE", BASE_DIR / "database" / "max.sqlite3")).expanduser().resolve()

# Models
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
LAYA_DIR = BASE_DIR / "models" / "laya"


# Prompts
with open(PROMPTS_DIR / "system_prompt.md", "r") as f:
    SYSTEM_PROMPT = f.read()
