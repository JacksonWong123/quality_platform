import httpx
import pytest

from qp.eval.sut import ComposeSut, ExternalSut


async def test_switch_and_verify():
    commands = []

    async def execute(args, env, cwd):
        commands.append((args, env["SUT_BUGS"], env["SUT_PBKDF2_ITERATIONS"]))

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"bugs": ["reject_99"]}))
    ) as client:
        sut = ComposeSut("http://sut", client, execute)
        await sut.configure("reject_99")
        assert commands == [
            (
                ["docker", "compose", "up", "-d", "--wait", "--force-recreate", "--no-deps", "sut"],
                "reject_99",
                "1000",
            )
        ]
        with pytest.raises(ValueError, match="bugs"):
            await sut.configure(None)
        with pytest.raises(ValueError, match="external"):
            await ExternalSut("http://sut", client).configure("reject_99")


async def test_compose_uses_isolated_database_and_restores(monkeypatch):
    commands = []

    async def execute(args, env, cwd):
        commands.append(env.get("SUT_DATABASE_URL"))

    monkeypatch.delenv("QP_EVAL_SUT_DATABASE_URL", raising=False)
    monkeypatch.setenv("SUT_DATABASE_URL", "mysql+asyncmy://qp:qp@mysql:3306/shop")
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda req: httpx.Response(200, json={"bugs": []}))
    ) as client:
        sut = ComposeSut("http://sut", client, execute)
        await sut.configure(None)
        await sut.configure(None, restore=True)
    assert commands == ["mysql+asyncmy://qp:qp@mysql:3306/shop_eval", None]


@pytest.mark.parametrize("name", ["shop", "qp_eval", "shop_test"])
async def test_reject_unsafe_database(name):
    from qp.eval.sut import reset_database

    with pytest.raises(ValueError, match="_eval"):
        await reset_database(f"mysql+asyncmy://qp:qp@localhost/{name}")
