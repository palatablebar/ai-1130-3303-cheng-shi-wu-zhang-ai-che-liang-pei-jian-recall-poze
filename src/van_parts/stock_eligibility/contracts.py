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


POLICY = "每个召回项对照仓库存量、安装孔距与限制载荷。多个拒绝原因同时留档。"
STAGE = "stock_eligibility"


class PlateHitsRow(TypedDict):
    exact: StrictBool
    score: float
    sku: StrictStr
    terms: list[JsonValue]


class ExchangeHitsRow(TypedDict):
    certificates: list[JsonValue]
    distance: StrictInt
    sku: StrictStr


class SpareCatalogRow(TypedDict):
    gap: StrictInt
    load: StrictInt
    model: StrictStr
    name: StrictStr
    reserved: StrictInt
    sku: StrictStr
    stock: StrictInt


class StockEligibility(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    plate_hits: list[PlateHitsRow]
    exchange_hits: list[ExchangeHitsRow]
    lift_constraints: dict[str, JsonValue]
    spare_catalog: list[SpareCatalogRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(row["stock"] < 0 or row["reserved"] < 0 for row in self.spare_catalog):
            raise ValueError("仓库库存和预留都不可为负")
        if self.lift_constraints["gap_min"] > self.lift_constraints["gap_max"]:
            raise ValueError("孔距区间无法比较")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> StockEligibility:
    try:
        return StockEligibility.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = StockEligibility.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
