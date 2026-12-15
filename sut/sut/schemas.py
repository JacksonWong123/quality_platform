from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import (
    MISSING,
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

from sut.models import OrderStatus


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


class Login(RequestBody):
    email: Email
    password: str


class TokenView(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    account_id: int


class PatchBody(RequestBody):
    model_config = ConfigDict(json_schema_extra={"minProperties": 1})

    @model_validator(mode="after")
    def require_change(self):
        if not self.model_fields_set:
            raise ValueError("At least one field is required")
        return self


class AccountPatch(PatchBody):
    nickname: Nickname | None = None
    password: Password | MISSING = MISSING


Product = Annotated[str, Field(min_length=1, max_length=64)]
Quantity = Annotated[int, Field(strict=True, ge=1, le=99)]
Remark = Annotated[str, Field(max_length=200)]


class OrderCreate(RequestBody):
    product: Product
    quantity: Quantity
    remark: Remark | None = None


class OrderView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_id: int
    product: str
    quantity: int
    remark: str | None
    status: OrderStatus
    created_at: UtcTimestamp
    updated_at: UtcTimestamp


class OrderList(BaseModel):
    items: list[OrderView]
    total: int


class OrderPatch(PatchBody):
    quantity: Quantity | MISSING = MISSING
    remark: Remark | None = None
    status: OrderStatus | MISSING = MISSING
