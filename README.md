# FinTrack API

FastAPI backend for a finance-style dashboard: **users and roles**, **financial records** (with **soft delete**), **aggregated dashboard** data, **JWT auth**, and **PostgreSQL** via SQLAlchemy 2 (async).

## API documentation

- **Markdown reference:** [docs/API.md](docs/API.md) — endpoints, roles, bodies, query params, errors, and examples.
- **Interactive (when the server is running):** [Swagger UI](http://127.0.0.1:8000/docs) · [ReDoc](http://127.0.0.1:8000/redoc) · OpenAPI JSON at `/openapi.json`.

## Assumptions

- **Currency**: single currency **INR** (rupee), stored per row as `currency_code` default `INR` and `Numeric(14,2)` amounts.
- **Timezone**: reporting uses **`Asia/Kolkata` (IST, UTC+5:30)**. Calendar fields like `occurred_on` are plain **dates** (no time-of-day); treat them as business dates in India. *(India uses IST, not UTC+4:30.)*
- **Local only**: run Postgres on your machine; no deployment config.
- **Pagination**: `page` (≥1) and `page_size` (≥1); **`page_size` is capped at `MAX_PAGE_SIZE` (default 10)**.
- **Ownership**: each record has `owner_id` (the admin who created it). **Analysts and admins** see **all** non-deleted records for org-wide analytics; **viewers** do not get record CRUD/list routes—only dashboard endpoints.
- **Soft delete**: `DELETE /api/records/{id}` sets `deleted_at`; lists and summaries **exclude** soft-deleted rows. Admins can **`POST /api/records/{id}/restore`**.

## Roles

| Role    | Dashboard (`/api/dashboard/*`) | List/get records | Create/update/delete records | User management |
|---------|----------------------------------|------------------|------------------------------|-----------------|
| viewer  | yes                              | no               | no                           | no              |
| analyst | yes                              | yes              | no                           | no              |
| admin   | yes                              | yes              | yes                          | yes             |

## Setup (local)

1. **PostgreSQL**  
   Create a database and user, e.g.:

   ```bash
   createdb fintrack
   createuser fintrack
   ```

   Adjust credentials in `.env` (see `.env.example`).

2. **Python**

   ```bash
   cd FinTrack
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   # edit .env: DATABASE_URL, JWT_SECRET_KEY, optional admin password
   ```

3. **Bootstrap admin**

   ```bash
   PYTHONPATH=. python -m app.seed
   ```

4. **Run API**

   ```bash
   PYTHONPATH=. uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

   Open **http://127.0.0.1:8000/docs** for OpenAPI.

## Auth

- `POST /api/auth/login` with JSON `{ "email", "password" }` → `{ "access_token", "token_type": "bearer" }`.
- Send `Authorization: Bearer <token>` on protected routes.

## Main endpoints

- **Users (admin)**: `POST/GET/PATCH /api/users`, `GET /api/users/{id}`  
- **Records (analyst+ list/get; admin write)**: `GET/POST /api/records`, `GET/PATCH/DELETE /api/records/{id}`, `POST /api/records/{id}/restore`  
- **Dashboard (any authenticated role)**:  
  - `GET /api/dashboard/summary` — totals, net, category breakdown; optional `date_from`, `date_to`  
  - `GET /api/dashboard/recent` — recent non-deleted records (paginated)  
  - `GET /api/dashboard/trends` — `granularity=week|month`, optional date range  

List endpoints support `page` and `page_size` (capped). Records list supports filters: `entry_type`, `category`, `date_from`, `date_to`, `search`.

## Tradeoffs

- **Schema sync**: tables are created on startup (`create_all`). For production you would add Alembic migrations.
- **Trend buckets**: PostgreSQL `date_trunc` on `occurred_on` as timestamp-at-midnight; suitable when `occurred_on` is the Indian business calendar date.
