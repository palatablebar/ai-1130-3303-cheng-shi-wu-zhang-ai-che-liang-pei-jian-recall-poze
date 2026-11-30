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


POLICY = "将铭牌做兼容归一，保留型号连字符，同时生成检索词和尺寸范围。"
STAGE = "lift_request"


class LiftRequest(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    plate: StrictStr
    base_model: StrictStr
    requested_gap: StrictInt
    minimum_load: StrictInt
    radius: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.requested_gap > 10_000 or self.radius > self.requested_gap:
            raise ValueError("安装孔距或偏差超出档案尺寸范围")
        if len(self.plate) > 160:
            raise ValueError("铭牌原话超长")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> LiftRequest:
    try:
        return LiftRequest.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = LiftRequest.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
