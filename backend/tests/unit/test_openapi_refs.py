from qp.io.openapi import expand_refs


def test_local_refs_and_cycles():
    ref = {"$ref": "#/components/schemas/A"}
    doc = {
        "components": {
            "schemas": {
                "A": {"properties": {"child": ref, "leaf": {"$ref": "#/components/schemas/B"}}},
                "B": {"type": "number"},
            }
        }
    }
    result = expand_refs([ref, ref], doc)
    assert result == [{"properties": {"child": ref, "leaf": {"type": "number"}}}] * 2
    assert doc["components"]["schemas"]["A"]["properties"]["leaf"] == {
        "$ref": "#/components/schemas/B"
    }
