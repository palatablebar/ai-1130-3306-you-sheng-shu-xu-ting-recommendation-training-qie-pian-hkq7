from types import MappingProxyType

from .chapter_impressions import service as chapter_impressions
from .playhead_history import service as playhead_history
from .resume_outcomes import service as resume_outcomes
from .listener_folds import service as listener_folds
from .shard_manifest import service as shard_manifest
from .documents import read_scenario
from .receipt import seal


STAGES = MappingProxyType(
    {
        "chapter_impressions": chapter_impressions,
        "playhead_history": playhead_history,
        "resume_outcomes": resume_outcomes,
        "listener_folds": listener_folds,
        "shard_manifest": shard_manifest,
    }
)
CASE_FIELDS = frozenset(
    [
        "as_of",
        "feature_version",
        "impressions",
        "playheads",
        "required_mature",
        "resumes",
        "split_salt",
        "window",
    ]
)


class WorkflowError(ValueError):
    def __init__(self, code: str, stage: str | None = None, fields: list | None = None):
        self.code = code
        self.stage = stage
        self.fields = fields or []
        super().__init__(code)

    def as_dict(self) -> dict:
        return {"code": self.code, "stage": self.stage, "fields": self.fields}


def known_fields() -> list[str]:
    return sorted(CASE_FIELDS)


def check_envelope(values: dict) -> None:
    issues = [
        {"field": field, "kind": "missing" if field in CASE_FIELDS else "unexpected"}
        for field in sorted(CASE_FIELDS ^ values.keys())
    ]
    if issues:
        raise WorkflowError("INVALID_DOCUMENT", fields=issues)


def run(values: dict, *, stop_at: str | None = None) -> dict:
    check_envelope(values)
    if stop_at is not None and stop_at not in STAGES:
        raise WorkflowError("UNKNOWN_STAGE", stop_at)
    current, trail = dict(values), []
    for stage in STAGES:
        step = probe(stage, current)
        trail.append(step)
        current.update(step["data"])
        if stage == stop_at:
            break
    return seal(values, trail, trail[-1]["data"], completed=stage == "shard_manifest")


def probe(name: str, values: dict | None) -> dict:
    module = STAGES.get(name)
    if module is None:
        raise WorkflowError("UNKNOWN_STAGE", name)
    if values is None:
        base = read_scenario("regular")
        for upstream in tuple(STAGES)[: tuple(STAGES).index(name)]:
            base.update(STAGES[upstream].execute(base))
        values = base
    try:
        return module.inspect(values)
    except ValueError as error:
        raise WorkflowError("STAGE_INPUT_REJECTED", name, getattr(error, "fields", [])) from error
