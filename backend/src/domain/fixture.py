"""Generate source floor plans for cooperative, pair and bench-group classes."""
import numpy as np


CENTERS = ((4, 121, 3.8, 0.27), (8, 243, 9.1, 0.60), (14, 380, 16.2, 0.83))
SPREADS = ((0.35, 4.0, 0.30, 0.018), (0.70, 9.0, 0.60, 0.032), (1.25, 15.0, 1.3, 0.051))
ACTIVITY = ("paper-weaving", "embroidery", "small-printmaking", "collage")


def sample_rows():
    rng = np.random.default_rng(47313)
    rows = []
    for i in range(180):
        layout = int(rng.choice(3, p=(0.42, 0.35, 0.23)))
        values = rng.normal(CENTERS[layout], SPREADS[layout])
        if i % 34 == 17:
            values = rng.normal((11, 160, 25.0, 0.12), (0.9, 6.0, 0.5, 0.03))
        seats, span, travel, ratio = values
        rows.append({
            "id": f"xt-plan-{i + 1:03d}", "room": f"XT-{i % 6 + 1}",
            "activity": ACTIVITY[(i // 6 + i) % len(ACTIVITY)],
            "seats_per_group": int(round(seats)), "table_span_cm": round(float(span), 3),
            "materials_walk_m": round(float(travel), 3), "supply_edge_ratio": round(float(ratio), 4),
        })
    return rows
