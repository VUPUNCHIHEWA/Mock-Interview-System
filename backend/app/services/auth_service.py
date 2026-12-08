from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

import app.models as models
from app.core.security import create_access_token, hash_password, verify_password
from app.services.email_service import send_otp_email
from app.services.otp_service import generate_otp

# Minimum password length for new accounts (UI redesign, 2026-10-17).
# Must match MIN_PASSWORD_LENGTH in frontend/src/pages/Signup.jsx.
# Only checked at sign up, so existing accounts can still log in.
# (The check itself is in schemas.SignupRequest since 30 Nov 2026.)
MIN_PASSWORD_LENGTH = 8

# Verification code rules (form validation review, 30 Nov 2026 - ASSUMPTIONS J3)
OTP_VALID_MINUTES = 10       # a code works for 10 minutes
OTP_MAX_ATTEMPTS = 5         # after 5 wrong tries the code is cancelled
OTP_RESEND_WAIT_SECONDS = 30 # same wait as the "Resend code" timer on the page

# One message for "no such email" and "wrong password", so the login form
# does not tell strangers which emails have an account (ASSUMPTIONS J4).
LOGIN_FAILED = "Incorrect email or password."


def _now():
    return datetime.utcnow()


def find_user_by_email(db: Session, email: str):
    """Emails are compared without caring about capital letters, so
    'Kasun@Gmail.com' and 'kasun@gmail.com' are the same account. Older
    accounts saved with capitals still match (ASSUMPTIONS J2)."""
    return db.query(models.User).filter(func.lower(models.User.email) == email.lower()).first()


def _issue_otp(user):
    """Create a new code for this user and restart its timer and tries."""
    otp = generate_otp()
    user.otp = otp
    user.otp_expiry = _now() + timedelta(minutes=OTP_VALID_MINUTES)
    user.otp_attempts = 0
    return otp


def _seconds_since_last_code(user):
    if not user.otp_expiry:
        return None
    issued_at = user.otp_expiry - timedelta(minutes=OTP_VALID_MINUTES)
    return (_now() - issued_at).total_seconds()


async def _send(email, otp):
    try:
        await send_otp_email(email, otp)
    except Exception as e:
        print("Email sending failed:", e)


async def signup_user(data, db: Session):
    # name / email / password are already checked and cleaned by
    # schemas.SignupRequest (email is trimmed and lower-cased).
    existing = find_user_by_email(db, data.email)

    if existing:
        if existing.is_verified:
            raise HTTPException(status_code=400, detail="This email is already registered. Please log in.")

        since = _seconds_since_last_code(existing)
        if since is not None and since < OTP_RESEND_WAIT_SECONDS:
            wait = int(OTP_RESEND_WAIT_SECONDS - since) + 1
            raise HTTPException(status_code=429, detail=f"A code was sent just now. Please wait {wait} seconds and try again.")

        existing.name = data.name
        existing.password = hash_password(data.password)
        otp = _issue_otp(existing)

        profile = db.query(models.SignupProfile).filter(models.SignupProfile.user_id == existing.id).first()
        if profile:
            profile.target_role = data.target_role
            profile.experience_level = data.experience_level
        else:
            db.add(
                models.SignupProfile(
                    user_id=existing.id,
                    target_role=data.target_role,
                    experience_level=data.experience_level,
                )
            )

        db.commit()
        await _send(existing.email, otp)
        return {"message": "Account already exists but is not verified. OTP resent to email."}

    user = models.User(
        name=data.name,
        email=data.email,
        password=hash_password(data.password),
        is_verified=False,
    )
    otp = _issue_otp(user)

    db.add(user)
    db.commit()
    db.refresh(user)

    signup_profile = models.SignupProfile(
        user_id=user.id,
        target_role=data.target_role,
        experience_level=data.experience_level,
    )
    db.add(signup_profile)
    db.commit()

    await _send(data.email, otp)
    return {"message": "OTP sent to email"}


def verify_user_otp(data, db: Session):
    user = find_user_by_email(db, data.email)

    if not user:
        raise HTTPException(status_code=404, detail="No account was found for this email. Please sign up first.")

    # Already verified: refuse instead of answering "success". Before
    # 1 Dec 2026 this returned success for ANY code, so an old or wrong code
    # looked like it still worked (ASSUMPTIONS J7).
    if user.is_verified:
        raise HTTPException(status_code=400, detail="This account is already verified. Please log in.")

    if not user.otp:
        raise HTTPException(status_code=400, detail="This code is no longer valid. Please request a new code.")

    # Older codes (created before 30 Nov 2026) have no expiry time saved;
    # they are treated as expired so the student requests a fresh one.
    if not user.otp_expiry or _now() > user.otp_expiry:
        user.otp = None
        db.commit()
        raise HTTPException(status_code=400, detail="This code has expired. Please request a new code.")

    if user.otp != data.otp:
        user.otp_attempts = (user.otp_attempts or 0) + 1
        left = OTP_MAX_ATTEMPTS - user.otp_attempts
        if left <= 0:
            user.otp = None
            db.commit()
            raise HTTPException(status_code=400, detail="Too many wrong codes. Please request a new code.")
        db.commit()
        raise HTTPException(
            status_code=400,
            detail=f"That code is not correct. {left} {'try' if left == 1 else 'tries'} left.",
        )

    user.is_verified = True
    user.otp = None
    user.otp_expiry = None
    user.otp_attempts = 0
    db.commit()

    return {"message": "Account verified successfully"}


def login_user(data, db: Session):
    user = find_user_by_email(db, data.email)

    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=400, detail=LOGIN_FAILED)

    if not user.is_verified:
        raise HTTPException(status_code=400, detail="Please verify your email first")

    token = create_access_token({"user_id": user.id})

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
        },
    }


async def resend_otp(data, db: Session):
    user = find_user_by_email(db, data.email)

    if not user:
        raise HTTPException(status_code=404, detail="No account was found for this email. Please sign up first.")

    if user.is_verified:
        raise HTTPException(status_code=400, detail="This email is already verified. Please log in.")

    since = _seconds_since_last_code(user)
    if since is not None and since < OTP_RESEND_WAIT_SECONDS:
        wait = int(OTP_RESEND_WAIT_SECONDS - since) + 1
        raise HTTPException(status_code=429, detail=f"Please wait {wait} seconds before asking for a new code.")

    otp = _issue_otp(user)
    db.commit()
    await _send(user.email, otp)

    return {"message": "New OTP sent"}