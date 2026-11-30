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


POLICY = "按过滤后的原始各路排名做倒数融合，重复实体每路只计一次。"
STAGE = "spares_merge"


class PlateHitsRow(TypedDict):
    exact: NotRequired[StrictBool]
    score: float
    sku: StrictStr
    terms: NotRequired[list[JsonValue]]


class ExchangeHitsRow(TypedDict):
    certificates: list[JsonValue]
    distance: StrictInt
    sku: StrictStr


class SparesMerge(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    plate_hits: list[PlateHitsRow]
    exchange_hits: list[ExchangeHitsRow]
    available_spares: dict[str, JsonValue]
    sku_rejections: dict[str, JsonValue]
    limit: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(type(value) is not int or value <= 0 for value in self.available_spares.values()):
            raise ValueError("可用于补件的库量必须是正整数")
        if set(self.available_spares) & self.sku_rejections.keys():
            raise ValueError("同件不能同时通过和阻断")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SparesMerge:
    try:
        return SparesMerge.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SparesMerge.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
