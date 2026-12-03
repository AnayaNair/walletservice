from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, install_account_owner_name_triggers
from app.services.wallet_service import create_account, deposit, get_balance


def test_wallet_data_survives_engine_restart(tmp_path):
    database_path = tmp_path / "persistent-wallet.db"
    database_url = f"sqlite:///{database_path}"
    first_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=first_engine)
    install_account_owner_name_triggers(first_engine)
    FirstSession = sessionmaker(
        bind=first_engine, autoflush=False, expire_on_commit=False
    )

    with FirstSession() as db:
        account = create_account(db, "Persistent owner")
        deposit(db, account["id"], 475)
        account_id = account["id"]

    first_engine.dispose()

    reopened_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )
    ReopenedSession = sessionmaker(
        bind=reopened_engine, autoflush=False, expire_on_commit=False
    )
    with ReopenedSession() as db:
        assert get_balance(db, account_id) == {
            "account_id": account_id,
            "balance_paise": 475,
        }

    reopened_engine.dispose()
