from copy import deepcopy

import pytest
from listening_pit.resume_outcomes.service import execute, inspect, schema
from listening_pit.resume_outcomes.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "resume_features": [
        {
            "impression": "I-01",
            "listener": "lan",
            "book": "A-80",
            "at": 20,
            "prior_seconds": 70,
            "feature_event": 12,
            "source_count": 1,
        },
        {
            "impression": "I-02",
            "listener": "lin",
            "book": "A-80",
            "at": 25,
            "prior_seconds": 90,
            "feature_event": 24,
            "source_count": 1,
        },
        {
            "impression": "I-03",
            "listener": "lan",
            "book": "M-19",
            "at": 45,
            "prior_seconds": None,
            "feature_event": None,
            "source_count": 0,
        },
    ],
    "resumes": [
        {"listener": "lan", "book": "A-80", "at": 22},
        {"listener": "lin", "book": "A-80", "at": 35},
    ],
    "window": 8,
    "as_of": 48,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_resume_outcomes_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "labeled_resumes.0.label") == 1
    assert value_at(payload, "labeled_resumes.1.label") == 0
    assert value_at(payload, "labeled_resumes.2.label") == None


def test_mature_window_excludes_the_last_instant_and_reports_pending(inputs):
    amendment = {"as_of": 30, "resumes": [{"listener": "lan", "book": "A-80", "at": 28}]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "labeled_resumes.0.label") == 0
    assert value_at(payload, "labeled_resumes.1.label") == None


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "resume_outcomes"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["resume_features"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "resume_features"
    assert "resume_features" in schema()["required"]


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
