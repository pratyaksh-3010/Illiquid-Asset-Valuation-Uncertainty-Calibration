import math
import unittest

from src.inference import infer
from src.pricing import cashflows, price_bond, zero_rate
from src.validation import InputError


CURVE = [{"tenor_years": 1, "rate": 0.03}, {"tenor_years": 5, "rate": 0.04}]
BASE = {"instrument_id": "T1", "face": 100, "coupon_rate": 0.05,
        "maturity_years": 3, "frequency": 2, "sector": "industrials", "rating": "BBB",
        "prior_spread_bps": 150, "prior_sd_bps": 100, "comparables": []}


class PricingInvariants(unittest.TestCase):
    def test_curve_interpolation_and_endpoint_extrapolation(self):
        self.assertAlmostEqual(zero_rate(CURVE, 3), 0.035)
        self.assertAlmostEqual(zero_rate(CURVE, 0.5), 0.03)
        self.assertAlmostEqual(zero_rate(CURVE, 7), 0.04)

    def test_regular_and_stub_cashflows_conserve_principal(self):
        flows = cashflows(100, 0.06, 1.1, 2)
        self.assertEqual([t for t, _ in flows], [0.5, 1.0, 1.1])
        self.assertAlmostEqual(sum(a for _, a in flows), 106.6)

    def test_price_decreases_with_spread(self):
        low = price_bond(BASE, CURVE, 50)
        high = price_bond(BASE, CURVE, 300)
        self.assertGreater(low, high)

    def test_rejects_invalid_discount_denominator(self):
        with self.assertRaises(InputError):
            price_bond(BASE, [{"tenor_years": 1, "rate": -0.9}], -2000)


class InferenceInvariants(unittest.TestCase):
    def test_no_comps_returns_prior_and_positive_uncertainty(self):
        result = infer(BASE, CURVE)
        self.assertAlmostEqual(result["inferred_spread_bps"], 150)
        self.assertGreater(result["spread_sd_bps"], 0)
        self.assertLess(result["price_interval"][0], result["price"])
        self.assertLess(result["price"], result["price_interval"][1])

    def test_relevant_observation_moves_posterior_more_than_remote(self):
        near = {"spread_bps": 400, "sector": "industrials", "rating": "BBB",
                "maturity_years": 3, "trade_age_days": 0}
        far = {**near, "sector": "utilities", "rating": "B", "maturity_years": 18,
               "trade_age_days": 500}
        near_result = infer({**BASE, "comparables": [near]}, CURVE)
        far_result = infer({**BASE, "comparables": [far]}, CURVE)
        self.assertGreater(near_result["inferred_spread_bps"], far_result["inferred_spread_bps"])

    def test_duplicate_comps_reduce_conditional_uncertainty(self):
        comp = {"spread_bps": 180, "sector": "industrials", "rating": "BBB",
                "maturity_years": 3, "trade_age_days": 2}
        one = infer({**BASE, "comparables": [comp]}, CURVE)
        many = infer({**BASE, "comparables": [comp] * 20}, CURVE)
        self.assertLess(many["spread_sd_bps"], one["spread_sd_bps"])

    def test_nonfinite_input_rejected(self):
        with self.assertRaises(InputError):
            infer({**BASE, "comparables": [{"spread_bps": math.inf}]}, CURVE)

    def test_comparable_optional_features_use_target_defaults(self):
        result = infer({**BASE, "comparables": [{"spread_bps": 200}]}, CURVE)
        self.assertEqual(result["comparables_used"], 1)
        self.assertGreater(result["effective_comparable_weight"], 0)


if __name__ == "__main__":
    unittest.main()
