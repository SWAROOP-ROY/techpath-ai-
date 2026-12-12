from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from ..auth import create_token, current_user, hash_password, verify_password
from ..db import db

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    phone: str = Field(pattern=r"^[0-9]{10}$")
    class_std: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=8, max_length=64)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=64)


class ProfileUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=80)
    phone: str | None = Field(default=None, pattern=r"^[0-9]{10}$")
    class_std: str | None = Field(default=None, min_length=1, max_length=40)
    known_skills: list[str] | None = None


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=64)
    new_password: str = Field(min_length=8, max_length=64)


def _serialize_user(user: dict) -> dict:
    return {
        "user_id": str(user["_id"]),
        "name": user["name"],
        "email": user["email"],
        "phone": user.get("phone", ""),
        "class_std": user.get("class_std", ""),
        "role": user["role"],
        "status": user.get("status", "active"),
        "known_skills": user.get("known_skills", []),
        "completed_milestones": user.get("completed_milestones", {}),
    }


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn):
    email = body.email.lower().strip()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    doc = body.model_dump(exclude={"password"})
    doc["email"] = email
    doc.update(
        password_hash=hash_password(body.password),
        role="student",
        status="active",
        known_skills=[],
        completed_milestones={},
        created_at=datetime.now(timezone.utc),
    )
    res = await db.users.insert_one(doc)
    return {"user_id": str(res.inserted_id), "message": "Account created successfully"}


@router.post("/login")
async def login(body: LoginIn):
    email = body.email.lower().strip()
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    if user.get("status") != "active":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Account is inactive. Please contact an administrator.",
        )
    return {
        "access_token": create_token(str(user["_id"]), user["role"]),
        "role": user["role"],
        "name": user["name"],
        "user_id": str(user["_id"]),
    }


@router.get("/me")
async def get_me(claims: dict = Depends(current_user)):
    user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return _serialize_user(user)


@router.patch("/me")
async def update_me(body: ProfileUpdateIn, claims: dict = Depends(current_user)):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if not updates:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No fields provided to update")
    await db.users.update_one({"_id": ObjectId(claims["sub"])}, {"$set": updates})
    user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    return _serialize_user(user)


@router.post("/change-password")
async def change_password(body: ChangePasswordIn, claims: dict = Depends(current_user)):
    user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    if not user or not verify_password(body.current_password, user["password_hash"]):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    await db.users.update_one(
        {"_id": ObjectId(claims["sub"])},
        {"$set": {"password_hash": hash_password(body.new_password)}},
    )
    return {"message": "Password updated successfully"}
