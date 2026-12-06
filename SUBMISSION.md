# Problem Number & Title: Illiquid Asset Valuation & Uncertainty Calibration

Candidate Name: Pratyaksh Gupta
Institution & Roll Identifier: Vellore Institute of technology,Chennai 23BCE1969
GitHub Repository Link: https://github.com/pratyaksh-3010/Illiquid-Asset-Valuation-Uncertainty-Calibration
Target Commit Hash: [To be filled with submitted commit SHA]

## 1. Problem Definition

Estimate a fixed-income instrument's fair value when it is not actively traded, while reporting uncertainty that reflects sparse and imperfect comparable observations. The result should generalize to instruments with different coupons, maturities, ratings, sectors, and market curves.

## 2. Solution Approach with usecase

1. Supply an instrument, a zero curve, prior spread belief, and any comparable spread observations as JSONL.
2. The engine grades each comparable by sector match, rating distance, maturity distance, and trade recency.
3. It combines prior and observation precisions to infer spread and uncertainty, then prices scheduled cash flows and emits a confidence interval.

Gaussian conjugacy is transparent, fast, and works without a large training set. The explicit relevance function is inspectable and configurable; the limitation is that its decay scales need empirical calibration to the market and asset class.

## 3. User Interface Design

The interface is a JSONL command line: one input record produces one JSON result line. It is suitable for batch evaluators and pipelines; malformed data fail with a line-numbered diagnostic and nonzero exit status.

## 4. System Architecture & Technical Approach

For prior spread \(s\sim N(\mu_0,\sigma_0^2)\), comparable spread \(y_i\) with relevance \(w_i\in(0,1]\), and observation scale \(\tau\), posterior precision is \(P=\sigma_0^{-2}+\sum_i w_i\tau^{-2}\), mean is \(P^{-1}(\mu_0\sigma_0^{-2}+\sum_i w_i y_i\tau^{-2})\), and conditional variance is \(P^{-1}+\sigma_m^2\), where \(\sigma_m\) is a model-error floor. Each cash flow \(C_t\) is discounted as \(C_t/(1+r(t)+s)^{t}\); zero rates are linearly interpolated and endpoint-flat-extrapolated. Price quantiles are computed by repricing at spread quantiles, not by a linear duration approximation. Pure Python modules separate validation, inference, pricing, and CLI behavior; standard-library-only runtime avoids dependency drift.

## 5. Invariants, Concurrency & Edge Conditions

The code rejects non-finite values, invalid tenor sets, unsupported coupon frequencies, and nonpositive discount bases. Cash flows conserve principal and include prorated final stubs. Price must decrease with spread for valid positive cash flows. Tests cover curve interpolation, stub schedules, monotonicity, invalid discount denominators, posterior shrinkage, relevance ranking, interval bounds, repeated evidence, and non-finite observations. Each JSONL record is independent; no shared mutable state or concurrency is required.

## 6. Empirical Benchmarks & Performance Metrics

No market history or labeled valuation outcomes were supplied, so calibration curves, coverage, and accuracy claims are not asserted. The included sample is synthetic. On Windows 10 build 26300, Intel 64-bit Family 6 Model 154, CPython 3.11.9, 10,000 in-process inferences of the sample had p50 184.6 μs, p95 225.9 μs, p99 284.5 μs, and mean throughput 5,199 valuations/s. This excludes JSON I/O and is a microbenchmark, not a portfolio benchmark. The digest-pinned Python 3.12.8 container built in about 36 seconds including its initial base-image pull and ran the sample successfully. Defaults: annual-effective decimal zero rates, 35 bp observation SD, 15 bp model-error SD, and 1.96 normal quantile. Runtime is linear in comparable count plus cash-flow count per instrument.

## 7. Trade-Off Analysis & Scalability Limits

Readable exact cash-flow discounting and explicit weighting are preferred to a trained opaque model. At 10× data volume, JSON parsing and Python per-comparable weighting are the likely bottlenecks; a streaming native/vectorized batch kernel and cached curve interpolation are the remediation. The current CLI streams records and keeps no portfolio-sized in-memory state. Model quality remains limited by comparable quality and calibration.

## 8. AI Assistance Audit Log

OpenAI Codex (GPT-6) was used to draft and implement the package and tests. The initial comparable weighting implementation required a maturity field even though the documented input contract made it optional. Review against the contract exposed the mismatch; missing comparable maturity now defaults to target maturity, with a regression test. No external code-generation tools or external AI-generated code were used.
