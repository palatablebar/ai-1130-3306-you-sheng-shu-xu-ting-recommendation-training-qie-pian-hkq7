from .contracts import ResumeOutcomes
from collections import defaultdict
from bisect import bisect_left


def calculate(request: ResumeOutcomes) -> dict:
    resume_features = request.resume_features
    resumes = request.resumes
    window = request.window
    as_of = request.as_of
    if window <= 0:
        raise ValueError("invalid label window")
    series = defaultdict(set)
    for event in resumes:
        if type(event["at"]) is not int:
            raise ValueError("untyped resume minute")
        if event["at"] <= as_of:
            series[(event["listener"], event["book"])].add(event["at"])
    points = {key: sorted(values) for key, values in series.items()}
    labeled = []
    for row in resume_features:
        mature = row["at"] + window <= as_of
        timeline = points.get((row["listener"], row["book"]), [])
        candidate = bisect_left(timeline, row["at"])
        associated = timeline[candidate] if candidate < len(timeline) else None
        positive = associated is not None and associated < row["at"] + window
        labeled.append(
            {
                **row,
                "label": int(positive) if mature else None,
                "label_at": associated if mature and positive else None,
            }
        )
    return {"labeled_resumes": labeled}


def review(request: ResumeOutcomes, output: dict) -> dict:
    if not (len(output["labeled_resumes"]) == len(request.resume_features)):
        raise ValueError("resume_outcomes" + " 结果无法与业务输入对账")
    result = {
        "confirmed_resumes": sum(row["label"] == 1 for row in output["labeled_resumes"]),
        "matured_non_resumes": sum(row["label"] == 0 for row in output["labeled_resumes"]),
        "censored_resumes": sum(row["label"] is None for row in output["labeled_resumes"]),
    }
    return result
