"""Auth router: login, token issuance, user profile, registration."""

from datetime import datetime, timedelta, timezone
import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import (
    create_access_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.config import get_settings
from app.db.base import get_db
from app.models.models import AuditLog, PasswordResetToken, Role, User, UserInvitation
from app.schemas.schemas import LoginRequest, Token, UserCreate, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


class ProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=255)
    email: str = Field(min_length=5, max_length=255)


class InvitationAccept(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    username: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)


class PasswordResetComplete(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=8, max_length=128)


@router.post("/token", response_model=Token)
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(
        data={"sub": user.username, "role": user.role.value if hasattr(user.role, "value") else str(user.role)}
    )
    return Token(access_token=token, token_type="bearer")


@router.post("/login", response_model=dict)
def login_json(
    body: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
        )
    token = create_access_token(
        data={"sub": user.username, "role": user.role.value if hasattr(user.role, "value") else str(user.role)}
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role.value if hasattr(user.role, "value") else str(user.role),
            "email": user.email,
        },
    }


@router.post("/register", response_model=UserOut)
def register(
    user_in: UserCreate,
    db: Annotated[Session, Depends(get_db)],
):
    existing = db.query(User).filter(
        (User.username == user_in.username) | (User.email == user_in.email)
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username or email already registered")

    # Public sign-up cannot grant staff or professor permissions. Those accounts
    # must be created through a professor-managed invitation flow.
    if user_in.role != Role.student.value:
        raise HTTPException(status_code=403, detail="Staff accounts require an invitation")

    user = User(
        username=user_in.username,
        email=user_in.email,
        full_name=user_in.full_name,
        role=Role(user_in.role),
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/me", response_model=UserOut)
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user


@router.patch("/me", response_model=UserOut)
def update_me(
    body: ProfileUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
        raise HTTPException(status_code=422, detail="Enter a valid email address")
    duplicate = db.query(User).filter(User.email == email, User.id != current_user.id).first()
    if duplicate:
        raise HTTPException(status_code=409, detail="That email address is already in use")
    current_user.full_name = body.full_name.strip()
    current_user.email = email
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/invitations/{token}")
def get_invitation(
    token: str,
    db: Annotated[Session, Depends(get_db)],
):
    invite = db.query(UserInvitation).filter(UserInvitation.token_hash == hashlib.sha256(token.encode()).hexdigest()).first()
    if not invite or invite.accepted_at:
        raise HTTPException(status_code=404, detail="This invitation is invalid or already used")
    expiry = invite.expires_at.replace(tzinfo=timezone.utc) if invite.expires_at.tzinfo is None else invite.expires_at
    if datetime.now(timezone.utc) > expiry:
        raise HTTPException(status_code=410, detail="This invitation has expired")
    return {"email": invite.email, "full_name": invite.full_name, "role": invite.role.value, "expires_at": invite.expires_at}


@router.post("/invitations/accept")
def accept_invitation(
    body: InvitationAccept,
    db: Annotated[Session, Depends(get_db)],
):
    token_hash = hashlib.sha256(body.token.encode()).hexdigest()
    invite = db.query(UserInvitation).filter(UserInvitation.token_hash == token_hash).first()
    if not invite or invite.accepted_at:
        raise HTTPException(status_code=404, detail="This invitation is invalid or already used")
    expiry = invite.expires_at.replace(tzinfo=timezone.utc) if invite.expires_at.tzinfo is None else invite.expires_at
    if datetime.now(timezone.utc) > expiry:
        raise HTTPException(status_code=410, detail="This invitation has expired")
    if db.query(User).filter((User.email == invite.email) | (User.username == body.username)).first():
        raise HTTPException(status_code=409, detail="That email or username already has an account")
    user = User(username=body.username, email=invite.email, full_name=invite.full_name,
                role=invite.role, hashed_password=get_password_hash(body.password))
    db.add(user)
    invite.accepted_at = datetime.now(timezone.utc)
    db.flush()
    db.add(AuditLog(user_id=user.id, action="accept_invitation", entity_type="user", entity_id=user.id,
                    new_value={"role": invite.role.value}))
    db.commit()
    db.refresh(user)
    token = create_access_token(data={"sub": user.username, "role": user.role.value})
    return {"access_token": token, "token_type": "bearer", "user": {
        "id": user.id, "username": user.username, "email": user.email,
        "full_name": user.full_name, "role": user.role.value,
    }}


def _get_valid_reset(db: Session, raw_token: str) -> PasswordResetToken:
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    reset = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash,
                                                PasswordResetToken.used_at.is_(None)).first()
    if not reset:
        raise HTTPException(status_code=404, detail="This password reset link is invalid or already used")
    expiry = reset.expires_at.replace(tzinfo=timezone.utc) if reset.expires_at.tzinfo is None else reset.expires_at
    if datetime.now(timezone.utc) > expiry:
        raise HTTPException(status_code=410, detail="This password reset link has expired")
    return reset


@router.get("/password-resets/{token}")
def inspect_password_reset(token: str, db: Annotated[Session, Depends(get_db)]):
    reset = _get_valid_reset(db, token)
    user = db.query(User).filter(User.id == reset.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"username": user.username, "full_name": user.full_name, "expires_at": reset.expires_at}


@router.post("/password-resets/complete")
def complete_password_reset(body: PasswordResetComplete, db: Annotated[Session, Depends(get_db)]):
    reset = _get_valid_reset(db, body.token)
    user = db.query(User).filter(User.id == reset.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Account not found")
    user.hashed_password = get_password_hash(body.password)
    reset.used_at = datetime.now(timezone.utc)
    db.add(AuditLog(user_id=reset.created_by, action="complete_password_reset", entity_type="user",
                    entity_id=user.id, new_value={"completed_by_user": user.username}))
    db.commit()
    return {"status": "password_updated", "username": user.username}
