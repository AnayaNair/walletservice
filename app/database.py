import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./wallet.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False, "timeout": 30}
    if DATABASE_URL.startswith("sqlite")
    else {},
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(connection, _record):
    if DATABASE_URL.startswith("sqlite"):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def install_account_owner_name_triggers(bind) -> None:
    if bind.dialect.name != "sqlite":
        return

    with bind.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TRIGGER IF NOT EXISTS accounts_owner_name_unique_insert
            BEFORE INSERT ON accounts
            WHEN NEW.owner_name IS NOT NULL AND EXISTS (
                SELECT 1 FROM accounts
                WHERE owner_name IS NOT NULL
                  AND lower(trim(owner_name)) = lower(trim(NEW.owner_name))
            )
            BEGIN
                SELECT RAISE(ABORT, 'duplicate account owner name');
            END
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TRIGGER IF NOT EXISTS accounts_owner_name_unique_update
            BEFORE UPDATE OF owner_name ON accounts
            WHEN NEW.owner_name IS NOT NULL AND EXISTS (
                SELECT 1 FROM accounts
                WHERE id != OLD.id
                  AND owner_name IS NOT NULL
                  AND lower(trim(owner_name)) = lower(trim(NEW.owner_name))
            )
            BEGIN
                SELECT RAISE(ABORT, 'duplicate account owner name');
            END
            """
        )


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    install_account_owner_name_triggers(engine)
