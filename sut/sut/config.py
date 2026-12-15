from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SUT_")

    database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/shop"
    pbkdf2_iterations: int = Field(default=600_000, ge=1)
    bugs: str = ""
