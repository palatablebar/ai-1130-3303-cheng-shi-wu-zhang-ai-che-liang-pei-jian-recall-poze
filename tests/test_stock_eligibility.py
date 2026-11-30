from copy import deepcopy

import pytest
from van_parts.stock_eligibility.service import execute, inspect, schema
from van_parts.stock_eligibility.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "plate_hits": [
        {"sku": "AX-18", "score": 3.540445, "terms": ["LIFT", "RM-40"], "exact": True},
        {"sku": "RM-00", "score": 1.540445, "terms": ["LIFT", "RM-40"], "exact": False},
        {"sku": "MX-23", "score": 0.6931472, "terms": ["LIFT"], "exact": False},
    ],
    "exchange_hits": [
        {"sku": "MX-22", "certificates": ["A22"], "distance": 1},
        {"sku": "MX-23", "certificates": ["A22", "A23"], "distance": 2},
    ],
    "lift_constraints": {
        "model": "RM-40",
        "tokens": ["LIFT", "RM-40"],
        "gap_min": 99,
        "gap_max": 105,
        "load_min": 300,
        "plate_model_present": True,
    },
    "spare_catalog": [
        {
            "sku": "AX-18",
            "name": "RM-40 lift kit",
            "model": "RM-40",
            "gap": 102,
            "load": 350,
            "stock": 1,
            "reserved": 0,
        },
        {
            "sku": "MX-22",
            "name": "Eco aluminum ramp",
            "model": "MX-22",
            "gap": 103,
            "load": 400,
            "stock": 4,
            "reserved": 1,
        },
        {
            "sku": "RM-00",
            "name": "RM-40 lift 2022",
            "model": "RM-00",
            "gap": 102,
            "load": 280,
            "stock": 8,
            "reserved": 0,
        },
        {
            "sku": "MX-23",
            "name": "Eco heavy lift",
            "model": "MX-23",
            "gap": 110,
            "load": 450,
            "stock": 3,
            "reserved": 0,
        },
    ],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_stock_eligibility_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "available_spares") == {"AX-18": 1, "MX-22": 3}
    assert value_at(payload, "sku_rejections.RM-00") == ["LOW_LOAD_LIMIT"]


def test_stock_recall_cannot_override_load_limit(inputs):
    amendment = {"lift_constraints": {"gap_min": 90, "gap_max": 115, "load_min": 500}}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "available_spares") == {}
    assert value_at(payload, "sku_rejections.RM-00") == ["LOW_LOAD_LIMIT"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "stock_eligibility"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["plate_hits"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "plate_hits"
    assert "plate_hits" in schema()["required"]


def test_stage_observations_are_present_and_stable(inputs):
    stage_record = inspect(inputs)
    assert stage_record["observations"]
    assert stage_record["observations"] == inspect(inputs)["observations"]


def test_stage_never_mutates_the_request(inputs):
    pristine = deepcopy(inputs)
    first = execute(inputs)
    second = execute(inputs)
    assert inputs == pristine
    assert first == second
    assert first is not second
