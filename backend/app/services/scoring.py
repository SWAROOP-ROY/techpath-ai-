import math

TYPES = ["R", "I", "A", "S", "E", "C"]

TYPE_LABELS = {
    "R": "Realistic",
    "I": "Investigative",
    "A": "Artistic",
    "S": "Social",
    "E": "Enterprising",
    "C": "Conventional",
}


def score_answers(selected: list[str]) -> dict[str, float]:
    """Compute normalised RIASEC profile vector from a list of selected RIASEC codes."""
    counts = {t: 0 for t in TYPES}
    for code in selected:
        if code in counts:
            counts[code] += 1
    total = sum(counts.values()) or 1
    return {t: round(counts[t] / total, 4) for t in TYPES}


def cosine(a: dict, b: dict) -> float:
    """Compute cosine similarity between two RIASEC weight dictionaries."""
    dot = sum(a.get(t, 0) * b.get(t, 0) for t in TYPES)
    na = math.sqrt(sum(a.get(t, 0) ** 2 for t in TYPES))
    nb = math.sqrt(sum(b.get(t, 0) ** 2 for t in TYPES))
    return dot / (na * nb) if na and nb else 0.0


def build_match_reason(profile: dict, path: dict) -> str:
    """Generate a concise human-readable reason explaining the career match."""
    tags = path.get("riasec_tags", {})
    shared = sorted(
        TYPES,
        key=lambda t: profile.get(t, 0) * tags.get(t, 0),
        reverse=True,
    )
    top_two = [TYPE_LABELS[t] for t in shared[:2] if profile.get(t, 0) > 0]
    if not top_two:
        return f"Matches general IT interest alignment for {path['path_name']}."
    return f"Strong alignment with your {' and '.join(top_two)} interests."


def top_matches(profile: dict, paths: list[dict], n: int = 3) -> list[dict]:
    """Rank career paths by cosine similarity against the student's RIASEC profile."""
    ranked = [
        {
            "path_id": str(p["_id"]),
            "name": p["path_name"],
            "category_name": p.get("category_name", ""),
            "score": round(100 * cosine(profile, p.get("riasec_tags", {})), 1),
            "reason": build_match_reason(profile, p),
        }
        for p in paths
    ]
    return sorted(ranked, key=lambda r: r["score"], reverse=True)[:n]
