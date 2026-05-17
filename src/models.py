from datetime import date as date_type

from sqlalchemy import Boolean, Date
from sqlalchemy.orm import Mapped, mapped_column

from src.db import Base


class Entry(Base):
    __tablename__ = "entries"

    date: Mapped[date_type] = mapped_column(Date, primary_key=True)
    sport: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    creatine: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    def is_empty(self) -> bool:
        return not self.sport and not self.creatine
