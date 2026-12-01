from copy import deepcopy

import pytest
from listening_pit.chapter_impressions.service import execute, inspect, schema
from listening_pit.chapter_impressions.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "impressions": [
        {"id": "I-01", "listener": "lan", "book": "A-80", "at": 20},
        {"id": "I-02", "listener": "lin", "book": "A-80", "at": 25},
        {"id": "I-03", "listener": "lan", "book": "M-19", "at": 45},
    ],
    "as_of": 48,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_chapter_impressions_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "exposure_rows.1.id") == "I-02"
    assert value_at(payload, "excluded_impressions") == 0


def test_exposures_after_the_snapshot_are_masked(inputs):
    amendment = {"as_of": 25}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "excluded_impressions") == 1
    assert value_at(payload, "exposure_rows.1.id") == "I-02"


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "chapter_impressions"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["impressions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "impressions"
    assert "impressions" in schema()["required"]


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
