import re
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictInt,
    field_validator,
    model_validator,
)

from qp.engine.jsonpath import parse


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


def valid_path(value: str):
    parse(value)
    return value


JsonPath = Annotated[str, AfterValidator(valid_path)]
Scope = Literal["single", "from", "module"]
Status = Literal["pass", "fail", "skip", "error"]
PATH_PARAM = re.compile(r"\{([A-Za-z_]\w*)\}")


class StatusEq(Model):
    type: Literal["status_eq"]
    expected: StrictInt


class JsonEq(Model):
    type: Literal["json_eq"]
    path: JsonPath
    expected: JsonValue


class JsonExists(Model):
    type: Literal["json_exists", "json_not_exists"]
    path: JsonPath


Assertion = Annotated[StatusEq | JsonEq | JsonExists, Field(discriminator="type")]


class ExtractRule(Model):
    var: str = Field(pattern=r"^[A-Za-z_]\w*$")
    path: JsonPath
    required: bool = False

    @field_validator("var")
    @classmethod
    def reserved(cls, value):
        if value == "run_id":
            raise ValueError("run_id is reserved")
        return value


class CaseSpec(Model):
    id: UUID | None = None
    title: str = Field(min_length=1, max_length=255)
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str = Field(pattern=r"^/", max_length=512)
    path_params: dict[str, JsonValue] = Field(default_factory=dict)
    query: dict[str, JsonValue] = Field(default_factory=dict)
    headers: dict[str, JsonValue] = Field(default_factory=dict)
    body_type: Literal["none", "json"] = "none"
    body: JsonValue = None
    extract: list[ExtractRule] = Field(default_factory=list)
    assertions: list[Assertion] = Field(default_factory=list)
    notes: str | None = None

    @model_validator(mode="before")
    @classmethod
    def infer_body(cls, values):
        if isinstance(values, dict) and "body" in values and "body_type" not in values:
            return {**values, "body_type": "json"}
        return values

    @model_validator(mode="after")
    def check_request(self):
        if set(PATH_PARAM.findall(self.path)) != self.path_params.keys() or re.search(
            r"[{}]", PATH_PARAM.sub("", self.path)
        ):
            raise ValueError("path_params must match every {name} in path")
        if self.body_type == "none" and self.body is not None:
            raise ValueError("body requires body_type json")
        return self


class AssertionResult(Model):
    type: str
    path: str | None = None
    expected: JsonValue = None
    actual: JsonValue = None
    missing: bool = False
    passed: bool
    message: str


class CaseOutcome(Model):
    status: Status
    request: dict = Field(default_factory=dict)
    response: dict | None = None
    assertion_results: list[AssertionResult] = Field(default_factory=list)
    extracted: dict = Field(default_factory=dict)
    missing_vars: list[str] = Field(default_factory=list)
    duration_ms: int | None = None
    error: str | None = None
