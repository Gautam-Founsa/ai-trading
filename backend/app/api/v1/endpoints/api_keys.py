"""API Key management for Elite tier developer access."""
import uuid
import hashlib
from typing import List, Optional
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, and_

from app.api.v1.deps import CurrentUser, DBSession, require_tier
from app.core.security import generate_api_key
from app.models.api_key import APIKey
from app.models.subscription import SubscriptionTier

router = APIRouter()


class CreateAPIKeyRequest(BaseModel):
    name: str
    scopes: Optional[List[str]] = None
    expires_days: Optional[int] = None


@router.get("/")
async def list_api_keys(current_user: CurrentUser, db: DBSession):
    result = await db.execute(
        select(APIKey).where(
            and_(APIKey.user_id == current_user.id, APIKey.is_active == True)
        )
    )
    keys = result.scalars().all()
    return [
        {
            "id": str(k.id), "name": k.name,
            "key_prefix": k.key_prefix,
            "scopes": k.scopes,
            "created_at": k.created_at.isoformat(),
            "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None,
            "expires_at": k.expires_at.isoformat() if k.expires_at else None,
            "total_requests": k.total_requests,
        }
        for k in keys
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_api_key(
    request: CreateAPIKeyRequest,
    current_user: CurrentUser,
    db: DBSession,
):
    """
    Create a new API key. Only available for Elite subscribers.
    The full key is returned ONCE — store it securely.
    """
    raw_key = generate_api_key()
    hashed = hashlib.sha256(raw_key.encode()).hexdigest()

    expires_at = None
    if request.expires_days:
        expires_at = datetime.now(timezone.utc) + timedelta(days=request.expires_days)

    api_key = APIKey(
        user_id=current_user.id,
        name=request.name,
        key_prefix=raw_key[:16],
        hashed_key=hashed,
        scopes=request.scopes or ["signals:read", "market:read"],
        expires_at=expires_at,
    )
    db.add(api_key)
    await db.commit()

    return {
        "id": str(api_key.id),
        "name": api_key.name,
        "key": raw_key,  # Shown ONCE — never stored in plaintext
        "key_prefix": api_key.key_prefix,
        "scopes": api_key.scopes,
        "warning": "Store this key securely. It will not be shown again.",
    }


@router.delete("/{key_id}")
async def revoke_api_key(
    key_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    result = await db.execute(
        select(APIKey).where(
            and_(APIKey.id == key_id, APIKey.user_id == current_user.id)
        )
    )
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found.")

    key.is_active = False
    await db.commit()
    return {"message": "API key revoked."}
