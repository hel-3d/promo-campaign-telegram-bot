from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv(override=True)

@dataclass(frozen=True)
class Config:
    bot_token: str
    channel_username: str
    database_path: str
    codes_10_path: str
    codes_15_path: str
    codes_20_path: str

def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError("BOT_TOKEN is missing in .env")

    channel_username = os.getenv("CHANNEL_USERNAME", "@your_channel").strip()
    if not channel_username.startswith("@"):
        channel_username = "@" + channel_username

    database_path = os.getenv("DATABASE_PATH", "./data/bot.db").strip()

    # Файлы промокодов: .txt (по одному коду на строку) или .xlsx
    # Для .xlsx бот попробует найти колонку "Идентификатор" (или "Identifier")
    codes_10_path = os.getenv("CODES_10_PATH", "./data/codes_10.xlsx").strip()
    codes_15_path = os.getenv("CODES_15_PATH", "./data/codes_15.xlsx").strip()
    codes_20_path = os.getenv("CODES_20_PATH", "./data/codes_20.xlsx").strip()

    return Config(
        bot_token=bot_token,
        channel_username=channel_username,
        database_path=database_path,
        codes_10_path=codes_10_path,
        codes_15_path=codes_15_path,
        codes_20_path=codes_20_path,
    )