import hashlib
import secrets
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from sut.bugs import bug_active
from sut.db import Session
from sut.errors import ApiError
from sut.models import Account, AuthToken

ITERATIONS = 600_000


def _derive(password: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)


async def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_bytes(16)
    digest = await run_in_threadpool(_derive, password, salt, iterations)
    return f"{iterations}:{salt.hex()}:{digest.hex()}"


async def verify_password(password: str, stored: str) -> bool:
    *prefix, salt, digest = stored.split(":")
    iterations = int(prefix[0]) if prefix else ITERATIONS
    actual = await run_in_threadpool(_derive, password, bytes.fromhex(salt), iterations)
    return secrets.compare_digest(actual, bytes.fromhex(digest))


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def unauthorized(code: str, message: str) -> ApiError:
    return ApiError(401, code, message, headers={"WWW-Authenticate": "Bearer"})


bearer = HTTPBearer(auto_error=False)
Credentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]


def account_for(deleted_token: str = "", anonymous: str = ""):
    """Build the authentication dependency of one operation.

    Soft deletion keeps token rows, so the deleted_at check alone revokes them. The switch
    named by deleted_token skips that check; the one named by anonymous lets a request
    without a token through as None.
    """

    async def current_account(session: Session, credentials: Credentials) -> Account | None:
        if credentials is None and bug_active(anonymous):
            return None
        if credentials is None or len(credentials.credentials.split()) != 1:
            raise unauthorized("missing_token", "A Bearer token is required")
        account_id = (
            select(AuthToken.account_id)
            .where(AuthToken.token_hash == token_hash(credentials.credentials))
            .scalar_subquery()
        )
        query = select(Account).where(Account.id == account_id)
        if not bug_active(deleted_token):
            query = query.where(Account.deleted_at.is_(None))
        # Serialize authenticated operations with password changes and soft deletion.
        account = await session.scalar(query.with_for_update())
        if account is None:
            raise unauthorized("invalid_token", "Token is invalid")
        return account

    return Depends(current_account)


CurrentAccount = Annotated[Account, account_for()]
