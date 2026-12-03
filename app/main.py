from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from app.database import init_db
from app.routes import accounts, transfers
from app.services.wallet_service import WalletError


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Wallet Service", version="1.0.0", lifespan=lifespan)
app.include_router(accounts.router)
app.include_router(transfers.router)


@app.get("/", include_in_schema=False)
async def root():
    dashboard = Path(__file__).parent / "templates" / "index.html"
    return FileResponse(dashboard)


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)


@app.exception_handler(WalletError)
async def wallet_error_handler(_request: Request, exc: WalletError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )
