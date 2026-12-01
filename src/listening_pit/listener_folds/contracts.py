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


POLICY = "按听众稳定分桶，听众跨书的历史不能同时进入训练和验证，待标样本单独留存。"
STAGE = "listener_folds"


class LabeledResumesRow(TypedDict):
    at: StrictInt
    book: StrictStr
    feature_event: StrictInt | None
    impression: StrictStr
    label: StrictInt | None
    label_at: StrictInt | None
    listener: StrictStr
    prior_seconds: StrictInt | None
    source_count: StrictInt


class ListenerFolds(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    labeled_resumes: list[LabeledResumesRow]
    split_salt: StrictStr

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if len(self.split_salt.encode("utf-8")) > 96:
            raise ValueError("听众分桶种子超出配置长度")
        if any(not row["listener"] for row in self.labeled_resumes):
            raise ValueError("缺听众编号时不可作分割")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ListenerFolds:
    try:
        return ListenerFolds.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ListenerFolds.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
