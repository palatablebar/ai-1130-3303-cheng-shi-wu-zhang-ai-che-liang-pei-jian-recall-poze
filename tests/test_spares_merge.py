from copy import deepcopy

import pytest
from van_parts.spares_merge.service import execute, inspect, schema
from van_parts.spares_merge.contracts import StageInputError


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
    "available_spares": {"AX-18": 1, "MX-22": 3},
    "sku_rejections": {"MX-23": ["WRONG_HOLE_SPACING"], "RM-00": ["LOW_LOAD_LIMIT"]},
    "limit": 3,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_spares_merge_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "SEND_REPLENISHMENT"
    assert value_at(payload, "spares.0.sku") == "MX-22"
    assert value_at(payload, "spares.1.sku") == "AX-18"


def test_rescaling_keyword_scores_does_not_change_rrf(inputs):
    amendment = {"plate_hits": [{"sku": "AX-18", "score": 1000}, {"sku": "MX-22", "score": 2}]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "spares.0.sku") == "MX-22"
    assert value_at(payload, "spares.0.channels") == [
        {"lane": "plate", "rank": 2},
        {"lane": "certificate", "rank": 1},
    ]


def test_all_ineligible_candidates_have_explicit_escalation(inputs):
    amendment = {"available_spares": {}}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "ESCALATE_NO_COMPATIBLE_PART"
    assert value_at(payload, "spares") == []


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "spares_merge"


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
