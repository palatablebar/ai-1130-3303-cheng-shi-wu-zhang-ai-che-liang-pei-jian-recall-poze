from copy import deepcopy

import pytest
from van_parts.exchange_catalog.service import execute, inspect, schema
from van_parts.exchange_catalog.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "edges": [
        {"from": "RM-40", "to": "MX-22", "certificate": "A22"},
        {"from": "MX-22", "to": "MX-23", "certificate": "A23"},
        {"from": "MX-23", "to": "RM-40", "certificate": "OLD"},
    ],
    "blocked_certificates": ["OLD"],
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


def test_exchange_catalog_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "exchange_hits.0.certificates") == ["A22"]
    assert value_at(payload, "exchange_hits.1.distance") == 2


def test_certification_cycle_does_not_revisit_base_part(inputs):
    amendment = {"blocked_certificates": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "exchange_hits.1.certificates") == ["A22", "A23"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "exchange_catalog"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["edges"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "edges"
    assert "edges" in schema()["required"]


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
