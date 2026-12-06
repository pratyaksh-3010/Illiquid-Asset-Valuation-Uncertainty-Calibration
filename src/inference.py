"""Similarity-weighted Gaussian posterior for an illiquid instrument spread."""
from __future__ import annotations

import math
from .pricing import modified_duration, price_bond
from .validation import InputError, number


def _rating_distance(a: str, b: str) -> int:
    # Coarse, ordered rating ladder; unknown labels incur a conservative mismatch.
    ladder = ["AAA", "AA+", "AA", "AA-", "A+", "A", "A-", "BBB+", "BBB", "BBB-",
              "BB+", "BB", "BB-", "B+", "B", "B-", "CCC", "CC", "C", "D"]
    aa, bb = a.upper(), b.upper()
    if aa not in ladder or bb not in ladder:
        return 3 if aa != bb else 0
    return abs(ladder.index(aa) - ladder.index(bb))


def comparable_weight(target: dict, comp: dict) -> float:
    """Positive deterministic relevance weight in (0, 1], with explicit decay scales."""
    sector_factor = 1.0 if str(comp.get("sector", "")).casefold() == str(target.get("sector", "")).casefold() else 0.25
    rating_delta = _rating_distance(str(target.get("rating", "")), str(comp.get("rating", "")))
    rating_factor = math.exp(-0.5 * (rating_delta / 2.0) ** 2)
    tm = number(target["maturity_years"], "maturity_years", minimum=0.0)
    cm = number(comp.get("maturity_years", tm), "comparable maturity_years", minimum=0.0)
    maturity_factor = math.exp(-0.5 * ((tm - cm) / 5.0) ** 2)
    age = number(comp.get("trade_age_days", 0), "trade_age_days", minimum=0.0)
    recency_factor = math.exp(-age / 180.0)
    return sector_factor * rating_factor * maturity_factor * recency_factor


def infer(instrument: dict, curve: list[dict], config: dict | None = None) -> dict:
    config = config or {}
    prior_mean = number(instrument.get("prior_spread_bps", 150.0), "prior_spread_bps")
    prior_sd = number(instrument.get("prior_sd_bps", 150.0), "prior_sd_bps", minimum=1e-9)
    observation_sd = number(config.get("observation_sd_bps", 35.0), "observation_sd_bps", minimum=1e-9)
    model_sd = number(config.get("model_error_bps", 15.0), "model_error_bps", minimum=0.0)
    z = number(config.get("confidence_z", 1.96), "confidence_z", minimum=0.0)
    comps = instrument.get("comparables", [])
    if not isinstance(comps, list):
        raise InputError("comparables must be a list")
    precision = 1.0 / prior_sd**2
    numerator = prior_mean * precision
    accepted = []
    for index, comp in enumerate(comps):
        if not isinstance(comp, dict) or "spread_bps" not in comp:
            raise InputError(f"comparable {index} must be an object with spread_bps")
        spread = number(comp["spread_bps"], f"comparable {index} spread_bps")
        weight = comparable_weight(instrument, comp)
        obs_precision = weight / observation_sd**2
        precision += obs_precision
        numerator += spread * obs_precision
        accepted.append({"spread_bps": spread, "weight": weight})
    posterior_mean = numerator / precision
    posterior_sd = math.sqrt(1.0 / precision + model_sd**2)
    low_spread = posterior_mean - z * posterior_sd
    high_spread = posterior_mean + z * posterior_sd
    point_price = price_bond(instrument, curve, posterior_mean)
    price_a = price_bond(instrument, curve, low_spread)
    price_b = price_bond(instrument, curve, high_spread)
    duration = modified_duration(instrument, curve, posterior_mean)
    return {
        "instrument_id": instrument.get("instrument_id"),
        "price_per_100_face": point_price / number(instrument.get("face", 100.0), "face", minimum=1e-12) * 100.0,
        "price": point_price,
        "inferred_spread_bps": posterior_mean,
        "spread_sd_bps": posterior_sd,
        "confidence_level": _normal_level(z),
        "price_interval": [min(price_a, price_b), max(price_a, price_b)],
        "spread_interval_bps": [low_spread, high_spread],
        "modified_duration_years": duration,
        "comparables_used": len(comps),
        "effective_comparable_weight": sum(c["weight"] for c in accepted),
        "uncertainty_method": "Gaussian prior + similarity-weighted Gaussian trade likelihood; model_error_bps added in quadrature",
    }


def _normal_level(z: float) -> float:
    return math.erf(z / math.sqrt(2.0))
