from copy import deepcopy

import pytest
from van_parts.lift_request.service import execute, inspect, schema
from van_parts.lift_request.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "plate": "ＲＭ-40 lift",
    "base_model": "RM-40",
    "requested_gap": 102,
    "minimum_load": 300,
    "radius": 3,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_lift_request_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "lift_constraints.model") == "RM-40"
    assert value_at(payload, "lift_constraints.tokens") == ["LIFT", "RM-40"]


def test_unlike_plate_punctuation_does_not_split_the_model(inputs):
    amendment = {"plate": "ＲＭ－４０／Lift"}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "lift_constraints.tokens") == ["LIFT", "RM-40"]
    assert value_at(payload, "lift_constraints.plate_model_present") == True


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "lift_request"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["plate"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "plate"
    assert "plate" in schema()["required"]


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
