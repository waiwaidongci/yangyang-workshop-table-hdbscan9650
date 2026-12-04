"""Input contract for 社区共办手作课组桌摆位核对."""
from pydantic import BaseModel, ConfigDict, Field


SLUG = 'yangyang-workshop-table-hdbscan'
TITLE = '社区共办手作课组桌摆位核对'
METHOD = 'HDBSCAN 层次密度聚类'
TEAM = '小棠社区文化站四人活动布置组，为共办手作课在六间教室拼组桌'
WORKFLOW = '不同合作社按人数交桌数、组桌尺寸和材料往返距离。平均布局会掩盖常见小桌阵和较分散的大桌阵，活动前又得逐间对照纸图。'
DOWNSTREAM = '把常用摆位家族与需现场复尺的布局交给布置组，按带尺走查额度跨教室排程。'
RESOURCE = 'community-workshop-table-layouts'
SAMPLE_FILE = 'xiaotang-shared-workshop-T21.csv'
MIN_ROWS = 35


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False, strict=True)
    id: str = Field(min_length=1, max_length=48, pattern=r"^[A-Za-z0-9._-]+$")
    room: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    activity: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    seats_per_group: int = Field(ge=2, le=20)
    table_span_cm: float = Field(ge=40, le=600)
    materials_walk_m: float = Field(ge=0, le=50)
    supply_edge_ratio: float = Field(ge=0, le=1)


class Parameters(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, strict=True)
    min_family_size: int = Field(13, ge=8, le=24)


def normalize(rows):
    identifiers = {row["id"] for row in rows}
    if len(identifiers) != len(rows):
        raise ValueError("Observation IDs must be unique within a batch.")
    return rows


RULE = {"metric": 'holdout_layout_support', "operator": '>=', "threshold": 0.68,
        "success_action": 'release_table_layout_walkthroughs', "fallback_action": 'collect_more_table_layout_examples'}


def handoff(result):
    value = result["metrics"][RULE["metric"]]
    eligible = value >= RULE["threshold"]
    return {
        **RULE, "observed": value, "eligible": eligible,
        "action": RULE["success_action"] if eligible else RULE["fallback_action"],
        "review_ids": [row["id"] for row in result["records"] if row["review"]],
    }
