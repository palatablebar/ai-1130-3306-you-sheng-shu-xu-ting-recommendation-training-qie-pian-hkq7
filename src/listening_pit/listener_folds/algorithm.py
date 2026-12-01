from .contracts import ListenerFolds
from hashlib import blake2s


def calculate(request: ListenerFolds) -> dict:
    labeled_resumes = request.labeled_resumes
    split_salt = request.split_salt
    if not split_salt:
        raise ValueError("empty fold salt")
    folds = {"train": [], "validation": [], "pending": []}
    buckets = {}
    for row in sorted(labeled_resumes, key=lambda item: item["impression"]):
        if row["label"] not in (None, 0, 1):
            raise ValueError("invalid resume label")
        if row["label"] is None:
            folds["pending"].append(row)
            continue
        identity = row["listener"]
        encoded = (split_salt + "\0" + identity).encode()
        bucket = int.from_bytes(blake2s(encoded, digest_size=8).digest(), "big") % 100
        pockets = "validation" if bucket < 20 else "train"
        buckets[identity] = bucket
        folds[pockets].append(row)
    return {"listener_partitions": folds, "listener_buckets": dict(sorted(buckets.items()))}


def review(request: ListenerFolds, output: dict) -> dict:
    if not (
        sum(len(rows) for rows in output["listener_partitions"].values())
        == len(request.labeled_resumes)
    ):
        raise ValueError("listener_folds" + " 结果无法与业务输入对账")
    result = {
        "training_impressions": len(output["listener_partitions"]["train"]),
        "validation_impressions": len(output["listener_partitions"]["validation"]),
        "withheld_impressions": len(output["listener_partitions"]["pending"]),
    }
    return result
