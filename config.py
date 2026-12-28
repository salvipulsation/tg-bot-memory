import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class Config:
    bot_token: str
    llm_api_key: str
    llm_model: str
    db_path: str

def load_config() -> Config:
    return Config(
        bot_token=os.environ["BOT_TOKEN"],
        llm_api_key=os.environ["LLM_API_KEY"],
        llm_model=os.getenv("LLM_MODEL", "gemini-3.5-flash"),
        db_path=os.getenv("DB_PATH", "memory.db"),
    )