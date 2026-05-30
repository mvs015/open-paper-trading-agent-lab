from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "market.sqlite3"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    fred_api_key: str | None = Field(default=None, alias="FRED_API_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    deepseek_api_key: str | None = Field(default=None, alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field(default="https://api.deepseek.com", alias="DEEPSEEK_BASE_URL")
    deepseek_model: str = Field(default="deepseek-v4-flash", alias="DEEPSEEK_MODEL")
    stooq_api_key: str | None = Field(default=None, alias="STOOQ_API_KEY")
    alpha_vantage_api_key: str | None = Field(default=None, alias="ALPHA_VANTAGE_API_KEY")
    kis_app_key: str | None = Field(default=None, alias="KIS_APP_KEY")
    kis_app_secret: str | None = Field(default=None, alias="KIS_APP_SECRET")
    kis_base_url: str = Field(default="https://openapivts.koreainvestment.com:29443", alias="KIS_BASE_URL")
    kis_account_no: str | None = Field(default=None, alias="KIS_ACCOUNT_NO")
    kis_account_product_code: str = Field(default="01", alias="KIS_ACCOUNT_PRODUCT_CODE")
    trading_mode: str = Field(default="paper", alias="TRADING_MODE")
    database_url: str = Field(default=f"sqlite:///{DB_PATH}", alias="DATABASE_URL")


settings = Settings()
