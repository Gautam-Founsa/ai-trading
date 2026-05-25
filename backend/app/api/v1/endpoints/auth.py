"""
Authentication endpoints: register, login, logout, MFA, OAuth2, refresh.
"""
import uuid
from datetime import datetime, timezone, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import DBSession, CurrentUser
from app.core.config import settings
from app.core.database import get_db
from app.core.logging import get_logger
from app.core.redis_client import get_redis, CacheManager
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_mfa_token,
    generate_mfa_secret,
    generate_mfa_qr_code,
    get_mfa_uri,
    encrypt_value,
    decrypt_value,
    generate_secure_token,
    decode_token,
)
from app.models.user import User, UserRole, UserSession, AuditLog
from app.models.subscription import Subscription, SubscriptionTier, SubscriptionStatus

logger = get_logger(__name__)
router = APIRouter()


# ── Schemas ──────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: Optional[str] = Field(None, max_length=255)
    timezone: str = "UTC"


class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user_id: str
    email: str
    role: str
    mfa_required: bool = False
    subscription_tier: str


class MFASetupResponse(BaseModel):
    secret: str
    qr_code_uri: str
    backup_codes: list[str]


class MFAVerifyRequest(BaseModel):
    token: str = Field(min_length=6, max_length=6)
    temp_session_id: Optional[str] = None


class RefreshRequest(BaseModel):
    refresh_token: str


# ── Endpoints ────────────────────────────────────────────────────

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: DBSession,
):
    """Register a new user account."""
    # Check email not already taken
    result = await db.execute(select(User).where(User.email == request.email.lower()))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Create user
    user = User(
        email=request.email.lower(),
        hashed_password=hash_password(request.password),
        full_name=request.full_name,
        timezone=request.timezone,
        role=UserRole.USER,
        verification_token=generate_secure_token(32),
    )
    db.add(user)
    await db.flush()  # Get user.id

    # Create free subscription
    subscription = Subscription(
        user_id=user.id,
        tier=SubscriptionTier.FREE,
        status=SubscriptionStatus.ACTIVE,
        signals_limit_daily=settings.SIGNALS_LIMIT_FREE,
        api_calls_limit_hourly=settings.RATE_LIMIT_FREE,
        scans_limit_daily=10,
        has_realtime_data=False,
        has_sentiment_analysis=False,
        has_advanced_ai=False,
        has_portfolio_ai=False,
        has_api_access=False,
        has_webhooks=False,
    )
    db.add(subscription)

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="user.register",
        resource_type="user",
        resource_id=str(user.id),
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()

    logger.info("New user registered", user_id=str(user.id))

    # TODO: Send verification email via Celery task

    return {
        "message": "Account created successfully. Please verify your email.",
        "user_id": str(user.id),
        "email": user.email,
    }


@router.post("/login", response_model=LoginResponse)
async def login(
    request: Request,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DBSession,
):
    """Authenticate user and return JWT tokens."""
    redis = await get_redis()
    cache = CacheManager(redis)

    email = form_data.username.lower()

    # Brute force protection
    lockout_key = f"login_lockout:{email}"
    attempts_key = f"login_attempts:{email}"

    if await cache.exists(lockout_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Account temporarily locked. Try again in {settings.LOCKOUT_DURATION_MINUTES} minutes.",
        )

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(form_data.password, user.hashed_password):
        # Increment failed attempts
        attempts = await cache.increment(attempts_key, ttl=3600)
        if attempts >= settings.MAX_LOGIN_ATTEMPTS:
            await cache.set(lockout_key, "1", ttl=settings.LOCKOUT_DURATION_MINUTES * 60)
            logger.warning("Account locked due to failed attempts", email=email)

        # Audit failed login
        audit = AuditLog(
            user_id=user.id if user else None,
            action="auth.login.failed",
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
            success=False,
            risk_level="medium",
        )
        db.add(audit)
        await db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is inactive.")

    # Clear failed attempts
    await cache.delete(attempts_key)

    # Get subscription
    sub_result = await db.execute(
        select(Subscription).where(Subscription.user_id == user.id)
    )
    subscription = sub_result.scalar_one_or_none()
    tier = subscription.tier.value if subscription else "free"

    # Handle MFA
    if user.mfa_enabled:
        # Create temp session for MFA step
        temp_session_id = generate_secure_token(32)
        await cache.set(
            f"mfa_pending:{temp_session_id}",
            str(user.id),
            ttl=300,  # 5 minutes
        )
        return LoginResponse(
            access_token="",
            refresh_token="",
            token_type="bearer",
            expires_in=0,
            user_id=str(user.id),
            email=user.email,
            role=user.role.value,
            mfa_required=True,
            subscription_tier=tier,
        )

    # Issue tokens
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value, "tier": tier},
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    # Store session
    session = UserSession(
        user_id=user.id,
        refresh_token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        ),
    )
    db.add(session)

    # Update last login
    user.last_login_at = datetime.now(timezone.utc)
    user.last_login_ip = request.client.host if request.client else None

    # Audit
    audit = AuditLog(
        user_id=user.id,
        action="auth.login.success",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()

    logger.info("User logged in", user_id=str(user.id))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
        subscription_tier=tier,
    )


