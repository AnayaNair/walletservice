# Wallet Service

A small FastAPI wallet backend using Python 3.11, SQLite, and SQLAlchemy 2.x.
Balances are stored as integer paise. Transfer writes use SQLite's
`BEGIN IMMEDIATE` transaction so a balance check and debit cannot race another
writer. Mutating endpoints accept an optional `Idempotency-Key` header.

## Install

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Start

From this directory, run the single startup command:

```powershell
python -m uvicorn app.main:app --reload
```

The service creates `wallet.db` in the current directory on startup. Set
`DATABASE_URL` to use a different SQLAlchemy database URL. Open
<http://127.0.0.1:8000/> for the wallet dashboard, or
<http://127.0.0.1:8000/docs> for interactive API documentation.

## Deploy a demo to Render

The repository includes a Render Blueprint (`render.yaml`). In Render, choose
**New > Blueprint**, connect `AnayaNair/walletservice`, and deploy the
`walletservice` service. Render will build the app and provide its public URL.
The deployment uses a free instance and SQLite on ephemeral storage: wallet
data can be erased when the service restarts or redeploys. The demo has no
authentication, so anyone with the URL can create accounts, deposit, or
transfer funds. Do not use it for real money or sensitive data.

## API

- `POST /accounts` — create an account; optional JSON body: `{"owner_name":"Ari"}`
- `GET /accounts` — list accounts for the dashboard
- `POST /accounts/{account_id}/deposit` — deposit `{"amount_paise": 500}`
- `POST /transfers` — transfer with `source_account_id`,
  `destination_account_id`, and `amount_paise`
- `GET /accounts/{account_id}/balance` — read the paise balance

Send `Idempotency-Key: <unique-key>` on a create, deposit, or transfer request
to safely retry it. Reusing the same key with a different request returns
`409 Conflict`. Transfer rows and deposit rows are retained in the database.
Owner names are trimmed and unique regardless of letter case; duplicate names
return `409 Conflict`.
Insufficient funds return `409 Conflict`; unknown accounts return `404 Not
Found`; invalid transfer directions return `400 Bad Request`.

## Tests

```powershell
python -m pytest
```
