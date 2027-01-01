from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.security import (
    DUMMY_HASH,
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from app.db.models import User, UserSession, utcnow
from app.db.session import get_db

router = APIRouter(prefix="/api/auth", tags=["auth"])

COOKIE_NAME = "refresh_token"
COOKIE_PATH = "/api/auth"  # le cookie n'est envoyé qu'aux routes d'authentification


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: str
    full_name: str
    role: str


class AuthOut(BaseModel):
    access_token: str
    user: UserOut


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _set_cookie(response: Response, raw_token: str) -> None:
    s = get_settings()
    response.set_cookie(
        COOKIE_NAME,
        raw_token,
        max_age=s.refresh_token_days * 86400,
        httponly=True,  # illisible par JavaScript : protège contre le vol par XSS
        secure=s.cookie_secure,  # True en HTTPS
        samesite="lax",
        path=COOKIE_PATH,
    )


def _open_session(db: Session, user: User, request: Request, response: Response) -> AuthOut:
    raw = new_refresh_token()
    db.add(
        UserSession(
            user_id=user.id,
            token_hash=hash_refresh_token(raw),
            user_agent=(request.headers.get("user-agent") or "")[:255],
            expires_at=utcnow() + timedelta(days=get_settings().refresh_token_days),
        )
    )
    db.commit()
    _set_cookie(response, raw)
    return AuthOut(access_token=create_access_token(user.id, user.role), user=UserOut.model_validate(user))


@router.post("/register", response_model=AuthOut, status_code=201)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    email = body.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Un compte existe déjà avec cet e-mail")
    user = User(email=email, full_name=body.full_name.strip(), password_hash=hash_password(body.password))
    db.add(user)
    db.commit()
    # Session ouverte automatiquement après l'inscription (besoin BF01)
    return _open_session(db, user, request, response)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok:
        raise HTTPException(status_code=401, detail="E-mail ou mot de passe incorrect")
    return _open_session(db, user, request, response)


@router.post("/refresh", response_model=AuthOut)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    """Appelé au chargement de la page : redonne un jeton d'accès si la session est encore valide."""
    raw = request.cookies.get(COOKIE_NAME)
    sess = db.scalar(select(UserSession).where(UserSession.token_hash == hash_refresh_token(raw))) if raw else None
    if not sess or sess.revoked or _aware(sess.expires_at) < utcnow():
        response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)
        raise HTTPException(status_code=401, detail="Session expirée")
    user = db.get(User, sess.user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Session expirée")
    # Session glissante : chaque usage repousse l'expiration
    sess.last_used_at = utcnow()
    sess.expires_at = utcnow() + timedelta(days=get_settings().refresh_token_days)
    db.commit()
    _set_cookie(response, raw)
    return AuthOut(access_token=create_access_token(user.id, user.role), user=UserOut.model_validate(user))


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    raw = request.cookies.get(COOKIE_NAME)
    if raw:
        sess = db.scalar(select(UserSession).where(UserSession.token_hash == hash_refresh_token(raw)))
        if sess:
            sess.revoked = True
            db.commit()
    response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
