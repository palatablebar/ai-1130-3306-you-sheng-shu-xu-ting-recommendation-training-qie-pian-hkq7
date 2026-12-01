from .contracts import ChapterImpressions


def calculate(request: ChapterImpressions) -> dict:
    impressions = request.impressions
    as_of = request.as_of
    indexed = {}
    excluded = 0
    for row in impressions:
        if not row["id"] or not row["listener"] or not row["book"] or type(row["at"]) is not int:
            raise ValueError("invalid chapter impression")
        if row["at"] > as_of:
            excluded += 1
            continue
        stable = indexed.setdefault(row["id"], row)
        if stable != row:
            raise ValueError("conflicting impression")
    ordered = sorted(indexed.values(), key=lambda row: (row["at"], row["id"]))
    return {
        "exposure_rows": ordered,
        "excluded_impressions": excluded,
        "duplicate_impressions": len(impressions) - excluded - len(ordered),
    }


def review(request: ChapterImpressions, output: dict) -> dict:
    if not (
        len(request.impressions)
        == len(output["exposure_rows"])
        + output["excluded_impressions"]
        + output["duplicate_impressions"]
    ):
        raise ValueError("chapter_impressions" + " 结果无法与业务输入对账")
    result = {
        "raw_resume_impressions": len(request.impressions),
        "hidden_resume_impressions": output["excluded_impressions"],
        "impression_replays": output["duplicate_impressions"],
    }
    books = {}
    for logged in output["exposure_rows"]:
        title = logged["book"]
        books.setdefault(title, set()).add(logged["listener"])
    result["listeners_per_book"] = {book: len(people) for book, people in sorted(books.items())}
    result["occupied_book_count"] = len(books)
    return result
