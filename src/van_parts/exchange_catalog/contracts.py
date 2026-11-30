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


POLICY = "在有效认证图上做有界最短路径召回，证书链只保留可追溯的最小路径。"
STAGE = "exchange_catalog"


EdgesRow = TypedDict(
    "EdgesRow",
    {
        "certificate": StrictStr,
        "from": StrictStr,
        "to": StrictStr,
    },
)


class SpareCatalogRow(TypedDict):
    gap: StrictInt
    load: StrictInt
    model: StrictStr
    name: StrictStr
    reserved: StrictInt
    sku: StrictStr
    stock: StrictInt


class ExchangeCatalog(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    edges: list[EdgesRow]
    blocked_certificates: list[StrictStr]
    lift_constraints: dict[str, JsonValue]
    spare_catalog: list[SpareCatalogRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not row["from"] or not row["to"] for row in self.edges):
            raise ValueError("互认链须包含两个部件型号")
        if len(self.edges) > 50_000:
            raise ValueError("请按车型拆分证书目录")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> ExchangeCatalog:
    try:
        return ExchangeCatalog.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = ExchangeCatalog.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
