from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="QP_")
    database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/qp"
    eval_database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/qp_eval"
    eval_sut_database_url: str = "mysql+asyncmy://qp:qp@127.0.0.1:3306/shop_eval"
    http_timeout: float = Field(default=10, gt=0)
    ai_model: str = "deepseek-flash"
    deepseek_api_key: SecretStr | None = Field(default=None, validation_alias="DEEPSEEK_API_KEY")
