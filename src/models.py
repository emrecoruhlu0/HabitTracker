from datetime import UTC, datetime
from datetime import date as date_type

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    entries: Mapped[list["Entry"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    habits: Mapped[list["Habit"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    measurements: Mapped[list["BodyMeasurement"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class Entry(Base):
    __tablename__ = "entries"
    # (user_id, date) benzersizliği — kullanıcı başına gün tekildir.
    # user_id nullable: auth öncesi yazılmış "sahipsiz" eski kayıtlar, ilk
    # kullanıcı kaydında devralınana kadar NULL kalabilir (bkz. auth.register_user).
    __table_args__ = (UniqueConstraint("user_id", "date", name="ux_entries_user_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=True
    )
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    sport: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    creatine: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="entries")

    def is_empty(self) -> bool:
        return not self.sport and not self.creatine


class Habit(Base):
    """Kullanıcının kendi tanımladığı alışkanlık (örn. 'Su içtim', 'Vitamin').

    Yerleşik spor/creatine takibinden (bkz. Entry) ayrıdır; QR / ESP32 ile
    işaretlenen, özelleştirilebilir alışkanlıklar burada tutulur.
    """

    __tablename__ = "habits"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    color: Mapped[str] = mapped_column(String(20), default="#4ade80", nullable=False)
    icon: Mapped[str] = mapped_column(String(8), default="✅", nullable=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="habits")
    logs: Mapped[list["HabitLog"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan"
    )
    token: Mapped["HabitToken | None"] = relationship(
        back_populates="habit", cascade="all, delete-orphan", uselist=False
    )
    scans: Mapped[list["HabitScan"]] = relationship(
        back_populates="habit", cascade="all, delete-orphan"
    )


class HabitLog(Base):
    """Bir alışkanlığın belirli bir günde yapıldığı kaydı.

    Satırın *varlığı* o gün yapıldı demektir; boş satır tutulmaz (toggle ile
    var/yok). Entry'nin "boşsa sil" deseniyle tutarlı.
    """

    __tablename__ = "habit_logs"
    __table_args__ = (
        UniqueConstraint("habit_id", "date", name="ux_habit_logs_habit_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(
        ForeignKey("habits.id", ondelete="CASCADE"), index=True, nullable=False
    )
    date: Mapped[date_type] = mapped_column(Date, nullable=False)

    habit: Mapped["Habit"] = relationship(back_populates="logs")


class HabitToken(Base):
    """Bir alışkanlığa bağlı, dar yetkili opaque action token.

    Sadece bağlı olduğu habit'i o gün toggle eder; hesaba erişim vermez.
    Süresizdir. Habit başına tek satır (unique habit_id) — iptal/yenileme satırı
    siler. QR ve ESP32 aynı token'ı kullanır.
    """

    __tablename__ = "habit_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(
        ForeignKey("habits.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    token: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    habit: Mapped["Habit"] = relationship(back_populates="token")


class HabitScan(Base):
    """Bir QR / ESP32 okutma olayının kalıcı (append-only) kaydı.

    HabitLog toggle ile silinebildiği için "okuttum mu, yanlışlıkla geri mi
    aldım?" sorusuna cevap veremez. Bu tablo *her* okutmayı zaman damgasıyla
    ayrı tutar; asla silinmez (habit silinince CASCADE hariç). Toggle sonucunu
    (resulted_done) de saklar: True = bu okutmayla işaretlendi, False = işaret
    kaldırıldı.
    """

    __tablename__ = "habit_scans"

    id: Mapped[int] = mapped_column(primary_key=True)
    habit_id: Mapped[int] = mapped_column(
        ForeignKey("habits.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Okutmanın hedeflediği gün (genelde bugün) — toggle bu güne uygulanır.
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    # "browser" (QR tarayıcıyla okutuldu) veya "esp32" (makine/JSON API).
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    # Bu okutma sonrası gün işaretli mi kaldı? True=işaretlendi, False=kaldırıldı.
    resulted_done: Mapped[bool] = mapped_column(Boolean, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

    habit: Mapped["Habit"] = relationship(back_populates="scans")


class BodyMeasurement(Base):
    """Vücut ölçüsü kaydı — kullanıcı başına gün tekildir. Alanlar opsiyonel."""

    __tablename__ = "body_measurements"
    __table_args__ = (
        UniqueConstraint("user_id", "date", name="ux_measure_user_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    date: Mapped[date_type] = mapped_column(Date, nullable=False)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    waist_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    chest_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    arm_cm: Mapped[float | None] = mapped_column(Float, nullable=True)
    body_fat_pct: Mapped[float | None] = mapped_column(Float, nullable=True)

    user: Mapped["User"] = relationship(back_populates="measurements")

    def is_empty(self) -> bool:
        return all(
            v is None
            for v in (
                self.weight_kg,
                self.waist_cm,
                self.chest_cm,
                self.arm_cm,
                self.body_fat_pct,
            )
        )
