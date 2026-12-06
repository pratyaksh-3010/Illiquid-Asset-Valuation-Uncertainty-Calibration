"""JSONL command line entry point."""
from __future__ import annotations

import argparse
import json
import sys
from .inference import infer
from .validation import InputError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Infer illiquid fixed-income prices from JSONL evaluation data")
    parser.add_argument("input", nargs="?", default="-", help="JSONL input path, or - for stdin")
    parser.add_argument("--config", help="JSON config with observation_sd_bps/model_error_bps/confidence_z")
    args = parser.parse_args(argv)
    try:
        config = json.load(open(args.config, encoding="utf-8")) if args.config else {}
        stream = sys.stdin if args.input == "-" else open(args.input, encoding="utf-8")
        with stream:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    result = infer(row["instrument"], row["curve"], config)
                    print(json.dumps(result, sort_keys=True, allow_nan=False))
                except (ValueError, KeyError, TypeError) as exc:
                    raise InputError(f"line {line_no}: {exc}") from exc
    except (OSError, json.JSONDecodeError, InputError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
