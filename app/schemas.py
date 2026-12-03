from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CreateAccountRequest(BaseModel):
    owner_name: str | None = Field(default=None, max_length=120)


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    owner_name: str | None
    balance_paise: int


class DepositRequest(BaseModel):
    amount_paise: int = Field(gt=0)


class DepositResponse(BaseModel):
    account_id: str
    amount_paise: int
    balance_paise: int


class TransferRequest(BaseModel):
    source_account_id: str
    destination_account_id: str
    amount_paise: int = Field(gt=0)


class TransferResponse(BaseModel):
    id: str
    source_account_id: str
    destination_account_id: str
    amount_paise: int
    created_at: datetime


class BalanceResponse(BaseModel):
    account_id: str
    balance_paise: int
