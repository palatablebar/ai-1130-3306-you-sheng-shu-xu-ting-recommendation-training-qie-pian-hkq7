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


POLICY = "按首次曝光标识构建可见日志，明确记录重复、未来与冲突样本。"
STAGE = "chapter_impressions"


class ImpressionsRow(TypedDict):
    at: StrictInt
    book: StrictStr
    id: StrictStr
    listener: StrictStr


class ChapterImpressions(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    impressions: list[ImpressionsRow]
    as_of: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.as_of < 0:
            raise ValueError("听众快照时点应为非负")
        if len(self.impressions) > 100_000:
            raise ValueError("请求超出训练分片曝光限额")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ChapterImpressions:
    try:
        return ChapterImpressions.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ChapterImpressions.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
