from copy import deepcopy

import pytest
from listening_pit.listener_folds.service import execute, inspect, schema
from listening_pit.listener_folds.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "labeled_resumes": [
        {
            "at": 20,
            "book": "A-80",
            "feature_event": 12,
            "impression": "I-01",
            "listener": "lan",
            "prior_seconds": 70,
            "source_count": 1,
            "label": 1,
            "label_at": 22,
        },
        {
            "at": 25,
            "book": "A-80",
            "feature_event": 24,
            "impression": "I-02",
            "listener": "lin",
            "prior_seconds": 90,
            "source_count": 1,
            "label": 0,
            "label_at": None,
        },
        {
            "at": 45,
            "book": "M-19",
            "feature_event": None,
            "impression": "I-03",
            "listener": "lan",
            "prior_seconds": None,
            "source_count": 0,
            "label": None,
            "label_at": None,
        },
    ],
    "split_salt": "training-2026w48",
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_listener_folds_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "listener_partitions.pending.0.impression") == "I-03"


def test_no_known_listeners_never_creates_a_fabricated_train_split(inputs):
    amendment = {"labeled_resumes": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "listener_partitions") == {
        "train": [],
        "validation": [],
        "pending": [],
    }
    assert value_at(payload, "listener_buckets") == {}


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "listener_folds"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["labeled_resumes"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "labeled_resumes"
    assert "labeled_resumes" in schema()["required"]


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
