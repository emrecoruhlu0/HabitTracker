import secrets
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import (
    BodyMeasurement,
    Entry,
    Habit,
    HabitLog,
    HabitScan,
    HabitToken,
)


def list_entries(
    db: Session, user_id: int, start: date | None = None, end: date | None = None
) -> list[Entry]:
    stmt = select(Entry).where(Entry.user_id == user_id)
    if start is not None:
        stmt = stmt.where(Entry.date >= start)
    if end is not None:
        stmt = stmt.where(Entry.date <= end)
    stmt = stmt.order_by(Entry.date)
    return list(db.scalars(stmt).all())


def get_entry(db: Session, user_id: int, day: date) -> Entry | None:
    return db.scalar(
        select(Entry).where(Entry.user_id == user_id, Entry.date == day)
    )


def upsert_entry(db: Session, user_id: int, day: date, sport: bool, creatine: bool) -> Entry:
    entry = get_entry(db, user_id, day)
    is_new = entry is None
    if is_new:
        entry = Entry(user_id=user_id, date=day, sport=sport, creatine=creatine)
    else:
        entry.sport = sport
        entry.creatine = creatine

    if entry.is_empty():
        if not is_new:
            db.delete(entry)
            db.commit()
        return Entry(user_id=user_id, date=day, sport=False, creatine=False)

    if is_new:
        db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def delete_entry(db: Session, user_id: int, day: date) -> bool:
    entry = get_entry(db, user_id, day)
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True


# --- Habits -----------------------------------------------------------------


def list_habits(db: Session, user_id: int, include_archived: bool = False) -> list[Habit]:
    stmt = select(Habit).where(Habit.user_id == user_id)
    if not include_archived:
        stmt = stmt.where(Habit.archived.is_(False))
    stmt = stmt.order_by(Habit.created_at, Habit.id)
    return list(db.scalars(stmt).all())


def get_habit(db: Session, user_id: int, habit_id: int) -> Habit | None:
    """Sahiplik kontrollü lookup — başkasının habit'i None döner."""
    return db.scalar(
        select(Habit).where(Habit.id == habit_id, Habit.user_id == user_id)
    )


def create_habit(
    db: Session, user_id: int, name: str, color: str, icon: str
) -> Habit:
    habit = Habit(user_id=user_id, name=name, color=color, icon=icon)
    db.add(habit)
    db.commit()
    db.refresh(habit)
    return habit


def update_habit(db: Session, habit: Habit, **fields: object) -> Habit:
    for key, value in fields.items():
        if value is not None:
            setattr(habit, key, value)
    db.commit()
    db.refresh(habit)
    return habit


def delete_habit(db: Session, habit: Habit) -> None:
    db.delete(habit)
    db.commit()


# --- Habit logs (günlük işaret) ---------------------------------------------


def list_habit_logs(
    db: Session, habit_id: int, start: date | None = None, end: date | None = None
) -> list[date]:
    stmt = select(HabitLog.date).where(HabitLog.habit_id == habit_id)
    if start is not None:
        stmt = stmt.where(HabitLog.date >= start)
    if end is not None:
        stmt = stmt.where(HabitLog.date <= end)
    stmt = stmt.order_by(HabitLog.date)
    return list(db.scalars(stmt).all())


def is_logged(db: Session, habit_id: int, day: date) -> bool:
    return db.scalar(
        select(HabitLog.id).where(
            HabitLog.habit_id == habit_id, HabitLog.date == day
        )
    ) is not None


def toggle_habit_log(db: Session, habit: Habit, day: date) -> bool:
    """O gün için işaret varsa kaldırır, yoksa ekler. Dönen: işaretli mi?"""
    log = db.scalar(
        select(HabitLog).where(
            HabitLog.habit_id == habit.id, HabitLog.date == day
        )
    )
    if log is not None:
        db.delete(log)
        db.commit()
        return False
    db.add(HabitLog(habit_id=habit.id, date=day))
    db.commit()
    return True


# --- Action token'lar (QR / ESP32) ------------------------------------------


# Karışmayan alfabe: 0/O, 1/I/L çıkarıldı — elle yazılıp okunabilsin diye.
_TOKEN_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_TOKEN_LENGTH = 4


