from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class DataResponse[T](BaseModel):
    data: T


class RequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


Email = Annotated[EmailStr, Field(max_length=254), AfterValidator(str.lower)]
Password = Annotated[str, Field(min_length=8, max_length=64)]
Nickname = Annotated[str, Field(min_length=1, max_length=32)]
UtcTimestamp = Annotated[datetime, AfterValidator(lambda value: value.replace(tzinfo=UTC))]


class AccountCreate(RequestBody):
    email: Email
    password: Password
    nickname: Nickname | None = None


class AccountView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    nickname: str | None
    created_at: UtcTimestamp
    updated_at: UtcTimestamp
