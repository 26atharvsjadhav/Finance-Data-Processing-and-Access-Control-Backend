from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.routers import auth, users, transactions, dashboard

app = FastAPI(
    title="Finance Data Processing and Access Control API",
    description=(
        "Backend for a finance dashboard supporting role-based access control, "
        "financial record management, and summary analytics. "
        "Roles: **viewer** (read-only), **analyst** (read + create/update records), "
        "**admin** (full access including user management)."
    ),
    version="1.0.0",
)

# -------------------------------------------------------
# Routers
# -------------------------------------------------------

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(transactions.router)
app.include_router(dashboard.router)


# -------------------------------------------------------
# Global error handlers
# -------------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"field": " -> ".join(str(l) for l in e["loc"]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": "Validation error", "errors": errors})


# -------------------------------------------------------
# Health check
# -------------------------------------------------------

@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
