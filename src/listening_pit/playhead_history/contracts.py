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


POLICY = "按听众与作品回查播放快照，播放发生在曝光前且接收时间未晚于曝光。"
STAGE = "playhead_history"


class ExposureRowsRow(TypedDict):
    at: StrictInt
    book: StrictStr
    id: StrictStr
    listener: StrictStr


class PlayheadsRow(TypedDict):
    book: StrictStr
    event: StrictInt
    known: StrictInt
    listener: StrictStr
    seconds: StrictInt


class PlayheadHistory(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    exposure_rows: list[ExposureRowsRow]
    playheads: list[PlayheadsRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(row["at"] < 0 for row in self.exposure_rows):
            raise ValueError("封存曝光时间不得早于账本起点")
        if any(row["known"] < 0 for row in self.playheads):
            raise ValueError("播放头接收时间不能为负")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> PlayheadHistory:
    try:
        return PlayheadHistory.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = PlayheadHistory.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
