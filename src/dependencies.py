"""FastAPI dependency'leri — oturum çözümleme."""
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.db import get_db
from src.models import Habit, User
from src.services import auth as auth_service
from src.services import repository as repo

COOKIE_NAME = "access_token"

_credentials_exc = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Oturum gerekli",
)


def get_current_user(
    access_token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> User:
    if not access_token:
        raise _credentials_exc
    user_id = auth_service.decode_token(access_token)
    if user_id is None:
        raise _credentials_exc
    user = db.get(User, user_id)
    if user is None:
        raise _credentials_exc
    return user


def get_habit_by_token(token: str, db: Session = Depends(get_db)) -> Habit:
    """Dar yetkili action token'ı habit'e çözer. Hesap kimliği OKUMAZ.

    QR ve ESP32 senaryolarında kullanılır; oturum/cookie gerektirmez.
    """
    # Kodlar büyük harf üretilir; elle 'jk82' yazılsa da bulunsun diye normalize et.
    habit = repo.get_token_by_value(db, token.upper())
    if habit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Geçersiz veya iptal edilmiş bağlantı",
        )
    return habit
