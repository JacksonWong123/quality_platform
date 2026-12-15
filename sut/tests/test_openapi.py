import json

import pytest

from sut.config import Settings
from sut.main import create_app


@pytest.fixture(scope="module")
def spec():
    return create_app(Settings(bugs="")).openapi()


def test_operations(spec):
    groups = {tag["name"] for tag in spec["tags"]}
    assert groups == {"account", "order"}
    paths = spec["paths"]
    assert {path: set(methods) for path, methods in paths.items()} == {
        "/accounts": {"post"},
        "/auth/login": {"post"},
        "/accounts/{id}": {"patch", "delete"},
        "/orders": {"post", "get"},
        "/orders/{id}": {"get", "patch", "delete"},
    }
    assert spec["components"]["securitySchemes"]["HTTPBearer"] == {
        "type": "http",
        "scheme": "bearer",
    }
    for path, methods in paths.items():
        for operation in methods.values():
            assert operation["tags"] == ["order" if path.startswith("/orders") else "account"]
            if path in ("/accounts", "/auth/login"):
                assert not operation.get("security")
            else:
                assert operation["security"] == [{"HTTPBearer": []}]
                assert "missing_token" in operation["responses"]["401"]["description"]
                assert "invalid_token" in operation["responses"]["401"]["description"]


def test_request_contract(spec):
    models = spec["components"]["schemas"]
    for name in ("OrderCreate", "OrderPatch"):
        quantity = models[name]["properties"]["quantity"]
        assert (quantity["type"], quantity["minimum"], quantity["maximum"]) == ("integer", 1, 99)
    for name in ("AccountCreate", "AccountPatch", "Login", "OrderCreate", "OrderPatch"):
        assert models[name]["additionalProperties"] is False
    for name in ("AccountPatch", "OrderPatch"):
        assert models[name]["minProperties"] == 1


def test_documented_errors(spec):
    paths = spec["paths"]
    assert "email_taken" in paths["/accounts"]["post"]["responses"]["409"]["description"]
    assert "invalid_credentials" in paths["/auth/login"]["post"]["responses"]["401"]["description"]
    for method in ("patch", "delete"):
        description = paths["/accounts/{id}"][method]["responses"]["404"]["description"].lower()
        assert "account_not_found" in description and "current account" in description
    for method in ("get", "patch", "delete"):
        description = paths["/orders/{id}"][method]["responses"]["404"]["description"].lower()
        assert "order_not_found" in description
        assert "other" not in description and "owner" not in description
    for methods in paths.values():
        for operation in methods.values():
            for code, response in operation["responses"].items():
                if code in {"401", "404", "409", "422"}:
                    schema = response["content"]["application/json"]["schema"]["$ref"]
                    expected = "HTTPValidationError" if code == "422" else "ErrorResponse"
                    assert schema == f"#/components/schemas/{expected}"


def test_switch_is_invisible_to_openapi(spec):
    assert "invalid_quantity" not in json.dumps(spec)
    assert all(
        "400" not in op["responses"] for path in spec["paths"].values() for op in path.values()
    )
    assert create_app(Settings(bugs="reject_99")).openapi() == spec


def test_all_switches_preserve_snapshot():
    from pathlib import Path

    from sut.bugs import KNOWN_BUGS

    fixture = Path(__file__).resolve().parents[2] / "backend/tests/fixtures/shop_openapi.json"
    for enabled in ("", ",".join(sorted(KNOWN_BUGS))):
        spec = create_app(Settings(bugs=enabled)).openapi()
        assert (
            json.dumps(spec, ensure_ascii=False, indent=2) + "\n"
        ).encode() == fixture.read_bytes()
