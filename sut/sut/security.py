import hashlib
import secrets

from starlette.concurrency import run_in_threadpool

ITERATIONS = 600_000


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)


async def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = await run_in_threadpool(_derive, password, salt)
    return f"{salt.hex()}:{digest.hex()}"
