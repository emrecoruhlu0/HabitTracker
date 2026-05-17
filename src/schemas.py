from datetime import date

from pydantic import BaseModel, ConfigDict, Field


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
