from collections import defaultdict, deque
import time
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from ..agent.graph import agent
from ..auth import current_user
from ..config import settings
from ..db import db
from ..services.chat_store import (
    latest_profile,
    new_session,
    recent_history,
    save_messages,
)

router = APIRouter(tags=["chat"])

# In-memory sliding window rate limiter per user (TC-S8)
_request_log: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(user_id: str) -> None:
    now = time.monotonic()
    window = _request_log[user_id]
    while window and now - window[0] > 60.0:
        window.popleft()
    if len(window) >= settings.rate_limit_per_minute:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many chat requests. Please wait a minute and try again.",
        )
    window.append(now)


class ChatIn(BaseModel):
    session_id: str | None = None
    message: str = Field(min_length=2, max_length=500)


class FeedbackIn(BaseModel):
    feedback: str = Field(pattern=r"^(up|down)$")


@router.post("/chat")
async def chat(body: ChatIn, claims: dict = Depends(current_user)):
    uid = claims["sub"]
    check_rate_limit(uid)

    session_id = body.session_id
    if session_id:
        if not ObjectId.is_valid(session_id):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid session ID")
        sess = await db.agent_sessions.find_one({"_id": ObjectId(session_id)})
        if not sess or str(sess["user_id"]) != uid:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat session not found")

    profile = await latest_profile(uid)
    history = await recent_history(session_id, limit=6) if session_id else ""

    try:
        state = await run_in_threadpool(
            agent.invoke,
            {"question": body.message, "profile": profile, "history": history},
        )
    except Exception as exc:
        print(f"[chat] Agent error: {type(exc).__name__}: {exc}")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            f"Career agent error: {exc}",
        )

    if not session_id:
        session_id = await new_session(uid, body.message)

    agent_message_id = await save_messages(
        session_id=session_id,
        question=body.message,
        answer=state["answer"],
        sources=state.get("sources", []),
        used_fallback=state.get("used_fallback", False),
        reasoning=state.get("reasoning", []),
        confidence=state.get("confidence", "high"),
    )

    return {
        "session_id": session_id,
        "message_id": agent_message_id,
        "answer": state["answer"],
        "sources": state.get("sources", []),
        "reasoning": state.get("reasoning", []),
        "confidence": state.get("confidence", "high"),
        "used_fallback": state.get("used_fallback", False),
    }


@router.get("/chat/sessions")
async def list_sessions(claims: dict = Depends(current_user)):
    uid = ObjectId(claims["sub"])
    sessions = (
        await db.agent_sessions.find({"user_id": uid})
        .sort("end_time", -1)
        .to_list(50)
    )
    results = []
    for s in sessions:
        count = await db.chat_messages.count_documents({"session_id": s["_id"]})
        results.append(
            {
                "session_id": str(s["_id"]),
                "title": s["title"],
                "message_count": count,
                "start_time": s["start_time"].isoformat(),
                "end_time": s["end_time"].isoformat(),
            }
        )
    return results


@router.get("/chat/sessions/{session_id}")
async def get_session_messages(session_id: str, claims: dict = Depends(current_user)):
    if not ObjectId.is_valid(session_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid session ID")
    sess = await db.agent_sessions.find_one({"_id": ObjectId(session_id)})
    if not sess or str(sess["user_id"]) != claims["sub"]:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat session not found")

    msgs = (
        await db.chat_messages.find({"session_id": sess["_id"]})
        .sort("timestamp", 1)
        .to_list(200)
    )
    return {
        "session_id": str(sess["_id"]),
        "title": sess["title"],
        "messages": [
            {
                "message_id": str(m["_id"]),
                "role": m["sender"],
                "text": m["message_text"],
                "sources": m.get("sources_json", []),
                "reasoning": m.get("reasoning", []),
                "confidence": m.get("confidence", ""),
                "feedback": m.get("feedback"),
                "timestamp": m["timestamp"].isoformat(),
            }
            for m in msgs
        ],
    }


@router.post("/chat/messages/{message_id}/feedback")
async def submit_feedback(
    message_id: str, body: FeedbackIn, claims: dict = Depends(current_user)
):
    if not ObjectId.is_valid(message_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid message ID")
    msg = await db.chat_messages.find_one({"_id": ObjectId(message_id)})
    if not msg:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Message not found")
    sess = await db.agent_sessions.find_one({"_id": msg["session_id"]})
    if not sess or str(sess["user_id"]) != claims["sub"]:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not authorised")

    await db.chat_messages.update_one(
        {"_id": msg["_id"]}, {"$set": {"feedback": body.feedback}}
    )
    return {"message_id": message_id, "feedback": body.feedback}


@router.get("/notifications")
async def list_notifications(claims: dict = Depends(current_user)):
    uid = ObjectId(claims["sub"])
    rows = (
        await db.notifications.find({"$or": [{"user_id": uid}, {"user_id": None}]})
        .sort("created_at", -1)
        .to_list(30)
    )
    return [
        {
            "notification_id": str(n["_id"]),
            "title": n["title"],
            "message": n["message"],
            "status": n.get("status", "unread"),
            "created_at": n["created_at"].isoformat(),
        }
        for n in rows
    ]
