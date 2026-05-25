"""Notification center endpoints."""
import uuid
from typing import List
from fastapi import APIRouter, Query
from sqlalchemy import select, and_, update

from app.api.v1.deps import CurrentUser, DBSession
from app.models.notification import Notification, NotificationType

router = APIRouter()


@router.get("/")
async def list_notifications(
    current_user: CurrentUser,
    db: DBSession,
    unread_only: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    filters = [Notification.user_id == current_user.id]
    if unread_only:
        filters.append(Notification.is_read == False)

    result = await db.execute(
        select(Notification)
        .where(and_(*filters))
        .order_by(Notification.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    notifications = result.scalars().all()
    return [
        {
            "id": str(n.id), "type": n.notification_type.value,
            "title": n.title, "message": n.message,
            "is_read": n.is_read, "data": n.data,
            "created_at": n.created_at.isoformat(),
        }
        for n in notifications
    ]


@router.post("/{notification_id}/read")
async def mark_as_read(
    notification_id: uuid.UUID,
    current_user: CurrentUser,
    db: DBSession,
):
    from datetime import datetime, timezone
    await db.execute(
        update(Notification)
        .where(
            and_(
                Notification.id == notification_id,
                Notification.user_id == current_user.id,
            )
        )
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return {"message": "Marked as read."}


@router.post("/read-all")
async def mark_all_read(current_user: CurrentUser, db: DBSession):
    from datetime import datetime, timezone
    await db.execute(
        update(Notification)
        .where(
            and_(
                Notification.user_id == current_user.id,
                Notification.is_read == False,
            )
        )
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    await db.commit()
    return {"message": "All notifications marked as read."}
