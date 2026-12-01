from .contracts import ShardManifest


def handoff(request: ShardManifest, outcome: dict) -> dict:
    """生成只允许满期资料进入训练作业的装载说明，待满期与验证文件分别签名。"""
    train_ready = outcome["decision"] == "SEAL_TRAINING_SHARD"
    training_files = {}
    wire = {
        "train": "resume_fit.jsonl",
        "validation": "resume_holdout.jsonl",
        "pending": "resume_unlabeled.jsonl",
    }
    for name, target in wire.items():
        info = outcome["manifest"][name]
        training_files[target] = {
            "row_count": info["rows"],
            "hash": info["digest"],
            "can_fit": name == "train" and train_ready and bool(info["rows"]),
            "use_for_validation": name == "validation" and train_ready and bool(info["rows"]),
        }
    return {
        "write_policy": "seal" if train_ready else "hold",
        "feature_signature": request.feature_version,
        "files": training_files,
        "blocked_listener_overlap": outcome["collision"],
        "deferred_label_count": outcome["manifest"]["pending"]["rows"],
    }
