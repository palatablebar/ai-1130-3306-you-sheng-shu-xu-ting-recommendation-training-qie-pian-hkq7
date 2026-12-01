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


POLICY = "检查满期样本数和两个分片听众交集，配置版本被纳入各分片散列。"
STAGE = "shard_manifest"


class ShardManifest(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    listener_partitions: dict[str, JsonValue]
    listener_buckets: dict[str, JsonValue]
    required_mature: StrictInt
    feature_version: StrictStr

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if set(self.listener_partitions) != {"train", "validation", "pending"}:
            raise ValueError("训练分片须区分待标签与已标签")
        if any(not 0 <= bucket < 100 for bucket in self.listener_buckets.values()):
            raise ValueError("从监听日志派生的折叠桶超出区间")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ShardManifest:
    try:
        return ShardManifest.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ShardManifest.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
