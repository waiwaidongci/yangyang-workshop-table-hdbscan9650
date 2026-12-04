"""Learn table layout families of different densities and assess unseen plans."""
import numpy as np
from scipy.spatial.distance import cdist
from sklearn.cluster import HDBSCAN
from sklearn.preprocessing import RobustScaler

from src.domain.numeric import matrix, number


FIELDS = ("seats_per_group", "table_span_cm", "materials_walk_m", "supply_edge_ratio")
SEED = 43719
REFERENCE_LIMIT = 360
NEIGHBORS = 5


def evaluate(rows, params):
    measurements = matrix(rows, FIELDS)
    ordered = np.array(sorted(range(len(rows)), key=lambda i: rows[i]["id"]))
    order = np.random.default_rng(SEED).permutation(ordered)
    holdout = order[::5]
    reference = np.delete(order, np.s_[::5])[:REFERENCE_LIMIT]
    if (len(reference) < 2 * params.min_family_size
            or len(np.unique(measurements[reference], axis=0)) < params.min_family_size):
        raise ValueError("Collect more diverse layouts before fitting the requested family size.")
    scaled = RobustScaler().fit(measurements[reference]).transform(measurements)
    model = HDBSCAN(
        min_cluster_size=params.min_family_size, min_samples=NEIGHBORS, cluster_selection_method="eom",
    ).fit(scaled[reference])
    groups = [
        reference[model.labels_ == label]
        for label in sorted(set(model.labels_)) if label >= 0
    ]
    groups.sort(key=lambda group: (
        np.median(measurements[group, 0]), np.median(measurements[group, 1]), rows[group[0]]["id"],
    ))
    if len(groups) < 2:
        raise ValueError("Fewer than two stable table layout families were recovered.")
    names = [f"T{i + 1}" for i in range(len(groups))]
    metadata, ratios = [], []
    for label, members in zip(names, groups):
        distances = cdist(scaled, scaled[members])
        linked = distances[members].copy()
        np.fill_diagonal(linked, np.inf)
        local_distances = np.partition(linked, NEIGHBORS - 1, axis=1)[:, NEIGHBORS - 1]
        radius = max(0.105, float(np.quantile(local_distances, 0.90) * 1.35))
        ratios.append(distances.min(axis=1) / radius)
        representative = int(members[distances[members].sum(axis=1).argmin()])
        metadata.append({
            "layout_family": label, "fit_members": len(members), "support_radius": number(radius),
            "example_id": rows[representative]["id"],
            "typical_group_seats": number(np.median(measurements[members, 0])),
        })
    ratios = np.column_stack(ratios)
    nearest = ratios.argmin(axis=1)
    support = ratios.min(axis=1)
    records = []
    for i, row in enumerate(rows):
        family = metadata[nearest[i]]
        in_family = support[i] <= 1.0
        records.append({
            "id": row["id"], "room": row["room"], "activity": row["activity"],
            "layout_family": family["layout_family"] if in_family else "standalone",
            "comparison_family": family["layout_family"], "reference_layout_id": family["example_id"],
            "is_reference": row["id"] == family["example_id"], "support_ratio": number(support[i]),
            "seats_per_group": row["seats_per_group"], "materials_walk_m": row["materials_walk_m"],
            "review": not in_family,
        })
    return {
        "metrics": {
            "holdout_layout_support": number(np.mean(support[holdout] <= 1.0)),
            "reference_noise_share": number(np.mean(model.labels_ < 0)),
            "stable_families": len(groups),
        },
        "diagnostics": {
            "fit_rows": len(reference), "holdout_rows": len(holdout), "seed": SEED, "family_minimum": params.min_family_size,
            "reference_membership_mean": number(model.probabilities_[model.labels_ >= 0].mean()),
            "families": metadata,
        },
        "records": records,
    }
