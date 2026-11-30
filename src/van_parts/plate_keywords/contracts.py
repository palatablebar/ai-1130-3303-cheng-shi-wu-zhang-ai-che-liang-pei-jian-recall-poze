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


POLICY = "铭牌路使用语料内加权词覆盖和型号断言，保存每项命中来源。"
STAGE = "plate_keywords"


class SpareCatalogRow(TypedDict):
    gap: StrictInt
    load: StrictInt
    model: StrictStr
    name: StrictStr
    reserved: StrictInt
    sku: StrictStr
    stock: StrictInt


class PlateKeywords(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    lift_constraints: dict[str, JsonValue]
    spare_catalog: list[SpareCatalogRow]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not row["sku"] or not row["name"].strip() for row in self.spare_catalog):
            raise ValueError("检索目录缺件号或名称")
        if not isinstance(self.lift_constraints.get("tokens"), list):
            raise ValueError("铭牌词须保留为数组")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> PlateKeywords:
    try:
        return PlateKeywords.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = PlateKeywords.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
