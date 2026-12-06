# Illiquid Fixed-Income Valuation

This repository implements a deterministic inference engine for fixed-rate bonds with sparse trading evidence. It returns a fair-value point estimate, an inferred credit spread, a conditional spread posterior, a price interval, and rate sensitivity.

## Architecture and execution flow

`src/cli.py` reads one evaluation object per JSONL line. `src/inference.py` combines a configurable Gaussian spread prior and weighted comparable-trade observations. `src/pricing.py` builds coupon/principal cash flows and discounts each amount on an interpolated annual-effective zero curve plus the inferred spread. `src/validation.py` rejects malformed or non-finite inputs. Each input produces one JSON result line; malformed input exits with status 2.

The posterior uses prior mean and standard deviation from each instrument. Comparable relevance is the product of transparent sector, rating-notch, maturity-distance, and trade-age decay factors. Each observation has configured standard deviation; relevance scales its precision. A residual model-error floor is added in quadrature to posterior spread variance. The price interval is calculated by repricing at the two spread quantiles, preserving the nonlinear price/spread mapping.

## Run

Requires Python 3.12.8; the runtime uses only the standard library.

```sh
docker build -t illiquid-bond . && docker run --rm illiquid-bond
```

The pinned container builds and evaluates the bundled sample end-to-end. Since the implementation has no external dependencies or compile step, the direct local equivalent is `python -m src.cli data/sample.jsonl`. Run the invariant suite with `python -m unittest discover -s tests -v`.

## Input contract

Each JSONL record has `instrument` and `curve`. The instrument requires `coupon_rate` and `maturity_years`; optional fields are `instrument_id`, `face` (default 100), `frequency` (default 2; supported values 1, 2, 4, 12), `sector`, `rating`, `prior_spread_bps` (150 default), `prior_sd_bps` (150 default), and `comparables`. Each comparable requires `spread_bps` and can supply `sector`, `rating`, `maturity_years`, and `trade_age_days`. Curve entries require positive unique `tenor_years` and annual-effective `rate` as a decimal. The curve is linearly interpolated and flat-extrapolated at endpoints.

Config JSON can override `observation_sd_bps` (35 default), `model_error_bps` (15 default), and `confidence_z` (1.96 default). Outputs use the same currency/unit as face value.

## Model scope

The interval is conditional on the Gaussian prior, relevance function, comparable spreads, and configured error scales. This baseline does not infer spreads directly from observed bond prices, handle embedded options, accrued interest, default/recovery cash flows, liquidity regimes, FX, or stochastic curves. Production use requires market-data controls and empirical calibration/coverage monitoring. No empirical backtest is claimed; sample figures are demonstration outputs only.
