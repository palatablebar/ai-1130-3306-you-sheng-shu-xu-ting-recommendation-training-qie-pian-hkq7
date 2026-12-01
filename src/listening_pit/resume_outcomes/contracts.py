from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "用已截止的窗口回填续听标签，未满期显式标空，禁止把尾部误当负样本。"
STAGE = "resume_outcomes"


class ResumeFeaturesRow(TypedDict):
    at: StrictInt
    book: StrictStr
    feature_event: StrictInt | None
    impression: StrictStr
    listener: StrictStr
    prior_seconds: StrictInt | None
    source_count: StrictInt


class ResumesRow(TypedDict):
    at: StrictInt
    book: StrictStr
    listener: StrictStr


class ResumeOutcomes(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    resume_features: list[ResumeFeaturesRow]
    resumes: list[ResumesRow]
    window: StrictInt
    as_of: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(event["at"] < 0 for event in self.resumes):
            raise ValueError("续听标签时刻早于账本起点")
        if self.window > 43_200:
            raise ValueError("续听归因最长30天")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ResumeOutcomes:
    try:
        return ResumeOutcomes.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ResumeOutcomes.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
