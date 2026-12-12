from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from bson import ObjectId
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from ..auth import require_admin
from ..config import settings
from ..db import db
from ..services.ingest import delete_doc_chunks, ingest

router = APIRouter(prefix="/admin", tags=["admin"])

ALLOWED_EXTENSIONS = {".pdf", ".md", ".txt"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


class UserUpdateIn(BaseModel):
    status: str | None = Field(default=None, pattern=r"^(active|inactive)$")
    role: str | None = Field(default=None, pattern=r"^(student|admin)$")
    class_std: str | None = Field(default=None, max_length=40)


class NotificationIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=2, max_length=1000)
    user_id: str | None = None


class CategoryIn(BaseModel):
    category_name: str = Field(min_length=2, max_length=80)
    description: str = Field(default="", max_length=300)


class CareerPathIn(BaseModel):
    category_id: str
    path_name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=5, max_length=1000)
    difficulty: str = Field(default="Intermediate", max_length=40)
    riasec_tags: dict[str, float]
    salary_range: str = Field(default="", max_length=120)
    typical_entry: str = Field(default="", max_length=120)
    certifications: str = Field(default="", max_length=200)


class CareerPathPatchIn(BaseModel):
    path_name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, min_length=5, max_length=1000)
    difficulty: str | None = None
    salary_range: str | None = None
    status: str | None = Field(default=None, pattern=r"^(active|archived)$")


class SkillIn(BaseModel):
    skill_name: str = Field(min_length=1, max_length=100)
    level: str = Field(default="beginner", pattern=r"^(beginner|intermediate|advanced)$")


class MilestoneIn(BaseModel):
    milestone_title: str = Field(min_length=2, max_length=160)
    sequence_no: int = Field(ge=1)
    duration: str = Field(min_length=2, max_length=40)
    prerequisites: list[str] = Field(default_factory=list)


class ResourceIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    type: str = Field(default="course", max_length=40)
    url: str = Field(min_length=4, max_length=400)


class ExamIn(BaseModel):
    exam_name: str = Field(min_length=2, max_length=160)
    eligibility: str = Field(min_length=2, max_length=300)
    important_dates: str = Field(default="Check official website", max_length=200)


@router.get("/users")
async def list_users(admin: dict = Depends(require_admin)):
    rows = await db.users.find({}).sort("created_at", -1).to_list(200)
    return [
        {
            "user_id": str(u["_id"]),
            "name": u["name"],
            "email": u["email"],
            "phone": u.get("phone", ""),
            "class_std": u.get("class_std", ""),
            "role": u["role"],
            "status": u.get("status", "active"),
        }
        for u in rows
    ]


