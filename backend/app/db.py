from motor.motor_asyncio import AsyncIOMotorClient
from .config import settings

client = AsyncIOMotorClient(settings.mongo_uri, serverSelectionTimeoutMS=10000)
db = client[settings.mongo_db]


async def ensure_indexes() -> None:
    """Create MongoDB indexes defined in the database design (Section 4.7.4)."""
    await db.users.create_index("email", unique=True)
    await db.assessment_responses.create_index([("user_id", 1), ("created_at", -1)])
    await db.agent_sessions.create_index([("user_id", 1), ("end_time", -1)])
    await db.recommendations.create_index([("user_id", 1), ("generated_date", -1)])
    await db.notifications.create_index([("user_id", 1), ("created_at", -1)])
    await db.chat_messages.create_index([("session_id", 1), ("timestamp", 1)])
    await db.skills.create_index("path_id")
    await db.roadmaps.create_index([("path_id", 1), ("sequence_no", 1)])
    await db.resources.create_index("path_id")
    await db.exams_colleges.create_index("path_id")
