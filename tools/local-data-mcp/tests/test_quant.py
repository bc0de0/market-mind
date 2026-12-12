"""Unit tests for quant.py, with no database.

Run: bash run.sh test-quant
"""

from __future__ import annotations

import math
import sys
from datetime import date, timedelta

sys.path.insert(0, "/app")
import quant

fails: list[str] = []
TOL = 1e-9  # exact-arithmetic comparisons
VOL_TOL = 0.002  # sample vol of the alternating series vs the closed form
ADVERSE_LOAD = 4.0  # -3 and -1 adverse flags inside the 90-day window
ADVERSE_COUNT = 2.0  # the two in-window adverse flags
SCORE_MAX = 100.0  # top of the 0 to 100 risk score
WEIGHT_TOTAL = 100  # policy weights add to 100


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        fails.append(name)


def bars(closes: list[float], vol: float = 1000.0) -> list[tuple[date, float, float]]:
    """Build daily (date, close, volume) bars from 2020-01-01 for the given closes."""
    d0 = date(2020, 1, 1)
    return [(d0 + timedelta(days=i), c, vol) for i, c in enumerate(closes)]


flat = quant.metrics(bars([100.0] * 300))
check(
    "flat series has zero vol, drawdown, tail",
    flat["vol60"] == 0 and flat["drawdown_now"] == 0 and flat["cvar95_1d"] == 0,
)
check("flat series scores 0 with no events", quant.score(flat, 0.0)["score"] == 0.0)
check("too few bars returns None", quant.metrics(bars([100.0] * 60)) is None)

# a 50% fall at the end: drawdown 0.5, worst day -0.5
crash = quant.metrics(bars([100.0] * 299 + [50.0]))
check(
    "drawdown after a 50% fall",
    abs(crash["drawdown_now"] - 0.5) < TOL and abs(crash["worst_1d"] + 0.5) < TOL,
)
check(
    "max drawdown >= current drawdown", crash["max_drawdown_252"] >= crash["drawdown_now"] - 1e-12
)
check("one gap-down day counted", crash["gap_down_days_60"] == 1)

# alternating +1% / -1% closes: known daily vol ~ 0.01 -> annualised ~ 0.1587
alt = [100.0]
for i in range(1, 300):
    alt.append(alt[-1] * (1.01 if i % 2 else 0.99))
a = quant.metrics(bars(alt))
check(
    "annualised vol of +/-1% alternation",
    abs(a["vol60"] - 0.01 * math.sqrt(252)) < VOL_TOL,
    str(a["vol60"]),
)
check("var95 is a loss (positive)", a["var95_1d"] > 0 and a["cvar95_1d"] >= a["var95_1d"] - 1e-9)

# determinism
check("same input gives identical output", quant.metrics(bars(alt)) == quant.metrics(bars(alt)))

# events: window edges and severity weights
t = date(2026, 6, 30)
fl = [
    (t - timedelta(days=5), -3),
    (t - timedelta(days=89), -1),
    (t - timedelta(days=91), -3),
    (t - timedelta(days=2), 1),
]
e = quant.event_load(fl, t)
check(
    "event window includes day 89, excludes day 91",
    e["adverse"] == ADVERSE_LOAD and e["adverse_count"] == ADVERSE_COUNT,
    str(e),
)
check("favourable events counted separately", e["favourable"] == 1.0)
check(
    "a flag knowable after as_of is ignored",
    quant.event_load([(t + timedelta(days=1), -3)], t)["adverse"] == 0.0,
)

# score caps and band
worst = {"vol60": 5.0, "drawdown_now": 0.9, "cvar95_1d": 0.5, "momentum_60": -0.9}
s = quant.score(worst, 100.0)
check("score is capped at 100", s["score"] == SCORE_MAX and s["band"] == "high")
p = quant.score(worst, None)
check(
    "price-only score also reaches 100 and drops events",
    p["score"] == SCORE_MAX and "events" not in p["components"],
)
check("weights add to 100", sum(quant.POLICY["weights"].values()) == WEIGHT_TOTAL)

print("\nall passed" if not fails else f"\n{len(fails)} failed")
sys.exit(1 if fails else 0)
