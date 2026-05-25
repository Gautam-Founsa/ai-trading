"""Admin dashboard endpoints — user management, analytics, AI monitoring."""
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import select, func

from app.api.v1.deps import AdminUser, DBSession
from app.models.user import User, AuditLog
from app.models.subscription import Subscription, SubscriptionTier
from app.models.signal import AISignal, SignalType

router = APIRouter()


@router.get("/dashboard")
async def get_admin_dashboard(admin: AdminUser, db: DBSession):
    """Admin platform overview metrics."""
    now = datetime.now(timezone.utc)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # User counts
    total_users = (await db.execute(select(func.count()).select_from(User))).scalar()
    new_today = (await db.execute(
        select(func.count()).select_from(User).where(User.created_at >= today)
    )).scalar()

    # Subscription breakdown
    sub_result = await db.execute(
        select(Subscription.tier, func.count()).group_by(Subscription.tier)
    )
    tier_counts = {row[0].value: row[1] for row in sub_result.all()}

    # Signal stats
    signals_today = (await db.execute(
        select(func.count()).select_from(AISignal).where(AISignal.created_at >= today)
    )).scalar()

    return {
        "users": {
            "total": total_users,
            "new_today": new_today,
        },
        "subscriptions": {
            "free": tier_counts.get("free", 0),
            "pro": tier_counts.get("pro", 0),
            "elite": tier_counts.get("elite", 0),
        },
        "signals": {
            "today": signals_today,
        },
        "platform_status": "healthy",
        "timestamp": now.isoformat(),
    }


@router.get("/users")
async def list_users(
    admin: AdminUser,
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=200),
    search: Optional[str] = Query(None),
):
    """List all users with pagination and search."""
    from sqlalchemy import or_
    filters = []
    if search:
        filters.append(
            or_(User.email.ilike(f"%{search}%"), User.full_name.ilike(f"%{search}%"))
        )

    result = await db.execute(
        select(User)
        .where(*filters)
        .order_by(User.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    users = result.scalars().all()
    return [
        {
            "id": str(u.id), "email": u.email, "full_name": u.full_name,
            "role": u.role.value, "is_active": u.is_active, "mfa_enabled": u.mfa_enabled,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.get("/audit-logs")
async def get_audit_logs(
    admin: AdminUser,
    db: DBSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, le=200),
    action: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
):
    """Get audit trail logs for compliance and security review."""
    filters = []
    if action:
        filters.append(AuditLog.action.ilike(f"%{action}%"))
    if risk_level:
        filters.append(AuditLog.risk_level == risk_level)

    from sqlalchemy import and_
    result = await db.execute(
        select(AuditLog)
        .where(and_(*filters))
        .order_by(AuditLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    logs = result.scalars().all()
    return [
        {
            "id": str(log.id), "user_id": str(log.user_id) if log.user_id else None,
            "action": log.action, "resource_type": log.resource_type,
            "ip_address": log.ip_address, "success": log.success,
            "risk_level": log.risk_level, "created_at": log.created_at.isoformat(),
        }
        for log in logs
    ]


@router.get("/ai-performance")
async def get_ai_performance(admin: AdminUser, db: DBSession):
    """Track AI model performance metrics."""
    from app.models.signal import SignalStatus

    result = await db.execute(
        select(AISignal.signal_type, func.count(), func.avg(AISignal.confidence_score))
        .group_by(AISignal.signal_type)
    )
    breakdown = {
        row[0].value: {"count": row[1], "avg_confidence": float(row[2] or 0)}
        for row in result.all()
    }

    approved = (await db.execute(
        select(func.count()).select_from(AISignal)
        .where(AISignal.status == SignalStatus.APPROVED)
    )).scalar()
    rejected = (await db.execute(
        select(func.count()).select_from(AISignal)
        .where(AISignal.status == SignalStatus.REJECTED)
    )).scalar()
    total = approved + rejected

    return {
        "signal_breakdown": breakdown,
        "human_decisions": {
            "approved": approved,
            "rejected": rejected,
            "approval_rate": round(approved / total * 100, 1) if total > 0 else 0,
        },
        "model_version": "1.0.0",
        "note": "Track model performance over time to detect drift",
    }
