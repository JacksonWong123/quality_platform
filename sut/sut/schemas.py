from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import (
    MISSING,
    AfterValidator,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

from sut.bugs import bug_active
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

    @field_validator("email", mode="wrap")
    @classmethod
    def registration_email(cls, value, handler):
        if bug_active("email_unvalidated") and isinstance(value, str) and 0 < len(value) <= 254:
            return value.lower()
        normalized = handler(value)
        if bug_active("email_case_sensitive"):
            return value.split("@", 1)[0] + "@" + normalized.rsplit("@", 1)[1]
        return normalized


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

    @field_validator("quantity", mode="wrap")
    @classmethod
    def create_quantity(cls, value, handler):
        if type(value) is int:
            if value == 100 and bug_active("accept_100"):
                return value
            if value == 0 and bug_active("create_qty_zero_ok"):
                return value
            if value < 0 and bug_active("create_qty_negative_ok"):
                return value
        if bug_active("quantity_lax_type") and isinstance(value, str) and value.isdecimal():
            return handler(int(value))
        return handler(value)

    @field_validator("product", mode="wrap")
    @classmethod
    def product_length(cls, value, handler):
        if bug_active("product_no_maxlen") and isinstance(value, str) and len(value) > 64:
            return value
        return handler(value)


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

    @field_validator("quantity", mode="wrap")
    @classmethod
    def update_quantity(cls, value, handler):
        if bug_active("update_qty_unchecked") and type(value) is int and value <= 0:
            return value
        if (
            bug_active("rejected_patch_saved")
            and type(value) is int
            and not 1 <= value <= 99
            and abs(value) < 2**31  # beyond the column's range the write itself would fail
        ):
            return value
        return handler(value)

    @field_validator("status", mode="wrap")
    @classmethod
    def update_status(cls, value, handler):
        if bug_active("status_unvalidated"):
            if type(value) is int:
                # MySQL ENUM ordinals start at 1. Let the DB reject invalid members.
                members = tuple(OrderStatus)
                return members[value - 1] if 1 <= value <= len(members) else "invalid-ordinal"
            if isinstance(value, str):
                return value
        return handler(value)


def rejected_quantity(body: OrderPatch) -> list[dict]:
    """The errors a request normally gets for a quantity rejected_patch_saved let through."""
    if not bug_active("rejected_patch_saved") or "quantity" not in body.model_fields_set:
        return []
    try:
        TypeAdapter(Quantity).validate_python(body.quantity)
    except ValidationError as exc:
        return [e | {"loc": ("body", "quantity")} for e in exc.errors(include_url=False)]
    return []
