from typer.testing import CliRunner

from qp.cli import app


def test_eval_cli_options():
    invoke = CliRunner().invoke
    assert invoke(app, ["eval", "check"]).exit_code == 0
    for args in [
        ["--only", "no-such-task"],
        ["--repeat", "0"],
        ["--bugs", "typo"],
        ["--sut", "external", "--bugs", "reject_99"],
    ]:
        assert invoke(app, ["eval", "run", *args]).exit_code == 2
