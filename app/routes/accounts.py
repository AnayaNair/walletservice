from typing import Annotated

from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    AccountResponse,
    BalanceResponse,
    CreateAccountRequest,
    DepositRequest,
    DepositResponse,
)
from app.services.wallet_service import (
    create_account,
    deposit,
    get_balance,
    list_accounts,
)


router = APIRouter(prefix="/accounts", tags=["accounts"])
DbSession = Annotated[Session, Depends(get_db)]
IdempotencyHeader = Annotated[
    str | None, Header(alias="Idempotency-Key", max_length=255)
]


@router.post("", response_model=AccountResponse, status_code=201)
def post_account(
    request: CreateAccountRequest,
    db: DbSession,
    idempotency_key: IdempotencyHeader = None,
):
    return create_account(db, request.owner_name, idempotency_key)


@router.get("", response_model=list[AccountResponse])
def read_accounts(db: DbSession):
    return list_accounts(db)


@router.post("/{account_id}/deposit", response_model=DepositResponse)
def post_deposit(
    account_id: str,
    request: DepositRequest,
    db: DbSession,
    idempotency_key: IdempotencyHeader = None,
):
    return deposit(db, account_id, request.amount_paise, idempotency_key)


@router.get("/{account_id}/balance", response_model=BalanceResponse)
def read_balance(account_id: str, db: DbSession):
    return get_balance(db, account_id)
