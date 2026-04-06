# Finance Data Processing and Access Control Backend

A production-ready backend for a finance dashboard built with **FastAPI** and **Supabase (PostgreSQL)**.

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Framework | FastAPI | Async-ready, automatic OpenAPI docs, typed via Pydantic |
| Database | Supabase (PostgreSQL) | Managed Postgres with a clean Python SDK |
| Auth | Custom JWT (`python-jose`) | Full control over role claims |
| Password hashing | `passlib[bcrypt]` | Industry-standard, slow hash |

---

## Project Structure

```
app/
├── main.py               # FastAPI app, router registration, global error handlers
├── config.py             # Environment settings via pydantic-settings
├── database.py           # Singleton Supabase client
├── models/
│   └── enums.py          # UserRole, TransactionType enums
├── schemas/
│   ├── auth.py           # Login / token schemas
│   ├── user.py           # User create/update/response schemas
│   └── transaction.py    # Record create/update/filter/response schemas
├── routers/
│   ├── auth.py           # POST /auth/login
│   ├── users.py          # /users CRUD
│   ├── transactions.py   # /records CRUD + filtering
│   └── dashboard.py      # /dashboard summary endpoints
├── services/
│   ├── auth_service.py   # Login logic, JWT creation
│   ├── user_service.py   # User CRUD business logic
│   ├── transaction_service.py  # Record CRUD + soft delete
│   └── dashboard_service.py   # Aggregation queries
└── dependencies/
    └── auth.py           # JWT decode, get_current_user, require_roles()
supabase_schema.sql       # Run once in Supabase SQL Editor
requirements.txt
.env.example
```

---

## Setup

### 1. Clone and install dependencies

```bash
git clone https://github.com/26atharvsjadhav/Finance-Data-Processing-and-Access-Control-Backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env`:

```env
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-service-role-key        # use service role so RLS doesn't block queries
JWT_SECRET=your-strong-random-secret
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
```

> **Tip:** Use the **service role key** (not the anon key) so that the backend has full access to the tables without needing Supabase Row Level Security (RLS) policies. Never expose the service role key to the frontend.

### 3. Set up the database

Open your Supabase project → SQL Editor → paste the contents of `supabase_schema.sql` and run it. This creates:

- `users` table with role enum (`viewer`, `analyst`, `admin`)
- `financial_records` table with soft delete
- Indexes and `updated_at` triggers
- A default admin user: `admin@finance.com` / `Admin@123`

### 4. Run the server

```bash
uvicorn app.main:app --reload
```

API is available at `http://localhost:8000`  
Interactive docs: `http://localhost:8000/docs`

---

## API Reference

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Returns a JWT. Include it as `Authorization: Bearer <token>` on all other requests. |

### Users  _(admin only unless noted)_

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| POST | `/users/` | admin | Create a user |
| GET | `/users/` | admin | List all users (paginated) |
| GET | `/users/me` | any | Get your own profile |
| GET | `/users/{id}` | admin | Get user by ID |
| PATCH | `/users/{id}` | admin | Update name or role |
| PATCH | `/users/{id}/status` | admin | Activate / deactivate |
| DELETE | `/users/{id}` | admin | Delete user |

### Financial Records

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| POST | `/records/` | analyst, admin | Create a record |
| GET | `/records/` | all | List records (paginated + filtered) |
| GET | `/records/{id}` | all | Get single record |
| PATCH | `/records/{id}` | analyst, admin | Update a record |
| DELETE | `/records/{id}` | admin | Soft-delete a record |

**Query parameters for `GET /records/`:**

| Param | Type | Description |
|-------|------|-------------|
| `type` | `income` \| `expense` | Filter by type |
| `category` | string | Partial match on category |
| `date_from` | date (YYYY-MM-DD) | Start date filter |
| `date_to` | date (YYYY-MM-DD) | End date filter |
| `page` | int | Page number (default: 1) |
| `page_size` | int | Records per page (default: 20, max: 100) |

### Dashboard

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| GET | `/dashboard/summary` | all | Total income, expenses, net balance, record count |
| GET | `/dashboard/categories` | all | Per-category totals split by income/expense |
| GET | `/dashboard/trends?months=6` | analyst, admin | Monthly income/expense trends |
| GET | `/dashboard/recent?limit=10` | all | Most recent financial records |

---

## Access Control Matrix

| Action | viewer | analyst | admin |
|--------|:------:|:-------:|:-----:|
| Login | ✓ | ✓ | ✓ |
| View own profile | ✓ | ✓ | ✓ |
| Manage users | | | ✓ |
| View records | ✓ | ✓ | ✓ |
| Create/update records | | ✓ | ✓ |
| Delete records | | | ✓ |
| Dashboard summary | ✓ | ✓ | ✓ |
| Dashboard trends | | ✓ | ✓ |

Role enforcement is implemented as a **FastAPI dependency** (`require_roles()` in `app/dependencies/auth.py`) that is applied at the router level using `Depends()`. Unauthenticated requests receive `401`; insufficient role receives `403`.

---

## Assumptions and Design Decisions

1. **Custom JWT auth, not Supabase Auth.** Supabase Auth is built for end-user authentication; here we need full control over custom role claims embedded in the token, so JWTs are issued and verified by the application itself.

2. **Service role key for Supabase.** Because the backend controls access control entirely through its own RBAC logic, Supabase Row Level Security (RLS) is intentionally not used. The service role key bypasses RLS, keeping the backend as the single source of truth for permissions.

3. **Soft delete for financial records.** Deleting financial data permanently is risky in real systems. `is_deleted = true` preserves the audit trail while hiding records from normal queries.

4. **Analysts can create and update records, but not delete.** Deletion is a high-impact, hard-to-reverse action — restricting it to admins prevents accidental data loss.

5. **Amount stored as NUMERIC(15,2) in Postgres.** Avoids floating-point rounding errors common with financial data.

6. **Viewers cannot mutate any data.** A dashboard viewer role is read-only by design. They cannot even create records.

---

## Error Handling

| Scenario | HTTP Status |
|----------|------------|
| Missing / invalid JWT | 401 |
| Valid JWT but insufficient role | 403 |
| Resource not found | 404 |
| Duplicate email on user creation | 409 |
| Validation failure (bad request body) | 422 |
| No fields provided on update | 400 |
