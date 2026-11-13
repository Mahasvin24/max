# config.py 
# Global variables

import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent # aka, backend folder
load_dotenv(BASE_DIR / ".env")
PROMPTS_DIR = BASE_DIR / "prompts"

DATABASE = Path(os.environ.get("MAX_DATABASE", BASE_DIR / "database" / "data.db")).expanduser().resolve()

# Models
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")
LAYA_DIR = BASE_DIR / "models" / "laya"
CONVERSATION_ROUTER = os.environ.get("MAX_CONVERSATION_ROUTER", "anthropic").lower()


# Prompts
with open(PROMPTS_DIR / "system_prompt.md", "r") as f:
    SYSTEM_PROMPT = f.read()
with open(PROMPTS_DIR / "title_gen_prompt.md", "r") as f:
    TITLE_GEN_PROMPT = f.read()
