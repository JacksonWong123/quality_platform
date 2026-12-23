from typing import Annotated

from fastapi import APIRouter, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from sut.bugs import bug_active, bug_enabled
from sut.db import Session
from sut.errors import TOKEN_ERRORS, ApiError
from sut.models import Account, utc_now
from sut.schemas import AccountCreate, AccountPatch, AccountView, DataResponse, ErrorResponse
from sut.security import account_for, hash_password, verify_password

router = APIRouter(tags=["account"])
ACCOUNT_ERRORS = {
    **TOKEN_ERRORS,
    404: {
        "model": ErrorResponse,
        "description": "account_not_found: Account does not exist or is not the current account.",
    },
}


@router.post(
    "/accounts",
    status_code=201,
    responses={
        409: {"model": ErrorResponse, "description": "email_taken: Email is already registered."}
    },
    response_model=DataResponse[AccountView],
)
async def register(body: AccountCreate, request: Request, session: Session):
    if bug_enabled(request, "sqli_email") and "'" in body.email:
        raise ApiError(500, "internal_error", "Registration failed")
    if bug_enabled(request, "sqli_nickname") and "'" in (body.nickname or ""):
        raise ApiError(500, "internal_error", "Registration failed")
    if bug_enabled(request, "dup_email"):
        previous = await session.scalar(
            select(Account).where(Account.email == body.email, Account.deleted_at.is_(None))
        )
        if previous is not None and await verify_password(body.password, previous.password_hash):
            return {"data": previous}
    if bug_enabled(request, "reregister_deleted_email"):
        # No FOR UPDATE: on an email nobody deleted it locks the gap, and parallel sign-ups
        # deadlock into a 500 that would pass for a detection.
        previous = await session.scalar(
            select(Account).where(Account.email == body.email, Account.deleted_at.is_not(None))
        )
        if previous is not None:
            previous.email = f"deleted:{previous.id}"
            await session.flush()
    account = Account(
        email=body.email,
        password_hash=await hash_password(body.password, request.app.state.pbkdf2_iterations),
        nickname=body.nickname,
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


async def target_account(
    session: Session, id: int, account: Account | None, others: str
) -> Account:
    """The account named in the path: the caller, or anyone for an anonymous caller or while
    the switch others is on."""
    if account is not None and id == account.id:
        return account
    if account is None or bug_active(others):
        target = await session.scalar(
            select(Account).where(Account.id == id, Account.deleted_at.is_(None)).with_for_update()
        )
        if target is not None:
            return target
    raise ApiError(404, "account_not_found", "Account not found")


@router.patch("/accounts/{id}", responses=ACCOUNT_ERRORS, response_model=DataResponse[AccountView])
async def update_account(
    id: int,
    body: AccountPatch,
    request: Request,
    caller: Annotated[Account, account_for("deleted_token_patch_account")],
    session: Session,
):
    """Update one or more fields. Send a null nickname to clear it."""
    account = await target_account(session, id, caller, "patch_other_account")
    if "nickname" in body.model_fields_set:
        account.nickname = body.nickname
    if "password" in body.model_fields_set and not bug_active("password_not_saved"):
        account.password_hash = await hash_password(
            body.password, request.app.state.pbkdf2_iterations
        )
    await session.commit()
    return {"data": account}


@router.delete("/accounts/{id}", responses=ACCOUNT_ERRORS, status_code=204)
async def delete_account(
    id: int,
    caller: Annotated[
        Account | None,
        account_for("deleted_token_delete_account", anonymous="auth_bypass_delete_account"),
    ],
    session: Session,
):
    """Soft-delete the account and revoke all of its tokens. Existing orders are retained."""
    account = await target_account(session, id, caller, "delete_other_account")
    account.deleted_at = utc_now()
    await session.commit()
