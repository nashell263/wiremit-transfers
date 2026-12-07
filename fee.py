from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")
CENT = Decimal("0.01")


def calculate_fee(amount: Decimal) -> Decimal:
    fee = amount * FEE_RATE
    if fee < MIN_FEE:
        fee = MIN_FEE
    return fee.quantize(CENT, rounding=ROUND_HALF_UP)