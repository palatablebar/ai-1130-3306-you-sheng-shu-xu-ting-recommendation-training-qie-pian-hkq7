from copy import deepcopy

import pytest
from listening_pit.shard_manifest.service import execute, inspect, schema
from listening_pit.shard_manifest.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "listener_partitions": {
        "train": [
            {
                "at": 20,
                "book": "A-80",
                "feature_event": 12,
                "impression": "I-01",
                "label": 1,
                "label_at": 22,
                "listener": "lan",
                "prior_seconds": 70,
                "source_count": 1,
            }
        ],
        "validation": [
            {
                "at": 25,
                "book": "A-80",
                "feature_event": 24,
                "impression": "I-02",
                "label": 0,
                "label_at": None,
                "listener": "lin",
                "prior_seconds": 90,
                "source_count": 1,
            }
        ],
        "pending": [
            {
                "at": 45,
                "book": "M-19",
                "feature_event": None,
                "impression": "I-03",
                "label": None,
                "label_at": None,
                "listener": "lan",
                "prior_seconds": None,
                "source_count": 0,
            }
        ],
    },
    "listener_buckets": {"lan": 75, "lin": 1},
    "required_mature": 2,
    "feature_version": "resume-v5",
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_shard_manifest_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "SEAL_TRAINING_SHARD"
    assert value_at(payload, "manifest.pending.rows") == 1
    assert value_at(payload, "listener_count") == 2


def test_feature_contract_change_is_visible_in_the_manifest(inputs):
    amendment = {"feature_version": "resume-v6"}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "version") == "resume-v6"
    assert value_at(payload, "decision") == "SEAL_TRAINING_SHARD"


def test_missing_maturity_cannot_export_training_shard(inputs):
    amendment = {"required_mature": 3}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "HOLD_TRAINING_SHARD"
    assert value_at(payload, "reasons") == ["MATURITY_SHORTFALL"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "shard_manifest"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["listener_partitions"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "listener_partitions"
    assert "listener_partitions" in schema()["required"]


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
