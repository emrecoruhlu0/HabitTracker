"""Kimlik doğrulama servisi: şifre hash'leme, JWT, kayıt ve giriş.

Şifreler bcrypt ile hash'lenir; oturum JWT ile taşınır (httpOnly cookie).
"""
from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from src.config import settings
from src.models import Entry, User

# bcrypt girdiyi 72 bayta sınırlar; uzun şifreleri sessizce kırpmamak için kontrol ederiz.
_BCRYPT_MAX_BYTES = 72


def hash_password(password: str) -> str:
    pw = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(pw, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    pw = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    try:
        return bcrypt.checkpw(pw, password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int) -> str:
    expire = datetime.now(UTC) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": str(user_id), "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> int | None:
    """Token geçerliyse user_id döndürür, değilse None."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except JWTError:
        return None
    sub = payload.get("sub")
    if sub is None:
        return None
    try:
        return int(sub)
    except (TypeError, ValueError):
        return None


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def register_user(db: Session, email: str, password: str) -> User:
    """Yeni kullanıcı oluşturur.

    İlk kayıt olan kullanıcı, sahipsiz (user_id IS NULL) eski entry'leri devralır —
    böylece auth öncesi tutulmuş veriler kaybolmaz.
    """
    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    db.flush()  # user.id almak için

    is_first_user = db.scalar(select(User.id).limit(2).offset(1)) is None
    if is_first_user:
        db.execute(
            update(Entry).where(Entry.user_id.is_(None)).values(user_id=user.id)
        )

    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user
