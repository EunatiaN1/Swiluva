from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

import jwt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Country, Farm, Region, User

router = APIRouter(prefix="/api/auth", tags=["auth"])

# In-memory dev OTP store (replaced by Redis TTL in production)
_OTP_STORE: dict[str, str] = {}


class RequestOtpBody(BaseModel):
    phone: str


class VerifyOtpBody(BaseModel):
    phone: str
    otp: str
    role: str = "farm_manager"  # farm_manager | agri_worker
    country_iso: str = "ZA"
    region_code: str | None = None
    preferred_language: str = "en"
    device_group_id: str | None = None
    display_name: str | None = None


class SwitchProfileBody(BaseModel):
    user_id: int


def _issue_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "phone": user.phone,
        "role": user.role,
        "lang": user.preferred_language,
        "exp": datetime.utcnow() + timedelta(days=30),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@router.post("/request-otp")
def request_otp(body: RequestOtpBody) -> dict[str, Any]:
    otp = "123456" if settings.app_env != "production" else "482910"
    _OTP_STORE[body.phone.strip()] = otp
    return {
        "phone": body.phone.strip(),
        "sent": True,
        "dev_otp_hint": otp if settings.app_env != "production" else None,
    }


@router.post("/verify-otp")
def verify_otp(body: VerifyOtpBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    phone = body.phone.strip()
    expected = _OTP_STORE.get(phone, "123456" if settings.app_env != "production" else None)
    if not expected or body.otp.strip() != expected:
        raise HTTPException(status_code=401, detail="Invalid OTP")

    user = db.query(User).filter(User.phone == phone).first()
    if not user:
        country = db.query(Country).filter(Country.iso_code == body.country_iso.upper()).first()
        if not country:
            country = db.query(Country).first()
        region = None
        if body.region_code:
            region = db.query(Region).filter(Region.region_code == body.region_code).first()
        role = body.role if body.role in ("farm_manager", "agri_worker") else "farm_manager"
        user = User(
            phone=phone,
            display_name=body.display_name or phone,
            role=role,
            country_id=country.id,
            region_id=region.id if region else None,
            preferred_language=body.preferred_language,
            device_group_id=body.device_group_id or f"device-{phone}",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    farm = db.query(Farm).filter(Farm.owner_user_id == user.id).first() or db.query(Farm).first()
    return {
        "access_token": _issue_token(user),
        "user": {
            "id": user.id,
            "phone": user.phone,
            "display_name": user.display_name,
            "role": user.role,
            "preferred_language": user.preferred_language,
            "device_group_id": user.device_group_id,
            "default_farm_id": farm.id if farm else None,
        },
    }


@router.get("/profiles")
def list_device_profiles(device_group_id: str | None = None, db: Session = Depends(get_db)) -> dict[str, Any]:
    q = db.query(User)
    if device_group_id:
        q = q.filter(User.device_group_id == device_group_id)
    users = q.order_by(User.id.asc()).limit(25).all()
    return {
        "profiles": [
            {
                "id": u.id,
                "phone": u.phone,
                "display_name": u.display_name or u.phone,
                "role": u.role,
                "preferred_language": u.preferred_language,
                "device_group_id": u.device_group_id,
            }
            for u in users
        ]
    }


@router.post("/switch-profile")
def switch_profile(body: SwitchProfileBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.get(User, body.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Profile not found")
    farm = db.query(Farm).filter(Farm.owner_user_id == user.id).first() or db.query(Farm).first()
    return {
        "access_token": _issue_token(user),
        "user": {
            "id": user.id,
            "phone": user.phone,
            "display_name": user.display_name,
            "role": user.role,
            "preferred_language": user.preferred_language,
            "default_farm_id": farm.id if farm else None,
        },
    }


@router.patch("/users/{user_id}/language")
def update_user_language(user_id: int, language_code: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.preferred_language = language_code
    db.commit()
    return {"user_id": user.id, "preferred_language": user.preferred_language}
