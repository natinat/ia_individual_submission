# SUFFICIENCY SCORING
def calculate_coverage(
    subquestions: list[str],
    publication_mappings: dict[str, list[str]],
) -> float:

    if not subquestions:
        return 0.0

    covered = sum(
        1
        for sq in subquestions
        if publication_mappings.get(sq)
    )

    return round(
        covered / len(subquestions) * 100,
        2
    )