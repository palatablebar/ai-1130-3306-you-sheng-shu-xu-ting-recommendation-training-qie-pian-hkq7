from .contracts import PlayheadHistory
from collections import defaultdict


def calculate(request: PlayheadHistory) -> dict:
    exposure_rows = request.exposure_rows
    playheads = request.playheads
    history = defaultdict(list)
    for row in playheads:
        if type(row["seconds"]) is not int or row["seconds"] < 0 or row["known"] < row["event"]:
            raise ValueError("invalid playhead event")
        history[(row["listener"], row["book"])].append(row)
    features = []
    for exposure in exposure_rows:
        identity = (exposure["listener"], exposure["book"])
        eligible = [
            event
            for event in history[identity]
            if event["event"] < exposure["at"] and event["known"] <= exposure["at"]
        ]
        latest = max(
            eligible, key=lambda row: (row["event"], row["known"], row["seconds"]), default=None
        )
        features.append(
            {
                "impression": exposure["id"],
                "listener": exposure["listener"],
                "book": exposure["book"],
                "at": exposure["at"],
                "prior_seconds": latest["seconds"] if latest else None,
                "feature_event": latest["event"] if latest else None,
                "source_count": len(eligible),
            }
        )
    return {"resume_features": features}


def review(request: PlayheadHistory, output: dict) -> dict:
    if not (
        all(
            row["feature_event"] is None or row["feature_event"] < row["at"]
            for row in output["resume_features"]
        )
    ):
        raise ValueError("playhead_history" + " 结果无法与业务输入对账")
    result = {
        "found_playheads": sum(
            row["prior_seconds"] is not None for row in output["resume_features"]
        ),
        "maximum_resume_seconds": max(
            (
                row["prior_seconds"]
                for row in output["resume_features"]
                if row["prior_seconds"] is not None
            ),
            default=None,
        ),
        "listener_book_pairs": len(
            {(row["listener"], row["book"]) for row in request.exposure_rows}
        ),
    }
    return result
