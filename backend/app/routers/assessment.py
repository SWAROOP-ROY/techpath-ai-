from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from ..auth import current_user
from ..db import db
from ..services.scoring import TYPES, score_answers, top_matches

router = APIRouter(prefix="/assessments", tags=["assessments"])


class AssessmentSubmitIn(BaseModel):
    answers: list[str] = Field(min_length=1)


@router.get("/history")
async def assessment_history(claims: dict = Depends(current_user)):
    cursor = db.assessment_responses.find({"user_id": ObjectId(claims["sub"])}).sort(
        "created_at", -1
    )
    rows = await cursor.to_list(20)
    return [
        {
            "response_id": str(r["_id"]),
            "assessment_id": str(r["assessment_id"]),
            "riasec_profile": r["riasec_profile"],
            "top_matches": r.get("top_matches", []),
            "created_at": r["created_at"].isoformat(),
        }
        for r in rows
    ]


@router.get("/{assessment_key}")
async def get_assessment(assessment_key: str, claims: dict = Depends(current_user)):
    query = (
        {"_id": ObjectId(assessment_key)}
        if ObjectId.is_valid(assessment_key)
        else {"slug": assessment_key}
    )
    doc = await db.assessments.find_one(query)
    if not doc:
        # Fallback to first available assessment
        doc = await db.assessments.find_one({})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Assessment not found")
    return {
        "assessment_id": str(doc["_id"]),
        "title": doc["title"],
        "description": doc["description"],
        "total_questions": doc["total_questions"],
        "questions": doc["questions"],
    }


@router.post("/{assessment_key}/responses", status_code=status.HTTP_201_CREATED)
async def submit_assessment(
    assessment_key: str,
    body: AssessmentSubmitIn,
    claims: dict = Depends(current_user),
):
    query = (
        {"_id": ObjectId(assessment_key)}
        if ObjectId.is_valid(assessment_key)
        else {"slug": assessment_key}
    )
    assessment = await db.assessments.find_one(query) or await db.assessments.find_one({})
    if not assessment:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Assessment not found")

    expected = assessment["total_questions"]
    if len(body.answers) != expected:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"All {expected} questions must be answered before submitting.",
        )

    invalid = [c for c in body.answers if c not in TYPES]
    if invalid:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Invalid RIASEC answer codes: {invalid}",
        )

    profile = score_answers(body.answers)

    categories = {
        str(c["_id"]): c["category_name"]
        for c in await db.career_categories.find({}).to_list(100)
    }
    paths = await db.career_paths.find({"status": {"$ne": "archived"}}).to_list(100)
    for p in paths:
        p["category_name"] = categories.get(str(p.get("category_id")), "")

    matches = top_matches(profile, paths, n=3)
    now = datetime.now(timezone.utc)
    uid = ObjectId(claims["sub"])

    res = await db.assessment_responses.insert_one(
        {
            "user_id": uid,
            "assessment_id": assessment["_id"],
            "answers_json": body.answers,
            "riasec_profile": profile,
            "top_matches": matches,
            "created_at": now,
        }
    )

    # Persist recommendations for student history and dashboard
    for m in matches:
        await db.recommendations.insert_one(
            {
                "user_id": uid,
                "path_id": ObjectId(m["path_id"]),
                "match_score": m["score"],
                "reason": m["reason"],
                "generated_date": now,
            }
        )

    return {
        "response_id": str(res.inserted_id),
        "riasec_profile": profile,
        "top_matches": matches,
        "created_at": now.isoformat(),
    }
