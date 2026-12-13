from decimal import Decimal

from app.exceptions import BadInput


def parse_amount(value):
    """Turn a rupee string such as "100.00" into whole paise. Anything else is a 400."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise BadInput("amount")
    try:
        paise = Decimal(str(value).strip()) * 100
    except ArithmeticError:
        raise BadInput("amount") from None
    if not paise.is_finite() or paise <= 0 or paise != paise.to_integral_value():
        raise BadInput("amount")
    return int(paise)


def format_paise(paise):
    return f"{paise // 100}.{paise % 100:02d}"
