from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr


class EntryBase(BaseModel):
    sport: bool = False
    creatine: bool = False


class EntryIn(EntryBase):
    pass


class EntryOut(EntryBase):
    model_config = ConfigDict(from_attributes=True)
    date: date


class StatsOut(BaseModel):
    creatine_streak: int = Field(..., description="Bugüne kadar ardışık kreatin günü")
    weekly_sport_streak: int = Field(..., description="Ardışık ≥3 spor/hafta sayısı")
    best_weekly_sport_streak: int = Field(..., description="Tüm zamanların rekoru")
    month_sport_total: int
    month_creatine_total: int


class BackupOut(BaseModel):
    bucket: str
    key: str
    url: str
    entry_count: int


# --- Habits -----------------------------------------------------------------


class HabitIn(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    color: str = Field(default="#4ade80", max_length=20)
    icon: str = Field(default="✅", max_length=8)


class HabitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    color: str | None = Field(default=None, max_length=20)
    icon: str | None = Field(default=None, max_length=8)
    archived: bool | None = None


class HabitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    color: str
    icon: str
    archived: bool
    done_today: bool = False
    streak: int = 0


class HabitTokenOut(BaseModel):
    token: str
    url: str


class HabitLogResult(BaseModel):
    date: date
    done: bool


class ActionResultOut(BaseModel):
    habit: str
    date: date
    done: bool


class HabitScanOut(BaseModel):
    """Tek bir QR/ESP32 okutma kaydı (append-only audit)."""

    model_config = ConfigDict(from_attributes=True)
    date: date
    source: str = Field(..., description="browser (QR) veya esp32")
    resulted_done: bool = Field(
        ..., description="True=bu okutmayla işaretlendi, False=işaret kaldırıldı"
    )
    created_at: datetime


# --- Body measurements ------------------------------------------------------


class MeasurementIn(BaseModel):
    weight_kg: float | None = None
    waist_cm: float | None = None
    chest_cm: float | None = None
    arm_cm: float | None = None
    body_fat_pct: float | None = None


class MeasurementOut(MeasurementIn):
    model_config = ConfigDict(from_attributes=True)
    date: date