def _generate_token(db: Session) -> str:
    """Çarpışmayan kısa bir kod üretir (örn. 'K7B2'). QR'ı küçük tutmak için kısa.

    Kullanılmayan bir kod bulana kadar dener; alan ~924k kombinasyon olduğu
    ve token sayısı az olduğu için ilk denemede bulması beklenir.
    """
    for _ in range(20):
        code = "".join(secrets.choice(_TOKEN_ALPHABET) for _ in range(_TOKEN_LENGTH))
        if db.scalar(select(HabitToken).where(HabitToken.token == code)) is None:
            return code
    raise RuntimeError("Benzersiz token üretilemedi")


def get_token_by_value(db: Session, token: str) -> Habit | None:
    """Geçerli bir token'ın bağlı olduğu habit'i döner (yoksa None)."""
    row = db.scalar(select(HabitToken).where(HabitToken.token == token))
    return row.habit if row is not None else None


def get_active_token(db: Session, habit_id: int) -> HabitToken | None:
    return db.scalar(
        select(HabitToken).where(HabitToken.habit_id == habit_id)
    )


def issue_token(db: Session, habit: Habit) -> HabitToken:
    """Habit için mevcut token'ı döndürür; yoksa üretir (idempotent)."""
    existing = get_active_token(db, habit.id)
    if existing is not None:
        return existing
    token = HabitToken(habit_id=habit.id, token=_generate_token(db))
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def rotate_token(db: Session, habit: Habit) -> HabitToken:
    """Eski token'ı iptal eder (siler) ve yenisini üretir (QR yenileme)."""
    revoke_token(db, habit)
    token = HabitToken(habit_id=habit.id, token=_generate_token(db))
    db.add(token)
    db.commit()
    db.refresh(token)
    return token


def revoke_token(db: Session, habit: Habit) -> bool:
    """Habit'in token'ını iptal eder (satırı siler). Token yoksa False."""
    existing = get_active_token(db, habit.id)
    if existing is None:
        return False
    db.delete(existing)
    db.commit()
    return True


# --- Okutma logları (append-only audit) -------------------------------------


def add_scan_log(
    db: Session, habit: Habit, day: date, source: str, resulted_done: bool
) -> HabitScan:
    """Bir QR/ESP32 okutmasını kalıcı olarak kaydeder. Asla silinmez."""
    scan = HabitScan(
        habit_id=habit.id, date=day, source=source, resulted_done=resulted_done
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan


def list_scan_logs(
    db: Session, habit_id: int, limit: int = 100
) -> list[HabitScan]:
    """Habit'in okutma loglarını en yeniden eskiye döner (varsayılan son 100)."""
    return list(
        db.scalars(
            select(HabitScan)
            .where(HabitScan.habit_id == habit_id)
            .order_by(HabitScan.created_at.desc(), HabitScan.id.desc())
            .limit(limit)
        )
    )


# --- Body measurements ------------------------------------------------------


def list_measurements(
    db: Session, user_id: int, start: date | None = None, end: date | None = None
) -> list[BodyMeasurement]:
    stmt = select(BodyMeasurement).where(BodyMeasurement.user_id == user_id)
    if start is not None:
        stmt = stmt.where(BodyMeasurement.date >= start)
    if end is not None:
        stmt = stmt.where(BodyMeasurement.date <= end)
    stmt = stmt.order_by(BodyMeasurement.date)
    return list(db.scalars(stmt).all())


def get_measurement(db: Session, user_id: int, day: date) -> BodyMeasurement | None:
    return db.scalar(
        select(BodyMeasurement).where(
            BodyMeasurement.user_id == user_id, BodyMeasurement.date == day
        )
    )


def upsert_measurement(
    db: Session, user_id: int, day: date, **fields: float | None
) -> BodyMeasurement | None:
    """Ölçüyü oluşturur/günceller. Tüm alanlar None ise siler ve None döner."""
    measurement = get_measurement(db, user_id, day)
    is_new = measurement is None
    if is_new:
        measurement = BodyMeasurement(user_id=user_id, date=day, **fields)
    else:
        for key, value in fields.items():
            setattr(measurement, key, value)

    if measurement.is_empty():
        if not is_new:
            db.delete(measurement)
            db.commit()
        return None

    if is_new:
        db.add(measurement)
    db.commit()
    db.refresh(measurement)
    return measurement


def delete_measurement(db: Session, user_id: int, day: date) -> bool:
    measurement = get_measurement(db, user_id, day)
    if measurement is None:
        return False
    db.delete(measurement)
    db.commit()
    return True
