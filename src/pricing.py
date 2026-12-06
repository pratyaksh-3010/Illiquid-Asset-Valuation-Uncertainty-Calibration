"""Deterministic fixed-rate bond cash-flow valuation."""
from __future__ import annotations

from .validation import InputError, number


def zero_rate(curve: list[dict], tenor: float) -> float:
    """Linearly interpolate annual effective zero rates; flat-extrapolate endpoints."""
    points = sorted((number(p["tenor_years"], "curve tenor", minimum=0.0),
                     number(p["rate"], "curve rate")) for p in curve)
    if not points:
        raise InputError("curve must contain at least one point")
    if any(t <= 0 for t, _ in points) or len({t for t, _ in points}) != len(points):
        raise InputError("curve tenors must be positive and unique")
    if tenor <= points[0][0]:
        return points[0][1]
    if tenor >= points[-1][0]:
        return points[-1][1]
    for (t0, r0), (t1, r1) in zip(points, points[1:]):
        if t0 <= tenor <= t1:
            return r0 + (r1 - r0) * (tenor - t0) / (t1 - t0)
    raise AssertionError("interpolation segment not found")


def cashflows(face: float, coupon_rate: float, maturity: float, frequency: int) -> list[tuple[float, float]]:
    """Build regular coupon cash flows and a prorated final stub when needed."""
    if frequency not in (1, 2, 4, 12):
        raise InputError("frequency must be one of 1, 2, 4, 12")
    if maturity <= 0 or face <= 0 or coupon_rate < 0:
        raise InputError("face and maturity must be positive; coupon_rate must be nonnegative")
    step = 1.0 / frequency
    result: list[tuple[float, float]] = []
    t = step
    while t < maturity - 1e-10:
        result.append((t, face * coupon_rate * step))
        t += step
    stub = maturity - (t - step)
    final_coupon = face * coupon_rate * stub
    result.append((maturity, face + final_coupon))
    return result


def price_bond(instrument: dict, curve: list[dict], spread_bps: float) -> float:
    face = number(instrument.get("face", 100.0), "face", minimum=0.0)
    coupon = number(instrument["coupon_rate"], "coupon_rate", minimum=0.0)
    maturity = number(instrument["maturity_years"], "maturity_years", minimum=0.0)
    freq_val = number(instrument.get("frequency", 2), "frequency", minimum=1.0)
    if not freq_val.is_integer():
        raise InputError("frequency must be an integer")
    result = 0.0
    for t, amount in cashflows(face, coupon, maturity, int(freq_val)):
        base = zero_rate(curve, t)
        denominator = 1.0 + base + spread_bps / 10_000.0
        if denominator <= 0:
            raise InputError("discount rate plus one must be positive at every cash flow")
        result += amount / denominator**t
    return result


def modified_duration(instrument: dict, curve: list[dict], spread_bps: float) -> float:
    """Finite-difference price sensitivity, expressed in years."""
    bump = 1.0  # one basis point
    p0 = price_bond(instrument, curve, spread_bps)
    p_up = price_bond(instrument, curve, spread_bps + bump)
    return max(0.0, -(p_up - p0) / p0 * 10_000.0 / bump)
