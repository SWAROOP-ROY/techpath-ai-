from datetime import datetime, timezone
from bson import ObjectId
from ..db import db


async def latest_profile(user_id: str) -> dict:
    """Load the student's class/stream and latest RIASEC profile for personalisation."""
    uid = ObjectId(user_id)
    user = await db.users.find_one({"_id": uid})
    resp = await db.assessment_responses.find_one(
        {"user_id": uid}, sort=[("created_at", -1)]
    )
    profile = {
        "name": user.get("name", "") if user else "",
        "class_std": user.get("class_std", "") if user else "",
        "known_skills": user.get("known_skills", []) if user else [],
    }
    if resp:
        profile["riasec_profile"] = resp.get("riasec_profile", {})
        profile["top_matches"] = [m["name"] for m in resp.get("top_matches", [])]
    return profile


async def new_session(user_id: str, first_question: str) -> str:
    """Create a new chat session titled from the student's first question."""
    now = datetime.now(timezone.utc)
    title = first_question.strip()[:60]
    if len(first_question.strip()) > 60:
        title += "..."
    res = await db.agent_sessions.insert_one(
        {
            "user_id": ObjectId(user_id),
            "title": title,
            "start_time": now,
            "end_time": now,
        }
    )
    return str(res.inserted_id)


async def recent_history(session_id: str, limit: int = 6) -> str:
    """Return the most recent messages in a session formatted as plain conversation text."""
    rows = (
        await db.chat_messages.find({"session_id": ObjectId(session_id)})
        .sort("timestamp", -1)
        .to_list(limit)
    )
    rows.reverse()
    return "\n".join(f"{r['sender'].upper()}: {r['message_text']}" for r in rows)


async def save_messages(
    session_id: str,
    question: str,
    answer: str,
    sources: list,
    used_fallback: bool = False,
    reasoning: list[str] | None = None,
    confidence: str = "high",
) -> str:
    """Persist both user and agent messages and update the session's end_time."""
    sid = ObjectId(session_id)
    now = datetime.now(timezone.utc)
    await db.chat_messages.insert_one(
        {
            "session_id": sid,
            "sender": "user",
            "message_text": question,
            "sources_json": [],
            "timestamp": now,
        }
    )
    agent_res = await db.chat_messages.insert_one(
        {
            "session_id": sid,
            "sender": "agent",
            "message_text": answer,
            "sources_json": sources,
            "used_fallback": used_fallback,
            "reasoning": reasoning or [],
            "confidence": confidence,
            "feedback": None,
            "timestamp": datetime.now(timezone.utc),
        }
    )
    await db.agent_sessions.update_one({"_id": sid}, {"$set": {"end_time": now}})
    return str(agent_res.inserted_id)
