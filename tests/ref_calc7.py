# MCS4-Twin - reference model for CALC7: 12-digit floating point, 8-digit display
# Version: P1V1R14 | Magic: MCS4TWIN-P1V1R14-20261207 | ID: P=MCS4TWIN O=SECON-TC U=<login at runtime>
# (C) 2026 Thomas Walloschke, secon trust consult
#
# Computes with Python's Decimal: every result rounded half up to 12 significant
# digits, display by the firmware's rules (8 digits, floating point, no trailing
# zeros, more than 8 integer digits = Error).
from decimal import ROUND_HALF_UP, Decimal, localcontext


def r12(v):
    with localcontext() as c:
        c.prec = 12
        c.rounding = ROUND_HALF_UP
        return +v


def show(v):
    """Display text like Calc7Board.value(): '-12.5', '0.3333333', 'Error'."""
    if v == 0:
        return "0."
    neg = v < 0
    a = abs(v)
    while True:
        ip = int(a)
        ndig = len(str(ip)) if ip > 0 else 0
        if ndig > 8:
            return "Error"
        f = 8 - max(ndig, 1)
        q = a.quantize(Decimal(1).scaleb(-f), rounding=ROUND_HALF_UP)
        ip2 = int(q)
        if (len(str(ip2)) if ip2 > 0 else 0) != ndig:
            a = q
            continue
        break
    s = format(q, "f")
    if "." in s:
        s = s.rstrip("0")
    else:
        s += "."
    if q == 0:
        return "0."
    return ("-" if neg else "") + s


def calc(a, op, b):
    a, b = Decimal(a), Decimal(b)
    if op == "+":
        return r12(a + b)
    if op == "-":
        return r12(a - b)
    if op == "*":
        return r12(a * b)
    if b == 0:
        return None
    with localcontext() as c:
        c.prec = 30
        q = a / b
    return r12(q)


def result_text(v):
    if v is None:
        return "Error"
    t = show(v)
    return t
