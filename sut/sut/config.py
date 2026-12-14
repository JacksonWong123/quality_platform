from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SUT_")

    database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/shop"
    bugs: str = ""
