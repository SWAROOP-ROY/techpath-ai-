from bson import ObjectId
from ..db import db


async def build_roadmap(path_id: str, user: dict) -> dict:
    """Build a personalised milestone roadmap for a student and career path."""
    oid = ObjectId(path_id)
    path = await db.career_paths.find_one({"_id": oid})
    if not path:
        return {"path": None, "milestones": [], "progress_pct": 0}

    rows = await db.roadmaps.find({"path_id": oid}).sort("sequence_no", 1).to_list(50)
    known = {s.lower() for s in user.get("known_skills", [])}
    completed_ids = set(user.get("completed_milestones", {}).get(path_id, []))

    plan: list[dict] = []
    if str(user.get("class_std", "")).strip().startswith("12"):
        fid = "foundation-12th"
        plan.append(
            {
                "milestone_id": fid,
                "title": "Foundations: programming basics and logic",
                "duration": "4 weeks",
                "missing": [],
                "prerequisites": [],
                "done": fid in completed_ids,
                "is_foundation": True,
            }
        )

    for m in rows:
        mid = str(m["_id"])
        prereqs = m.get("prerequisites", [])
        missing = [s for s in prereqs if s.lower() not in known]
        plan.append(
            {
                "milestone_id": mid,
                "title": m["milestone_title"],
                "duration": m["duration"],
                "prerequisites": prereqs,
                "missing": missing,
                "done": mid in completed_ids,
                "is_foundation": False,
            }
        )

    total = len(plan)
    done_count = sum(1 for item in plan if item["done"])
    progress_pct = round((done_count / total) * 100) if total else 0

    skills = await db.skills.find({"path_id": oid}).to_list(50)
    resources = await db.resources.find({"path_id": oid}).to_list(50)
    exams = await db.exams_colleges.find({"path_id": oid}).to_list(50)

    return {
        "path": {
            "path_id": str(path["_id"]),
            "path_name": path["path_name"],
            "description": path["description"],
            "salary_range": path.get("salary_range", ""),
        },
        "milestones": plan,
        "progress_pct": progress_pct,
        "skills": [
            {"skill_id": str(s["_id"]), "skill_name": s["skill_name"], "level": s["level"]}
            for s in skills
        ],
        "resources": [
            {
                "resource_id": str(r["_id"]),
                "title": r["title"],
                "type": r["type"],
                "url": r["url"],
            }
            for r in resources
        ],
        "exams": [
            {
                "exam_id": str(e["_id"]),
                "exam_name": e["exam_name"],
                "eligibility": e["eligibility"],
                "important_dates": e["important_dates"],
            }
            for e in exams
        ],
    }
