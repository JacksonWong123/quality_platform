import secrets

from fastapi import APIRouter
from sqlalchemy import select

from sut.db import Session
from sut.models import Account, AuthToken
from sut.schemas import DataResponse, ErrorResponse, Login, TokenView
from sut.security import token_hash, unauthorized, verify_password

router = APIRouter(tags=["account"])


@router.post(
    "/auth/login",
    responses={
        401: {
            "model": ErrorResponse,
            "description": "invalid_credentials: Invalid email or password.",
        }
    },
    response_model=DataResponse[TokenView],
)
async def login(body: Login, session: Session):
    account = await session.scalar(
        select(Account)
        .where(Account.email == body.email, Account.deleted_at.is_(None))
        .with_for_update()
    )
    if account is None or not await verify_password(body.password, account.password_hash):
        raise unauthorized("invalid_credentials", "Invalid email or password")
    token = secrets.token_urlsafe(32)
    session.add(AuthToken(token_hash=token_hash(token), account_id=account.id))
    await session.commit()
    return {"data": TokenView(access_token=token, account_id=account.id)}
