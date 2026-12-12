from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from ..auth import current_user
from ..db import db
from ..services.roadmap_service import build_roadmap

router = APIRouter(prefix="/roadmap", tags=["roadmap"])


class ProgressUpdateIn(BaseModel):
    milestone_id: str
    done: bool


@router.get("/my/summary")
async def my_roadmap_summary(claims: dict = Depends(current_user)):
    user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    latest_rec = await db.recommendations.find_one(
        {"user_id": user["_id"]}, sort=[("generated_date", -1)]
    )
    if not latest_rec:
        first_path = await db.career_paths.find_one({"status": {"$ne": "archived"}})
        if not first_path:
            return {"active_path_id": None, "progress_pct": 0}
        target_path_id = str(first_path["_id"])
    else:
        target_path_id = str(latest_rec["path_id"])

    data = await build_roadmap(target_path_id, user)
    return {
        "active_path_id": target_path_id,
        "path_name": data["path"]["path_name"] if data["path"] else "",
        "progress_pct": data["progress_pct"],
        "total_milestones": len(data["milestones"]),
        "completed_milestones": sum(1 for m in data["milestones"] if m["done"]),
    }


@router.get("/{path_id}")
async def get_roadmap(path_id: str, claims: dict = Depends(current_user)):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    data = await build_roadmap(path_id, user)
    if not data["path"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Career path not found")

    # Store recommendation entry if student doesn't have one yet for this path
    existing_rec = await db.recommendations.find_one(
        {"user_id": user["_id"], "path_id": ObjectId(path_id)}
    )
    if not existing_rec:
        await db.recommendations.insert_one(
            {
                "user_id": user["_id"],
                "path_id": ObjectId(path_id),
                "match_score": 0.0,
                "reason": "Selected for personalised roadmap exploration.",
                "generated_date": datetime.now(timezone.utc),
            }
        )
    return data


@router.post("/{path_id}/progress")
async def update_progress(
    path_id: str,
    body: ProgressUpdateIn,
    claims: dict = Depends(current_user),
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")

    uid = ObjectId(claims["sub"])
    field = f"completed_milestones.{path_id}"
    op = "$addToSet" if body.done else "$pull"
    await db.users.update_one({"_id": uid}, {op: {field: body.milestone_id}})

    user = await db.users.find_one({"_id": uid})
    return await build_roadmap(path_id, user)
