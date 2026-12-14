from fastapi import APIRouter
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError

from sut.db import Session
from sut.errors import ApiError
from sut.models import Account, AuthToken, utc_now
from sut.schemas import AccountCreate, AccountPatch, AccountView, DataResponse
from sut.security import CurrentAccount, hash_password

router = APIRouter(tags=["account"])


@router.post("/accounts", status_code=201, response_model=DataResponse[AccountView])
async def register(body: AccountCreate, session: Session):
    account = Account(
        email=body.email, password_hash=await hash_password(body.password), nickname=body.nickname
    )
    session.add(account)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        if exc.orig.args[0] == 1062:  # MySQL duplicate key
            raise ApiError(409, "email_taken", "Email is already registered") from exc
        raise
    return {"data": account}


def require_self(id: int, account: Account):
    if id != account.id:
        raise ApiError(404, "account_not_found", "Account not found")


@router.patch("/accounts/{id}", response_model=DataResponse[AccountView])
async def update_account(id: int, body: AccountPatch, account: CurrentAccount, session: Session):
    require_self(id, account)
    if "nickname" in body.model_fields_set:
        account.nickname = body.nickname
    if "password" in body.model_fields_set:
        account.password_hash = await hash_password(body.password)
    await session.commit()
    return {"data": account}


@router.delete("/accounts/{id}", status_code=204)
async def delete_account(id: int, account: CurrentAccount, session: Session):
    require_self(id, account)
    account.deleted_at = utc_now()
    await session.execute(delete(AuthToken).where(AuthToken.account_id == account.id))
    await session.commit()
