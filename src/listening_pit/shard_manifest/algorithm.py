from .contracts import ShardManifest
from hashlib import sha256
import json
from .dispatch import handoff


def calculate(request: ShardManifest) -> dict:
    listener_partitions = request.listener_partitions
    listener_buckets = request.listener_buckets
    required_mature = request.required_mature
    feature_version = request.feature_version
    if required_mature < 1 or not feature_version:
        raise ValueError("invalid shard policy")
    train = listener_partitions["train"]
    validation = listener_partitions["validation"]
    train_groups = {row["listener"] for row in train}
    validation_groups = {row["listener"] for row in validation}
    collision = sorted(train_groups & validation_groups)
    reason = []
    if collision:
        reason.append("LISTENER_OVERLAP")
    if len(train) + len(validation) < required_mature:
        reason.append("MATURITY_SHORTFALL")
    if any(row["label"] is None for row in train + validation):
        reason.append("CENSORED_LABEL_IN_EXPORT")
    manifest = {}
    for name, rows in sorted(listener_partitions.items()):
        material = json.dumps(
            [feature_version, rows], sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
        manifest[name] = {
            "rows": len(rows),
            "digest": sha256(material).hexdigest(),
            "positives": sum(row["label"] == 1 for row in rows),
        }
    outcome = {
        "decision": "HOLD_TRAINING_SHARD" if reason else "SEAL_TRAINING_SHARD",
        "manifest": manifest,
        "reasons": reason,
        "collision": collision,
        "version": feature_version,
        "listener_count": len(listener_buckets),
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: ShardManifest, output: dict) -> dict:
    if not (output["decision"] != "SEAL_TRAINING_SHARD" or not output["collision"]):
        raise ValueError("shard_manifest" + " 结果无法与业务输入对账")
    result = {
        "manifest_impressions": sum(part["rows"] for part in output["manifest"].values()),
        "account_conflicts": len(output["collision"]),
        "training_version": output["version"],
    }
    return result
