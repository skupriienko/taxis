#!/usr/bin/env python3
"""Edge cases and BWM benchmark for taxis."""
from __future__ import annotations

import time

import taxis


def main() -> None:
    role = taxis.get_role("scout-researcher")
    t0 = time.perf_counter()
    for _ in range(50):
        res = taxis.solve_role_bwm(role)
        assert "best_axis" in res  # noqa: S101
    dt_ms = (time.perf_counter() - t0) * 1000.0
    print(f"50 BWM solves completed in {dt_ms:.2f} ms")


if __name__ == "__main__":
    main()
