import hashlib
import json
from contextlib import contextmanager
from uuid import uuid4

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models import Account, Deposit, IdempotencyRecord, Transfer


class WalletError(Exception):
    status_code = 400

    def __init__(self, detail: str):
        self.detail = detail
        super().__init__(detail)


class AccountNotFound(WalletError):
    status_code = 404


class InsufficientFunds(WalletError):
    status_code = 409


class IdempotencyConflict(WalletError):
    status_code = 409


class InvalidTransfer(WalletError):
    status_code = 400


class InvalidIdempotencyKey(WalletError):
    status_code = 422


class DuplicateAccountOwner(WalletError):
    status_code = 409


class InvalidOwnerName(WalletError):
    status_code = 422


@contextmanager
def _write_transaction(db: Session):
    try:
        db.execute(text("BEGIN IMMEDIATE"))
        yield
        db.commit()
    except Exception:
        db.rollback()
        raise


def _request_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _validate_key(key: str | None) -> None:
    if key is not None and not key.strip():
        raise InvalidIdempotencyKey("Idempotency-Key must not be blank.")


def _cached_response(
    db: Session, scope: str, key: str | None, request_hash: str
) -> dict | None:
    if key is None:
        return None

    record = db.get(IdempotencyRecord, (scope, key))
    if record is None:
        return None
    if record.request_hash != request_hash:
        raise IdempotencyConflict(
            "This Idempotency-Key was already used with a different request."
        )
    return json.loads(record.response_json)


def _save_idempotency(
    db: Session,
    scope: str,
    key: str | None,
    request_hash: str,
    response: dict,
) -> None:
    if key is not None:
        db.add(
            IdempotencyRecord(
                scope=scope,
                key=key,
                request_hash=request_hash,
                response_json=json.dumps(response, separators=(",", ":")),
            )
        )


def create_account(
    db: Session, owner_name: str | None, idempotency_key: str | None = None
) -> dict:
    _validate_key(idempotency_key)
    if owner_name is not None:
        owner_name = owner_name.strip()
        if not owner_name:
            raise InvalidOwnerName("Owner name must not be blank.")

    scope = "accounts:create"
    payload = {"owner_name": owner_name}
    request_hash = _request_hash(payload)

    with _write_transaction(db):
        cached = _cached_response(db, scope, idempotency_key, request_hash)
        if cached is not None:
            return cached

        if owner_name is not None:
            existing_names = db.scalars(
                select(Account.owner_name).where(Account.owner_name.is_not(None))
            ).all()
            normalized_name = owner_name.casefold()
            if any(name.casefold() == normalized_name for name in existing_names):
                raise DuplicateAccountOwner(
                    "An account with this owner name already exists."
                )

        account = Account(id=str(uuid4()), owner_name=owner_name, balance_paise=0)
        db.add(account)
        db.flush()
        response = {
            "id": account.id,
            "owner_name": account.owner_name,
            "balance_paise": account.balance_paise,
        }
        _save_idempotency(
            db, scope, idempotency_key, request_hash, response
        )
        return response


def deposit(
    db: Session,
    account_id: str,
    amount_paise: int,
    idempotency_key: str | None = None,
) -> dict:
    _validate_key(idempotency_key)
    scope = f"accounts:{account_id}:deposit"
    payload = {"account_id": account_id, "amount_paise": amount_paise}
    request_hash = _request_hash(payload)

    with _write_transaction(db):
        cached = _cached_response(db, scope, idempotency_key, request_hash)
        if cached is not None:
            return cached

        account = db.get(Account, account_id)
        if account is None:
            raise AccountNotFound("Account not found.")

        account.balance_paise += amount_paise
        db.add(
            Deposit(
                id=str(uuid4()),
                account_id=account_id,
                amount_paise=amount_paise,
            )
        )
        db.flush()
        response = {
            "account_id": account.id,
            "amount_paise": amount_paise,
            "balance_paise": account.balance_paise,
        }
        _save_idempotency(
            db, scope, idempotency_key, request_hash, response
        )
        return response


def transfer(
    db: Session,
    source_account_id: str,
    destination_account_id: str,
    amount_paise: int,
    idempotency_key: str | None = None,
) -> dict:
    _validate_key(idempotency_key)
    if source_account_id == destination_account_id:
        raise InvalidTransfer("Source and destination accounts must be different.")

    scope = "transfers:create"
    payload = {
        "source_account_id": source_account_id,
        "destination_account_id": destination_account_id,
        "amount_paise": amount_paise,
    }
    request_hash = _request_hash(payload)

    with _write_transaction(db):
        cached = _cached_response(db, scope, idempotency_key, request_hash)
        if cached is not None:
            return cached

        accounts = db.scalars(
            select(Account)
            .where(Account.id.in_([source_account_id, destination_account_id]))
            .order_by(Account.id)
        ).all()
        account_by_id = {account.id: account for account in accounts}
        source = account_by_id.get(source_account_id)
        destination = account_by_id.get(destination_account_id)
        if source is None or destination is None:
            raise AccountNotFound("Source or destination account not found.")
        if source.balance_paise < amount_paise:
            raise InsufficientFunds("Insufficient balance.")

        source.balance_paise -= amount_paise
        destination.balance_paise += amount_paise
        transfer_record = Transfer(
            id=str(uuid4()),
            source_account_id=source_account_id,
            destination_account_id=destination_account_id,
            amount_paise=amount_paise,
        )
        db.add(transfer_record)
        db.flush()
        response = {
            "id": transfer_record.id,
            "source_account_id": transfer_record.source_account_id,
            "destination_account_id": transfer_record.destination_account_id,
            "amount_paise": transfer_record.amount_paise,
            "created_at": transfer_record.created_at.isoformat(),
        }
        _save_idempotency(
            db, scope, idempotency_key, request_hash, response
        )
        return response


def get_balance(db: Session, account_id: str) -> dict:
    account = db.get(Account, account_id)
    if account is None:
        raise AccountNotFound("Account not found.")
    return {"account_id": account.id, "balance_paise": account.balance_paise}


def list_accounts(db: Session) -> list[Account]:
    return list(
        db.scalars(select(Account).order_by(Account.created_at, Account.id)).all()
    )
