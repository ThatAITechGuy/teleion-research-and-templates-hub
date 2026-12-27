"""Synthetic store pairs. Python 3.10+, no data download, no external packages."""
import csv
from fractions import Fraction
from pathlib import Path

BASE = (6, 15, 15, 15, 15)


def stores(stock, increment):
    if stock < 1 or increment < 0:
        raise ValueError("Use positive opening units and nonnegative demand changes")
    for pair, base in enumerate(BASE, 1):
        for arm in ("control", "offer"):
            demand = base + (increment if arm == "offer" else 0)
            sales = min(demand, stock)
            yield dict(pair=pair, arm=arm, stock=stock, demand=demand, sales=sales,
                       remaining=stock-sales)


def measure(rows, drop_empty=False):
    totals = {arm: [] for arm in ("control", "offer")}
    for row in rows:
        if drop_empty and row["remaining"] == 0:
            continue
        totals[row["arm"]].append(row["sales"])
    control, offer = totals["control"], totals["offer"]
    difference = None
    if control and offer:
        difference = Fraction(sum(offer), len(offer)) - Fraction(sum(control), len(control))
    return len(control), len(offer), difference


def evaluate(stock, increment):
    rows = list(stores(stock, increment))
    nc, nt, full = measure(rows)
    kc, kt, filtered = measure(rows, drop_empty=True)
    return dict(stock=stock, increment=increment, control=nc, offer=nt,
                change=float(full), filtered_control=kc, filtered_offer=kt,
                filtered_change=float(filtered) if filtered is not None else None)


def verify():
    assert measure(stores(16, 4)) == (5, 5, Fraction(8, 5))
    assert measure(stores(16, 4), True) == (5, 1, Fraction(-16, 5))
    assert measure(stores(30, 4)) == (5, 5, 4)
    assert measure(stores(30, 4), True) == (5, 5, 4)
    assert measure(stores(10, 4), True) == (1, 0, None)
    for delta in range(13):
        previous = 0
        for cap in range(1, 31):
            control, offer, estimate = measure(stores(cap, delta))
            assert (control, offer) == (5, 5)
            # Count extra units that fit in the control store's remaining capacity.
            expected = Fraction(sum(min(delta, max(0, cap-b)) for b in BASE), len(BASE))
            assert previous <= estimate == expected <= delta
            if cap >= max(BASE) + delta:
                assert estimate == delta
            previous = estimate


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    verify()
    root = Path(__file__).parent
    rows = [r for cap in (16, 30) for r in stores(cap, 4)]
    write_csv(root / "pairs.csv", rows)
    checks = [evaluate(s, d) for d in range(13) for s in range(1, 31)]
    write_csv(root / "sensitivity.csv", checks)
    defined = [r for r in checks if r["filtered_change"] is not None]
    flips = [r for r in defined if r["filtered_change"] < 0 < r["change"]]
    print(len(checks), "settings,", len(defined), "with both groups after filtering,",
          len(flips), "sign reversals")
    for cap in (16, 30):
        print(evaluate(cap, 4))


if __name__ == "__main__":
    main()
