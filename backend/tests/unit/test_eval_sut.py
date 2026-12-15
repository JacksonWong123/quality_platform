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
