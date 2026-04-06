from datetime import date, timedelta
from decimal import Decimal

from app.database import get_client


def _sum_by_type(records: list[dict], t: str) -> Decimal:
    return sum(Decimal(r["amount"]) for r in records if r["type"] == t)


def get_summary() -> dict:
    """Returns total income, expenses, net balance, and record count."""
    db = get_client()
    result = db.table("financial_records").select("amount, type").eq("is_deleted", False).execute()
    rows = result.data

    total_income = _sum_by_type(rows, "income")
    total_expenses = _sum_by_type(rows, "expense")

    return {
        "total_income": float(total_income),
        "total_expenses": float(total_expenses),
        "net_balance": float(total_income - total_expenses),
        "total_records": len(rows),
    }


def get_category_breakdown() -> list[dict]:
    """Returns per-category totals split by income/expense."""
    db = get_client()
    result = (
        db.table("financial_records")
        .select("category, type, amount")
        .eq("is_deleted", False)
        .execute()
    )

    breakdown: dict[tuple, Decimal] = {}
    for row in result.data:
        key = (row["category"], row["type"])
        breakdown[key] = breakdown.get(key, Decimal(0)) + Decimal(row["amount"])

    return [
        {"category": cat, "type": t, "total": float(total)}
        for (cat, t), total in sorted(breakdown.items(), key=lambda x: -x[1])
    ]


def get_monthly_trends(months: int = 6) -> list[dict]:
    """Returns monthly income and expense totals for the last N months."""
    db = get_client()
    start_date = (date.today().replace(day=1) - timedelta(days=30 * (months - 1))).replace(day=1)

    result = (
        db.table("financial_records")
        .select("date, type, amount")
        .eq("is_deleted", False)
        .gte("date", start_date.isoformat())
        .execute()
    )

    monthly: dict[str, dict[str, Decimal]] = {}
    for row in result.data:
        month = row["date"][:7]  # "YYYY-MM"
        if month not in monthly:
            monthly[month] = {"income": Decimal(0), "expense": Decimal(0)}
        monthly[month][row["type"]] += Decimal(row["amount"])

    return [
        {
            "month": month,
            "income": float(vals["income"]),
            "expenses": float(vals["expense"]),
            "net": float(vals["income"] - vals["expense"]),
        }
        for month, vals in sorted(monthly.items())
    ]


def get_recent_activity(limit: int = 10) -> list[dict]:
    """Returns the N most recently created financial records."""
    db = get_client()
    result = (
        db.table("financial_records")
        .select("id, amount, type, category, date, notes, created_at")
        .eq("is_deleted", False)
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return result.data
