from copy import deepcopy

import pytest
from listening_pit.playhead_history.service import execute, inspect, schema
from listening_pit.playhead_history.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "exposure_rows": [
        {"at": 20, "book": "A-80", "id": "I-01", "listener": "lan"},
        {"at": 25, "book": "A-80", "id": "I-02", "listener": "lin"},
        {"at": 45, "book": "M-19", "id": "I-03", "listener": "lan"},
    ],
    "playheads": [
        {"listener": "lan", "book": "A-80", "event": 12, "known": 13, "seconds": 70},
        {"listener": "lan", "book": "A-80", "event": 19, "known": 22, "seconds": 140},
        {"listener": "lin", "book": "A-80", "event": 24, "known": 24, "seconds": 90},
    ],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_playhead_history_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "resume_features.0.prior_seconds") == 70
    assert value_at(payload, "resume_features.1.prior_seconds") == 90
    assert value_at(payload, "resume_features.2.prior_seconds") == None


def test_previous_play_with_late_delivery_does_not_leak_into_the_feature(inputs):
    amendment = {
        "playheads": [{"listener": "lan", "book": "A-80", "event": 10, "known": 21, "seconds": 10}]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "resume_features.0.prior_seconds") == None
    assert value_at(payload, "resume_features.0.source_count") == 0


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "playhead_history"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["exposure_rows"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "exposure_rows"
    assert "exposure_rows" in schema()["required"]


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
