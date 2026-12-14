from fastapi import APIRouter
from sqlalchemy.exc import IntegrityError

from sut.db import Session
from sut.errors import ApiError
from sut.models import Account
from sut.schemas import AccountCreate, AccountView, DataResponse
from sut.security import hash_password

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
