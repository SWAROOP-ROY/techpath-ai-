from bson import ObjectId
from app.services.scoring import cosine, score_answers, top_matches


def test_score_answers_normalises_to_one():
    selected = ["I"] * 6 + ["R"] * 4 + ["A"] * 3 + ["C"] * 2
    profile = score_answers(selected)
    assert round(sum(profile.values()), 3) == 1.0
    assert profile["I"] == round(6 / 15, 4)
    assert profile["R"] == round(4 / 15, 4)
    assert profile["S"] == 0.0


def test_cosine_and_top_matches_ranking():
    profile = {"R": 0.1, "I": 0.7, "A": 0.0, "S": 0.0, "E": 0.1, "C": 0.1}
    paths = [
        {
            "_id": ObjectId(),
            "path_name": "Data Scientist",
            "category_name": "Data and AI",
            "riasec_tags": {"R": 0.1, "I": 0.7, "A": 0.0, "S": 0.0, "E": 0.1, "C": 0.1},
        },
        {
            "_id": ObjectId(),
            "path_name": "UI/UX Designer",
            "category_name": "Design",
            "riasec_tags": {"R": 0.0, "I": 0.1, "A": 0.8, "S": 0.1, "E": 0.0, "C": 0.0},
        },
    ]
    assert round(cosine(profile, paths[0]["riasec_tags"]), 4) == 1.0
    matches = top_matches(profile, paths, n=2)
    assert matches[0]["name"] == "Data Scientist"
    assert matches[0]["score"] == 100.0
    assert matches[1]["name"] == "UI/UX Designer"
