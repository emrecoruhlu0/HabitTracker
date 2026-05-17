from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Entry


def list_entries(db: Session, start: date | None = None, end: date | None = None) -> list[Entry]:
    stmt = select(Entry)
    if start is not None:
        stmt = stmt.where(Entry.date >= start)
    if end is not None:
        stmt = stmt.where(Entry.date <= end)
    stmt = stmt.order_by(Entry.date)
    return list(db.scalars(stmt).all())


def get_entry(db: Session, day: date) -> Entry | None:
    return db.get(Entry, day)


def upsert_entry(db: Session, day: date, sport: bool, creatine: bool) -> Entry:
    entry = db.get(Entry, day)
    is_new = entry is None
    if is_new:
        entry = Entry(date=day, sport=sport, creatine=creatine)
    else:
        entry.sport = sport
        entry.creatine = creatine

    if entry.is_empty():
        if not is_new:
            db.delete(entry)
            db.commit()
        return Entry(date=day, sport=False, creatine=False)

    if is_new:
        db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def delete_entry(db: Session, day: date) -> bool:
    entry = db.get(Entry, day)
    if entry is None:
        return False
    db.delete(entry)
    db.commit()
    return True