@router.patch("/users/{user_id}")
async def update_user(
    user_id: str, body: UserUpdateIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid user ID")
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No updates provided")
    res = await db.users.update_one({"_id": ObjectId(user_id)}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return {"user_id": user_id, **updates}


@router.post("/notifications", status_code=status.HTTP_201_CREATED)
async def create_notification(
    body: NotificationIn, admin: dict = Depends(require_admin)
):
    target = ObjectId(body.user_id) if body.user_id and ObjectId.is_valid(body.user_id) else None
    doc = {
        "user_id": target,
        "title": body.title,
        "message": body.message,
        "status": "unread",
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.notifications.insert_one(doc)
    return {"notification_id": str(res.inserted_id), "title": body.title}


@router.post("/categories", status_code=status.HTTP_201_CREATED)
async def create_category(body: CategoryIn, admin: dict = Depends(require_admin)):
    res = await db.career_categories.insert_one(body.model_dump())
    return {"category_id": str(res.inserted_id), **body.model_dump()}


@router.get("/careers")
async def admin_list_careers(admin: dict = Depends(require_admin)):
    categories = {
        str(c["_id"]): c["category_name"]
        for c in await db.career_categories.find({}).to_list(100)
    }
    paths = await db.career_paths.find({}).sort("path_name", 1).to_list(200)
    results = []
    for p in paths:
        pid = p["_id"]
        skill_count = await db.skills.count_documents({"path_id": pid})
        milestone_count = await db.roadmaps.count_documents({"path_id": pid})
        results.append(
            {
                "path_id": str(pid),
                "category_id": str(p.get("category_id", "")),
                "category_name": categories.get(str(p.get("category_id")), ""),
                "path_name": p["path_name"],
                "description": p["description"],
                "difficulty": p.get("difficulty", "Intermediate"),
                "salary_range": p.get("salary_range", ""),
                "status": p.get("status", "active"),
                "skill_count": skill_count,
                "milestone_count": milestone_count,
            }
        )
    return results


@router.post("/careers", status_code=status.HTTP_201_CREATED)
async def create_career(body: CareerPathIn, admin: dict = Depends(require_admin)):
    if not ObjectId.is_valid(body.category_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid category ID")
    cat = await db.career_categories.find_one({"_id": ObjectId(body.category_id)})
    if not cat:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")

    doc = body.model_dump()
    doc["category_id"] = ObjectId(body.category_id)
    doc["status"] = "active"
    res = await db.career_paths.insert_one(doc)
    return {"path_id": str(res.inserted_id), "path_name": body.path_name}


@router.patch("/careers/{path_id}")
async def update_career(
    path_id: str, body: CareerPathPatchIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No updates provided")
    res = await db.career_paths.update_one({"_id": ObjectId(path_id)}, {"$set": updates})
    if res.matched_count == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Career path not found")
    return {"path_id": path_id, **updates}


@router.post("/careers/{path_id}/skills", status_code=status.HTTP_201_CREATED)
async def add_skill(
    path_id: str, body: SkillIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    res = await db.skills.insert_one(
        {"path_id": ObjectId(path_id), **body.model_dump()}
    )
    return {"skill_id": str(res.inserted_id), **body.model_dump()}


@router.post("/careers/{path_id}/milestones", status_code=status.HTTP_201_CREATED)
async def add_milestone(
    path_id: str, body: MilestoneIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    res = await db.roadmaps.insert_one(
        {"path_id": ObjectId(path_id), **body.model_dump()}
    )
    return {"milestone_id": str(res.inserted_id), **body.model_dump()}


@router.post("/careers/{path_id}/resources", status_code=status.HTTP_201_CREATED)
async def add_resource(
    path_id: str, body: ResourceIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    res = await db.resources.insert_one(
        {"path_id": ObjectId(path_id), **body.model_dump()}
    )
    return {"resource_id": str(res.inserted_id), **body.model_dump()}


@router.post("/careers/{path_id}/exams", status_code=status.HTTP_201_CREATED)
async def add_exam(
    path_id: str, body: ExamIn, admin: dict = Depends(require_admin)
):
    if not ObjectId.is_valid(path_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid career path ID")
    res = await db.exams_colleges.insert_one(
        {"path_id": ObjectId(path_id), **body.model_dump()}
    )
    return {"exam_id": str(res.inserted_id), **body.model_dump()}


@router.get("/kb")
async def list_kb_docs(admin: dict = Depends(require_admin)):
    docs = (
        await db.knowledge_base_docs.find({})
        .sort("indexed_at", -1)
        .to_list(200)
    )
    return [
        {
            "doc_id": str(d["_id"]),
            "title": d["title"],
            "source_url": d["source_url"],
            "category": d.get("category_name", ""),
            "chunk_count": d.get("chunk_count", 0),
            "status": d.get("status", "indexed"),
            "indexed_at": d["indexed_at"].isoformat() if d.get("indexed_at") else "",
        }
        for d in docs
    ]


@router.post("/kb", status_code=status.HTTP_201_CREATED)
async def upload_kb_doc(
    file: UploadFile = File(...),
    category: str = Form(...),
    title: str = Form(default=""),
    admin: dict = Depends(require_admin),
):
    filename = Path(file.filename or "document.txt").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Unsupported file type '{ext}'. Upload a PDF, Markdown (.md), or text (.txt) file.",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Uploaded file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "File exceeds 10 MB maximum size."
        )

    os.makedirs(settings.uploads_dir, exist_ok=True)
    doc_oid = ObjectId()
    doc_id = str(doc_oid)
    save_path = os.path.join(settings.uploads_dir, f"{doc_id}_{filename}")
    with open(save_path, "wb") as f:
        f.write(content)

    doc_title = title.strip() or filename
    try:
        chunk_count = await run_in_threadpool(
            ingest, doc_id, doc_title, category.strip(), save_path
        )
    except Exception as exc:
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Could not process document: {exc}",
        )

    if chunk_count == 0:
        if os.path.exists(save_path):
            os.remove(save_path)
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "No extractable text found in the uploaded file.",
        )

    now = datetime.now(timezone.utc)
    await db.knowledge_base_docs.insert_one(
        {
            "_id": doc_oid,
            "title": doc_title,
            "source_url": filename,
            "file_path": save_path,
            "category_name": category.strip(),
            "chunk_count": chunk_count,
            "uploaded_by": ObjectId(admin["sub"]),
            "status": "indexed",
            "indexed_at": now,
        }
    )

    return {
        "doc_id": doc_id,
        "title": doc_title,
        "category": category.strip(),
        "chunk_count": chunk_count,
        "status": "indexed",
        "indexed_at": now.isoformat(),
    }


@router.post("/kb/{doc_id}/reindex")
async def reindex_kb_doc(doc_id: str, admin: dict = Depends(require_admin)):
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid document ID")
    doc = await db.knowledge_base_docs.find_one({"_id": ObjectId(doc_id)})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")

    file_path = doc.get("file_path", "")
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, "Source file missing on disk for re-indexing"
        )

    chunk_count = await run_in_threadpool(
        ingest, doc_id, doc["title"], doc.get("category_name", "General"), file_path
    )
    now = datetime.now(timezone.utc)
    await db.knowledge_base_docs.update_one(
        {"_id": doc["_id"]},
        {"$set": {"chunk_count": chunk_count, "status": "indexed", "indexed_at": now}},
    )
    return {"doc_id": doc_id, "chunk_count": chunk_count, "status": "indexed"}


@router.delete("/kb/{doc_id}")
async def delete_kb_doc(doc_id: str, admin: dict = Depends(require_admin)):
    if not ObjectId.is_valid(doc_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid document ID")
    doc = await db.knowledge_base_docs.find_one({"_id": ObjectId(doc_id)})
    if not doc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")

    await run_in_threadpool(delete_doc_chunks, doc_id)
    file_path = doc.get("file_path", "")
    if file_path and os.path.exists(file_path):
        os.remove(file_path)
    await db.knowledge_base_docs.delete_one({"_id": doc["_id"]})
    return {"deleted": doc_id}


@router.get("/stats")
async def get_stats(admin: dict = Depends(require_admin)):
    student_count = await db.users.count_documents({"role": "student"})
    query_count = await db.chat_messages.count_documents({"sender": "user"})
    kb_count = await db.knowledge_base_docs.count_documents({})
    path_count = await db.career_paths.count_documents({"status": {"$ne": "archived"}})
    assessment_count = await db.assessment_responses.count_documents({})

    agent_msgs = await db.chat_messages.find({"sender": "agent"}).to_list(1000)
    total_agent = len(agent_msgs)
    with_sources = sum(1 for m in agent_msgs if m.get("sources_json"))
    fallbacks = sum(1 for m in agent_msgs if m.get("used_fallback"))
    rated = [m for m in agent_msgs if m.get("feedback") in ("up", "down")]
    thumbs_up = sum(1 for m in rated if m.get("feedback") == "up")

    cited_pct = round((with_sources / total_agent) * 100, 1) if total_agent else 0.0
    fallback_pct = round((fallbacks / total_agent) * 100, 1) if total_agent else 0.0
    positive_pct = round((thumbs_up / len(rated)) * 100, 1) if rated else 0.0

    # Daily chat queries over the last 7 days
    now = datetime.now(timezone.utc)
    daily_queries = []
    for offset in range(6, -1, -1):
        day_start = (now - timedelta(days=offset)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        cnt = await db.chat_messages.count_documents(
            {"sender": "user", "timestamp": {"$gte": day_start, "$lt": day_end}}
        )
        daily_queries.append({"date": day_start.strftime("%d %b"), "count": cnt})

    # Weekly assessments (last 6 weeks)
    weekly_assessments = []
    for w in range(5, -1, -1):
        w_start = (now - timedelta(weeks=w + 1))
        w_end = (now - timedelta(weeks=w))
        cnt = await db.assessment_responses.count_documents(
            {"created_at": {"$gte": w_start, "$lt": w_end}}
        )
        weekly_assessments.append({"label": f"W-{w}", "count": cnt})

    # Top recommended / asked topics from recommendations and sessions
    paths = await db.career_paths.find({"status": {"$ne": "archived"}}).to_list(50)
    user_msgs = await db.chat_messages.find({"sender": "user"}).to_list(500)
    topic_counts = []
    for p in paths:
        name = p["path_name"]
        keywords = [w.lower() for w in name.replace("/", " ").split() if len(w) > 2]
        hits = sum(
            1
            for m in user_msgs
            if any(kw in m.get("message_text", "").lower() for kw in keywords)
        )
        rec_hits = await db.recommendations.count_documents({"path_id": p["_id"]})
        topic_counts.append({"topic": name, "count": hits + rec_hits})
    topic_counts.sort(key=lambda x: x["count"], reverse=True)

    return {
        "counts": {
            "students": student_count,
            "chat_queries": query_count,
            "kb_documents": kb_count,
            "career_paths": path_count,
            "assessments_completed": assessment_count,
        },
        "quality": {
            "answered_with_sources_pct": cited_pct,
            "fallback_pct": fallback_pct,
            "thumbs_up_pct": positive_pct,
        },
        "daily_queries": daily_queries,
        "weekly_assessments": weekly_assessments,
        "top_topics": topic_counts[:5],
    }
