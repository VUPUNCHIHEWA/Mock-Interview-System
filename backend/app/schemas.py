import re

from pydantic import BaseModel, field_validator

# ---------------------------------------------------------------------------
# Input validation for every form the app sends to the backend
# (form validation review, 30 Nov 2026 - ASSUMPTIONS J1-J6).
#
# The frontend checks the same rules first so the student gets a quick
# message, but the backend must check again because a request can be sent
# without the frontend (e.g. with Postman). A failed check returns
# 422 with a short, readable message.
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
PHONE_RE = re.compile(r"^\+?[0-9 ()\-]{7,20}$")
GITHUB_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}$")
OTP_RE = re.compile(r"^\d{6}$")

MAX_NAME = 100
MAX_EMAIL = 254          # longest valid email address (RFC 5321)
MIN_PASSWORD = 8         # same as MIN_PASSWORD_LENGTH in auth_service.py / Signup.jsx
MAX_PASSWORD = 72        # bcrypt only uses the first 72 bytes
MAX_SHORT_TEXT = 255
MAX_LONG_TEXT = 3000


def _clean(value):
    """Trim spaces; turn None into an empty string."""
    return (value or "").strip()


def normalise_email(value: str) -> str:
    """Trim and lower-case an email address, then check its format."""
    email = _clean(value).lower()
    if not email:
        raise ValueError("Please enter your email address.")
    if len(email) > MAX_EMAIL or not EMAIL_RE.match(email):
        raise ValueError("Please enter a valid email address.")
    return email


def _optional_email(value):
    email = _clean(value).lower()
    if not email:
        return ""
    if len(email) > MAX_EMAIL or not EMAIL_RE.match(email):
        raise ValueError("Please enter a valid email address.")
    return email


def _max_len(value, limit, label):
    text = _clean(value)
    if len(text) > limit:
        raise ValueError(f"{label} must be {limit} characters or fewer.")
    return text


def _github_username(value):
    text = _clean(value)
    if text and not GITHUB_RE.match(text):
        raise ValueError("Please enter a valid GitHub username (letters, numbers and single hyphens, up to 39 characters).")
    return text


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class UserCreate(BaseModel):
    name: str
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str
    target_role: str | None = None
    experience_level: str | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v):
        name = _clean(v)
        if not name:
            raise ValueError("Please enter your full name.")
        if len(name) > MAX_NAME:
            raise ValueError(f"Name must be {MAX_NAME} characters or fewer.")
        return name

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return normalise_email(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v):
        v = v or ""
        if len(v) < MIN_PASSWORD:
            raise ValueError(f"Password must be at least {MIN_PASSWORD} characters.")
        if len(v.encode("utf-8")) > MAX_PASSWORD:
            raise ValueError(f"Password must be {MAX_PASSWORD} characters or fewer.")
        return v


class LoginRequest(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return normalise_email(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v):
        if not v:
            raise ValueError("Please enter your password.")
        return v


class OTPVerifyRequest(BaseModel):
    email: str
    otp: str

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return normalise_email(v)

    @field_validator("otp")
    @classmethod
    def check_otp(cls, v):
        code = _clean(v)
        if not OTP_RE.match(code):
            raise ValueError("The code must be exactly 6 digits.")
        return code


class EmailRequest(BaseModel):
    email: str

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return normalise_email(v)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
class ProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    email: str | None = None
    university: str | None = None
    degree: str | None = None
    role: str | None = None
    github: str | None = None
    linkedin: str | None = None

    @field_validator("full_name")
    @classmethod
    def check_name(cls, v):
        return _max_len(v, MAX_NAME, "Full name")

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return _optional_email(v)

    @field_validator("university", "degree", "role")
    @classmethod
    def check_text(cls, v, info):
        label = {"university": "University", "degree": "Degree programme", "role": "Role"}[info.field_name]
        return _max_len(v, MAX_SHORT_TEXT, label)

    @field_validator("github")
    @classmethod
    def check_github(cls, v):
        return _github_username(v)

    @field_validator("linkedin")
    @classmethod
    def check_linkedin(cls, v):
        url = _max_len(v, MAX_SHORT_TEXT, "LinkedIn URL")
        if url and not re.match(r"^(https?://)?([a-z0-9-]+\.)*linkedin\.com/\S*$", url, re.IGNORECASE):
            raise ValueError("Please enter a LinkedIn profile link, e.g. https://linkedin.com/in/your-name")
        return url


# ---------------------------------------------------------------------------
# CV builder (supporting feature)
# ---------------------------------------------------------------------------
class CVSaveRequest(BaseModel):
    user_id: int | None = None
    full_name: str | None = ""
    role: str | None = ""
    email: str | None = ""
    phone: str | None = ""
    summary: str | None = ""
    education: str | None = ""
    skills: str | None = ""
    certifications: str | None = ""
    publications: str | None = ""
    github_username: str | None = ""

    @field_validator("full_name")
    @classmethod
    def check_name(cls, v):
        return _max_len(v, MAX_NAME, "Full name")

    @field_validator("role")
    @classmethod
    def check_role(cls, v):
        return _max_len(v, MAX_SHORT_TEXT, "Professional title")

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        return _optional_email(v)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v):
        phone = _clean(v)
        if phone and not PHONE_RE.match(phone):
            raise ValueError("Please enter a valid phone number (7-20 digits; +, spaces, brackets and hyphens allowed).")
        return phone

    @field_validator("summary", "education", "skills", "certifications", "publications")
    @classmethod
    def check_long_text(cls, v, info):
        return _max_len(v, MAX_LONG_TEXT, info.field_name.capitalize())

    @field_validator("github_username")
    @classmethod
    def check_github(cls, v):
        return _github_username(v)