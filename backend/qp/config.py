from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="QP_")
    database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/qp"
    http_timeout: float = Field(default=10, gt=0)
