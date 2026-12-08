from fastapi import HTTPException
from sqlalchemy.orm import Session

import app.models as models


FIELDS = ("full_name", "email", "university", "degree", "role", "github", "linkedin")


def _text(value):
    return (value or "").strip() if isinstance(value, str) else ""


def get_profile(user_id: int, db: Session):
    """Profile for the Profile page.

    The name and email are filled in automatically from the Sign up details
    (users.name / users.email) when the Profile has none yet, so a new
    student does not have to type them again (ASSUMPTIONS I31). Nothing is
    saved here; the Profile row is only written when the student clicks Save.
    """
    profile = db.query(models.Profile).filter(models.Profile.user_id == user_id).first()
    user = db.query(models.User).filter(models.User.id == user_id).first()

    data = {"user_id": user_id}
    for field in FIELDS:
        data[field] = _text(getattr(profile, field, "")) if profile else ""

    if user:
        data["full_name"] = data["full_name"] or _text(user.name)
        data["email"] = data["email"] or _text(user.email)

    return data


def save_profile(user_id: int, data, db: Session):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = db.query(models.Profile).filter(models.Profile.user_id == user_id).first()

    if not profile:
        profile = models.Profile(user_id=user_id)
        db.add(profile)

    profile.full_name = data.full_name or user.name
    profile.email = data.email or user.email
    profile.university = data.university
    profile.degree = data.degree
    profile.role = data.role
    profile.github = data.github
    profile.linkedin = data.linkedin

    db.commit()
    return {"message": "Profile saved successfully"}