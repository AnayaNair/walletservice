from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session
from typing import Annotated

from app.database import get_db
from app.schemas import TransferRequest, TransferResponse
from app.services.wallet_service import transfer


router = APIRouter(prefix="/transfers", tags=["transfers"])


@router.post("", response_model=TransferResponse, status_code=201)
def post_transfer(
    request: TransferRequest,
    db: Annotated[Session, Depends(get_db)],
    idempotency_key: Annotated[
        str | None, Header(alias="Idempotency-Key", max_length=255)
    ] = None,
):
    return transfer(
        db,
        request.source_account_id,
        request.destination_account_id,
        request.amount_paise,
        idempotency_key,
    )
