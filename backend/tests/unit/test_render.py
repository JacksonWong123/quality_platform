import pytest

from qp.engine.render import render


@pytest.mark.parametrize("value", [3, True, None, {"data": 1}, ["a"]])
def test_whole(value):
    actual, missing = render("{{ var }}", {"var": value})
    assert actual is value and not missing


def test_nested():
    source = {"{{key}}": [3, "a{{x}}:{{ z }}", "{{q}}", "{{n}}!"]}
    assert render(source, {"x": True, "n": None}) == (
        {"{{key}}": [3, "atrue:{{ z }}", "{{q}}", "null!"]},
        {"z", "q"},
    )


@pytest.mark.parametrize("n", [1, 9, 10, 64, 65, 199, 200, 201, 1000, 10000])
def test_text_has_exact_length(n):
    value, missing = render("{{text:" + str(n) + "}}", {})
    assert len(value) == n and not missing
    assert value.isalnum() and value == render("{{ text : " + str(n) + " }}", {"run_id": "x"})[0]
    if n >= 10:
        assert value.startswith("aaaaaaaa10") and value[n - n % 10 - 2 : n - n % 10].isdigit()


def test_text_concatenates_with_literals_and_variables():
    value, missing = render("x'{{text:198}}-{{suffix}}", {"suffix": "s"})
    assert len(value) == 2 + 198 + 2 and value.startswith("x'aaaaaaaa10") and not missing


@pytest.mark.parametrize("n", [18, 20, 64, 70, 100, 200, 253, 254])
def test_email_is_valid_with_exact_length(n):
    from email_validator import validate_email

    run_id = "0123456789ab"
    value, missing = render("{{email:" + str(n) + "}}", {"run_id": run_id})
    assert len(value) == n and not missing
    local, domain = value.split("@")
    assert len(local) <= 64 and all(1 <= len(label) <= 63 for label in domain.split("."))
    validate_email(value, check_deliverability=False)
    # The whole run id is in every address, so runs never share one.
    assert local.startswith(run_id)


@pytest.mark.parametrize("n", [255, 320])
def test_long_email_fails_only_by_length(n):
    from email_validator import EmailNotValidError, validate_email

    value, _ = render("{{email:" + str(n) + "}}", {"run_id": "0123456789ab"})
    assert len(value) == n
    with pytest.raises(EmailNotValidError, match="too long"):
        validate_email(value, check_deliverability=False)


def test_email_is_unique_per_run_and_stable_within_a_run():
    first = render(["{{email:254}}", "{{email:254}}"], {"run_id": "aaaaaaaaaaaa"})[0]
    second = render("{{email:254}}", {"run_id": "bbbbbbbbbbbb"})[0]
    assert first[0] == first[1] != second


@pytest.mark.parametrize(
    "token", ["text:0", "text:10001", "email:17", "email:321", "text:-1", "email: abc", "text:"]
)
def test_out_of_range_lengths_are_reported(token):
    value, missing = render("{{" + token + "}}", {"run_id": "r"})
    assert value == "{{" + token + "}}" and missing == {token.replace(" ", "")}


def test_generated_strings_are_not_variables():
    from qp.engine.render import placeholders

    assert placeholders({"a": "{{text:200}}", "b": "{{email:254}}", "c": "{{run_id}}"}) == {
        "run_id"
    }


@pytest.mark.parametrize("text", ["{{text:32}", "x{{email:254", "{{ text :3}} {{text:2"])
def test_unclosed_generated_strings_are_never_sent(text):
    from qp.engine.render import malformed_generated

    assert malformed_generated(text)
    assert render(text, {"run_id": "r"})[1]
