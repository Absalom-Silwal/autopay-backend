import calendar
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Union
from app.common.enums import PlanFrequency


def calculate_next_payment_date(
    current_date: datetime,
    frequency: PlanFrequency,
    interval: int = 1
) -> datetime:
    """Calculates the next due payment date based on frequency and interval."""
    if current_date.tzinfo is None:
        current_date = current_date.replace(tzinfo=timezone.utc)

    if frequency == PlanFrequency.WEEKLY:
        return current_date + timedelta(weeks=1 * interval)
    elif frequency == PlanFrequency.FORTNIGHTLY:
        return current_date + timedelta(weeks=2 * interval)
    elif frequency == PlanFrequency.MONTHLY:
        return _add_months(current_date, 1 * interval)
    elif frequency == PlanFrequency.QUARTERLY:
        return _add_months(current_date, 3 * interval)
    elif frequency == PlanFrequency.YEARLY:
        return _add_months(current_date, 12 * interval)
    else:
        raise ValueError(f"Unsupported plan frequency: {frequency}")


def _add_months(source_date: datetime, months: int) -> datetime:
    month = source_date.month - 1 + months
    year = source_date.year + month // 12
    month = month % 12 + 1
    day = min(source_date.day, calendar.monthrange(year, month)[1])
    return source_date.replace(year=year, month=month, day=day)


def decimal_to_cents(amount: Union[Decimal, float]) -> int:
    """Converts dollar amount decimal to integer cents (e.g. 19.99 -> 1999)."""
    return int(Decimal(str(amount)) * 100)


def cents_to_decimal(cents: int) -> Decimal:
    """Converts integer cents to Decimal dollar amount (e.g. 1999 -> 19.99)."""
    return (Decimal(cents) / Decimal(100)).quantize(Decimal("0.01"))
