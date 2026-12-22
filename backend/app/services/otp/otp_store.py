from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.exceptions import AuthServiceError
from app.core.security import password_context
from app.db.models.otp_code import OtpCode
from app.db.models.user import User
from app.services.otp import otp_policy
from service_constants import OTP_MAX_ATTEMPTS, OTP_WINDOW


def invalidate_otps(db: Session, user_id, purpose: str, now: datetime) -> None:
    db.execute(
        update(OtpCode)
        .where(
            OtpCode.user_id == user_id,
            OtpCode.purpose == purpose,
            OtpCode.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )


def issue_otp(
    db: Session,
    user: User,
    purpose: str,
    *,
    now: datetime,
    code: str | None = None,
) -> str:
    invalidate_otps(db, user.id, purpose, now)
    raw = code if code is not None else otp_policy.generate_otp()
    db.add(
        OtpCode(
            user_id=user.id,
            purpose=purpose,
            otp_hash=password_context.hash(raw),
            expires_at=now + OTP_WINDOW,
            attempts=0,
        )
    )
    db.flush()
    return raw


def verify_otp_code(db: Session, user: User, otp: str, *, now: datetime) -> OtpCode:
    records = db.scalars(
        select(OtpCode)
        .where(OtpCode.user_id == user.id, OtpCode.consumed_at.is_(None))
        .order_by(OtpCode.created_at.desc())
    ).all()
    if not records:
        raise AuthServiceError("Invalid or expired verification code.", 400)

    valid = []
    for record in records:
        if otp_policy.as_utc(record.expires_at) <= now:
            record.consumed_at = now
        else:
            valid.append(record)
    if not valid:
        db.commit()
        raise AuthServiceError("Invalid or expired verification code.", 400)

    matched = next(
        (record for record in valid if password_context.verify(otp, record.otp_hash)),
        None,
    )
    if matched is None:
        for record in valid:
            record.attempts = (record.attempts or 0) + 1
            if record.attempts >= OTP_MAX_ATTEMPTS:
                record.consumed_at = now
        db.commit()
        raise AuthServiceError("Invalid or expired verification code.", 400)

    matched.consumed_at = now
    db.flush()
    return matched
