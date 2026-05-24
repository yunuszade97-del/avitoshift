import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    BOT_TOKEN: str
    ADMIN_ID: int
    AVITO_REFERRAL_LINK: str
    DB_PATH: str = "data/bot.db"

    def __init__(self) -> None:
        bot_token = os.getenv("BOT_TOKEN")
        if not bot_token:
            raise ValueError("BOT_TOKEN is required. Set it in your .env file.")

        admin_id = os.getenv("ADMIN_ID")
        if not admin_id:
            raise ValueError("ADMIN_ID is required. Set it in your .env file.")

        avito_link = os.getenv("AVITO_REFERRAL_LINK")
        if not avito_link:
            raise ValueError("AVITO_REFERRAL_LINK is required. Set it in your .env file.")

        self.BOT_TOKEN = bot_token
        self.ADMIN_ID = int(admin_id)
        self.AVITO_REFERRAL_LINK = avito_link
        self.DB_PATH = os.getenv("DB_PATH", "data/bot.db")


settings = Settings()
