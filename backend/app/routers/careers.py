from bson import ObjectId
from fastapi import APIRouter, HTTPException, Query, status
from ..db import db

router = APIRouter(prefix="/careers", tags=["careers"])


@router.get("/categories")
async def list_categories():
    rows = await db.career_categories.find({}).sort("category_name", 1).to_list(100)
    return [
        {
            "category_id": str(c["_id"]),
            "category_name": c["category_name"],
            "description": c.get("description", ""),
        }
        for c in rows
    ]


@router.get("")
async def list_careers(
    q: str = Query(default=""),
    category_id: str = Query(default=""),
    difficulty: str = Query(default=""),
):
    categories = {
        str(c["_id"]): c["category_name"]
        for c in await db.career_categories.find({}).to_list(100)
    }

    mongo_filter: dict = {"status": {"$ne": "archived"}}
    if category_id and ObjectId.is_valid(category_id):
        mongo_filter["category_id"] = ObjectId(category_id)
    if difficulty:
        mongo_filter["difficulty"] = difficulty

    rows = await db.career_paths.find(mongo_filter).sort("path_name", 1).to_list(100)
    kw = q.strip().lower()
    results = []
    for p in rows:
        cat_name = categories.get(str(p.get("category_id")), "")
        if kw and kw not in p["path_name"].lower() and kw not in p.get("description", "").lower() and kw not in cat_name.lower():
            continue
        results.append(
            {
                "path_id": str(p["_id"]),
                "category_id": str(p.get("category_id", "")),
                "category_name": cat_name,
                "path_name": p["path_name"],
                "description": p["description"],
                "difficulty": p.get("difficulty", "Intermediate"),
                "riasec_tags": p.get("riasec_tags", {}),
                "salary_range": p.get("salary_range", ""),
                "typical_entry": p.get("typical_entry", ""),
                "certifications": p.get("certifications", ""),
            }
        )
    return results


@router.get("/{path_id}")
async def get_career_detail(path_id: str):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    oid = ObjectId(path_id)
    path = await db.career_paths.find_one({"_id": oid})
    if not path:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Career path not found")

    cat = await db.career_categories.find_one({"_id": path.get("category_id")})
    skills = await db.skills.find({"path_id": oid}).to_list(50)
    roadmaps = await db.roadmaps.find({"path_id": oid}).sort("sequence_no", 1).to_list(50)
    resources = await db.resources.find({"path_id": oid}).to_list(50)
    exams = await db.exams_colleges.find({"path_id": oid}).to_list(50)

    return {
        "path_id": str(path["_id"]),
        "category_id": str(path.get("category_id", "")),
        "category_name": cat["category_name"] if cat else "",
        "path_name": path["path_name"],
        "description": path["description"],
        "difficulty": path.get("difficulty", "Intermediate"),
        "riasec_tags": path.get("riasec_tags", {}),
        "salary_range": path.get("salary_range", ""),
        "typical_entry": path.get("typical_entry", ""),
        "certifications": path.get("certifications", ""),
        "skills": [
            {"skill_id": str(s["_id"]), "skill_name": s["skill_name"], "level": s["level"]}
            for s in skills
        ],
        "roadmap": [
            {
                "milestone_id": str(m["_id"]),
                "milestone_title": m["milestone_title"],
                "sequence_no": m["sequence_no"],
                "duration": m["duration"],
                "prerequisites": m.get("prerequisites", []),
            }
            for m in roadmaps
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
