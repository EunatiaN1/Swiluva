from __future__ import annotations

import base64
from typing import Any

from fastapi import APIRouter, Depends, Form, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.services.ussd_service import handle_ussd_session
from app.services.whatsapp_service import handle_inbound_whatsapp

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])


class WhatsAppInboundBody(BaseModel):
    from_phone: str
    text: str | None = None
    image_base64: str | None = None
    language_code: str | None = None


@router.get("/whatsapp")
def verify_whatsapp_webhook(
    hub_mode: str = Query(default="", alias="hub.mode"),
    hub_verify_token: str = Query(default="", alias="hub.verify_token"),
    hub_challenge: str = Query(default="", alias="hub.challenge"),
) -> PlainTextResponse:
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return PlainTextResponse(hub_challenge)
    raise HTTPException(status_code=403, detail="Invalid WhatsApp verification token")


@router.post("/whatsapp")
def receive_whatsapp_message(body: WhatsAppInboundBody, db: Session = Depends(get_db)) -> dict[str, Any]:
    img_bytes = base64.b64decode(body.image_base64) if body.image_base64 else None
    return handle_inbound_whatsapp(
        db,
        from_phone=body.from_phone,
        text_body=body.text,
        image_bytes=img_bytes,
        language_override=body.language_code,
    )


@router.post("/ussd", response_class=PlainTextResponse)
def receive_ussd_callback(
    sessionId: str = Form(default=""),
    serviceCode: str = Form(default="*120*7945#"),
    phoneNumber: str = Form(...),
    text: str = Form(default=""),
    language_code: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> str:
    return handle_ussd_session(
        db,
        phone_number=phoneNumber,
        text=text,
        language_override=language_code,
    )
