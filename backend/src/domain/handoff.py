"""Allocate walk-through slots across rooms before revisiting any one room."""
from collections import Counter


def plan(records, capacity):
    reviews = sorted(
        (row for row in records if row["review"]),
        key=lambda row: (-row["support_ratio"], -row["materials_walk_m"], row["id"]),
    )
    anchors = sorted(
        (row for row in records if row["is_reference"]),
        key=lambda row: (row["seats_per_group"], row["id"]),
    )
    rooms = Counter()
    used = set()
    selected = []
    for candidates, task in ((reviews, "remeasure_room_layout"), (anchors, "place_reference_group")):
        while candidates and len(selected) < capacity:
            i = min(range(len(candidates)), key=lambda index: rooms[candidates[index]["room"]])
            row = candidates.pop(i)
            if row["id"] in used:
                continue
            rooms[row["room"]] += 1
            used.add(row["id"])
            selected.append({
                "id": row["id"], "room": row["room"], "activity": row["activity"],
                "comparison_family": row["comparison_family"], "reference_layout_id": row["reference_layout_id"],
                "seats_per_group": row["seats_per_group"], "task": task,
            })
    return {
        "items": selected, "capacity_unit": "table_layout_walkthroughs",
        "rooms_covered": len(rooms), "layouts_waiting_for_remeasure": len(reviews),
        "reference_layouts_waiting": len(anchors),
    }