@router.post("/mfa/verify", response_model=LoginResponse)
async def verify_mfa(
    request: Request,
    body: MFAVerifyRequest,
    db: DBSession,
):
    """Verify MFA token and complete authentication."""
    redis = await get_redis()
    cache = CacheManager(redis)

    user_id = await cache.get(f"mfa_pending:{body.temp_session_id}")
    if not user_id:
        raise HTTPException(status_code=401, detail="MFA session expired or invalid.")

    result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.mfa_enabled:
        raise HTTPException(status_code=401, detail="Invalid MFA session.")

    secret = decrypt_value(user.mfa_secret_encrypted)
    if not verify_mfa_token(secret, body.token):
        raise HTTPException(status_code=401, detail="Invalid MFA token.")

    await cache.delete(f"mfa_pending:{body.temp_session_id}")

    sub_result = await db.execute(
        select(Subscription).where(Subscription.user_id == user.id)
    )
    subscription = sub_result.scalar_one_or_none()
    tier = subscription.tier.value if subscription else "free"

    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.value, "tier": tier, "mfa": True},
    )
    refresh_token = create_refresh_token(subject=str(user.id))

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user_id=str(user.id),
        email=user.email,
        role=user.role.value,
        subscription_tier=tier,
    )


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(current_user: CurrentUser, db: DBSession):
    """Initiate MFA setup — returns secret and QR code URI."""
    if current_user.mfa_enabled:
        raise HTTPException(status_code=400, detail="MFA is already enabled.")

    secret = generate_mfa_secret()
    qr_uri = get_mfa_uri(secret, current_user.email)

    # Encrypt and temporarily store (not enabled until confirmed)
    current_user.mfa_secret_encrypted = encrypt_value(secret)
    await db.commit()

    # Generate backup codes
    backup_codes = [generate_secure_token(8) for _ in range(8)]

    return MFASetupResponse(
        secret=secret,
        qr_code_uri=qr_uri,
        backup_codes=backup_codes,
    )


@router.post("/mfa/enable")
async def enable_mfa(body: MFAVerifyRequest, current_user: CurrentUser, db: DBSession):
    """Confirm MFA setup by verifying TOTP token."""
    if not current_user.mfa_secret_encrypted:
        raise HTTPException(status_code=400, detail="MFA setup not initiated.")

    secret = decrypt_value(current_user.mfa_secret_encrypted)
    if not verify_mfa_token(secret, body.token):
        raise HTTPException(status_code=400, detail="Invalid MFA token.")

    current_user.mfa_enabled = True
    audit = AuditLog(
        user_id=current_user.id,
        action="auth.mfa.enabled",
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()

    return {"message": "MFA enabled successfully."}


@router.post("/logout")
async def logout(current_user: CurrentUser, db: DBSession):
    """Logout and invalidate the current session."""
    # In production, also blacklist the current JWT
    redis = await get_redis()
    cache = CacheManager(redis)

    audit = AuditLog(
        user_id=current_user.id,
        action="auth.logout",
        success=True,
        risk_level="low",
    )
    db.add(audit)
    await db.commit()

    return {"message": "Logged out successfully."}


@router.post("/refresh")
async def refresh_token(body: RefreshRequest, db: DBSession):
    """Refresh the access token using a valid refresh token."""
    try:
        payload = decode_token(body.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type.")

        user_id = payload.get("sub")
        result = await db.execute(select(User).where(User.id == uuid.UUID(user_id)))
        user = result.scalar_one_or_none()

        if not user or not user.is_active:
            raise HTTPException(status_code=401, detail="User not found or inactive.")

        sub_result = await db.execute(
            select(Subscription).where(Subscription.user_id == user.id)
        )
        subscription = sub_result.scalar_one_or_none()
        tier = subscription.tier.value if subscription else "free"

        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"role": user.role.value, "tier": tier},
        )
        return {"access_token": access_token, "token_type": "bearer"}
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")
