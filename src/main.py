import io
from contextlib import asynccontextmanager
from datetime import date as date_type
from html import escape

import qrcode
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session

from src.config import settings
from src.db import get_db, init_db
from src.dependencies import COOKIE_NAME, get_current_user, get_habit_by_token
from src.models import Habit, User
from src.schemas import (
    ActionResultOut,
    BackupOut,
    EntryIn,
    EntryOut,
    HabitIn,
    HabitLogResult,
    HabitOut,
    HabitScanOut,
    HabitTokenOut,
    HabitUpdate,
    MeasurementIn,
    MeasurementOut,
    StatsOut,
    UserLogin,
    UserOut,
    UserRegister,
)
from src.services import auth as auth_service
from src.services import backup as backup_service
from src.services import repository as repo
from src.services.stats import build_stats, habit_current_streak
from src.telemetry import setup_tracing


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="SporKreatin Takip", version="0.2.0", lifespan=lifespan)
templates = Jinja2Templates(directory="src/templates")

setup_tracing(app)
Instrumentator().instrument(app).expose(app)


def _set_auth_cookie(response: Response, user_id: int) -> None:
    token = auth_service.create_access_token(user_id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# --- Auth -------------------------------------------------------------------


@app.post("/auth/register", response_model=UserOut, status_code=201)
def register(
    body: UserRegister, response: Response, db: Session = Depends(get_db)
) -> UserOut:
    if auth_service.get_user_by_email(db, body.email) is not None:
        raise HTTPException(status_code=400, detail="Bu email zaten kayıtlı")
    user = auth_service.register_user(db, body.email, body.password)
    _set_auth_cookie(response, user.id)
    return UserOut.model_validate(user)


@app.post("/auth/login", response_model=UserOut)
def login(
    body: UserLogin, response: Response, db: Session = Depends(get_db)
) -> UserOut:
    user = auth_service.authenticate(db, body.email, body.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Email veya şifre hatalı"
        )
    _set_auth_cookie(response, user.id)
    return UserOut.model_validate(user)


@app.post("/auth/logout", status_code=204)
def logout(response: Response) -> None:
    response.delete_cookie(key=COOKIE_NAME, path="/")


@app.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


# --- App --------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
def index(request: Request) -> HTMLResponse:
    # Veriler artık client tarafında oturum açıldıktan sonra fetch edilir.
    return templates.TemplateResponse(request, "index.html", {"entries": []})


@app.get("/entries", response_model=list[EntryOut])
def list_entries(
    from_: date_type | None = None,
    to: date_type | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EntryOut]:
    entries = repo.list_entries(db, user.id, start=from_, end=to)
    return [EntryOut.model_validate(e) for e in entries]


@app.get("/entries/{day}", response_model=EntryOut)
def get_entry(
    day: date_type,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EntryOut:
    entry = repo.get_entry(db, user.id, day)
    if entry is None:
        return EntryOut(date=day, sport=False, creatine=False)
    return EntryOut.model_validate(entry)


@app.put("/entries/{day}", response_model=EntryOut)
def upsert_entry(
    day: date_type,
    body: EntryIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EntryOut:
    entry = repo.upsert_entry(db, user.id, day, sport=body.sport, creatine=body.creatine)
    return EntryOut(date=day, sport=entry.sport, creatine=entry.creatine)


@app.delete("/entries/{day}", status_code=204)
def delete_entry(
    day: date_type,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    if not repo.delete_entry(db, user.id, day):
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")


@app.get("/stats", response_model=StatsOut)
def stats(
    today: date_type | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StatsOut:
    entries = repo.list_entries(db, user.id)
    return build_stats(entries, today or date_type.today())


@app.post("/backup", response_model=BackupOut)
def backup(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> BackupOut:
    entries = repo.list_entries(db, user.id)
    return backup_service.upload_backup(entries)


# --- Habits -----------------------------------------------------------------


def _habit_out(db: Session, habit: Habit, today: date_type) -> HabitOut:
    logged = repo.list_habit_logs(db, habit.id)
    return HabitOut(
        id=habit.id,
        name=habit.name,
        color=habit.color,
        icon=habit.icon,
        archived=habit.archived,
        done_today=today in logged,
        streak=habit_current_streak(logged, today),
    )


def _owned_habit(db: Session, user: User, habit_id: int) -> Habit:
    habit = repo.get_habit(db, user.id, habit_id)
    if habit is None:
        raise HTTPException(status_code=404, detail="Alışkanlık bulunamadı")
    return habit


@app.get("/habits", response_model=list[HabitOut])
def list_habits(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[HabitOut]:
    today = date_type.today()
    return [_habit_out(db, h, today) for h in repo.list_habits(db, user.id)]


@app.post("/habits", response_model=HabitOut, status_code=201)
def create_habit(
    body: HabitIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitOut:
    habit = repo.create_habit(db, user.id, body.name, body.color, body.icon)
    return _habit_out(db, habit, date_type.today())


@app.patch("/habits/{habit_id}", response_model=HabitOut)
def update_habit(
    habit_id: int,
    body: HabitUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitOut:
    habit = _owned_habit(db, user, habit_id)
    habit = repo.update_habit(
        db, habit, name=body.name, color=body.color, icon=body.icon,
        archived=body.archived,
    )
    return _habit_out(db, habit, date_type.today())


@app.delete("/habits/{habit_id}", status_code=204)
def delete_habit(
    habit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    habit = _owned_habit(db, user, habit_id)
    repo.delete_habit(db, habit)


@app.get("/habits/{habit_id}/logs", response_model=list[date_type])
def list_habit_logs(
    habit_id: int,
    from_: date_type | None = None,
    to: date_type | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[date_type]:
    _owned_habit(db, user, habit_id)
    return repo.list_habit_logs(db, habit_id, start=from_, end=to)


@app.get("/habits/{habit_id}/scan-logs", response_model=list[HabitScanOut])
def list_habit_scan_logs(
    habit_id: int,
    limit: int = 100,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[HabitScanOut]:
    """QR/ESP32 okutma loglarını en yeniden eskiye döner (append-only).

    "Okuttum mu, yanlışlıkla geri mi aldım?" sorusuna cevap verir: her okutma
    burada zaman damgasıyla durur; toggle ile silinmez.
    """
    _owned_habit(db, user, habit_id)
    limit = max(1, min(limit, 500))
    rows = repo.list_scan_logs(db, habit_id, limit=limit)
    return [HabitScanOut.model_validate(r) for r in rows]


@app.put("/habits/{habit_id}/logs/{day}", response_model=HabitLogResult)
def toggle_habit_log(
    habit_id: int,
    day: date_type,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitLogResult:
    habit = _owned_habit(db, user, habit_id)
    done = repo.toggle_habit_log(db, habit, day)
    return HabitLogResult(date=day, done=done)


# --- Action token + QR ------------------------------------------------------


def _token_url(token: str) -> str:
    return f"{settings.public_base_url.rstrip('/')}/q/{token}"


@app.post("/habits/{habit_id}/token", response_model=HabitTokenOut)
def issue_habit_token(
    habit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitTokenOut:
    """Aktif token'ı döndürür; yoksa üretir (idempotent — QR'ı bozmaz)."""
    habit = _owned_habit(db, user, habit_id)
    token = repo.issue_token(db, habit)
    return HabitTokenOut(token=token.token, url=_token_url(token.token))


@app.post("/habits/{habit_id}/token/rotate", response_model=HabitTokenOut)
def rotate_habit_token(
    habit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HabitTokenOut:
    """Eski token'ı iptal edip yeni üretir (kutudaki eski QR geçersizleşir)."""
    habit = _owned_habit(db, user, habit_id)
    token = repo.rotate_token(db, habit)
    return HabitTokenOut(token=token.token, url=_token_url(token.token))


@app.delete("/habits/{habit_id}/token", status_code=204)
def revoke_habit_token(
    habit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    habit = _owned_habit(db, user, habit_id)
    repo.revoke_token(db, habit)


@app.get("/habits/{habit_id}/qr.png")
def habit_qr(
    habit_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    habit = _owned_habit(db, user, habit_id)
    token = repo.issue_token(db, habit)  # yoksa otomatik üret
    # En düşük hata düzeltme (L) + box_size büyük => az hücre, kalın kareler:
    # QR'ı mümkün olduğunca seyrek ızgaralı tut (elle çizmeye daha yakın).
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_L, box_size=10, border=4)
    qr.add_data(_token_url(token.token))
    qr.make(fit=True)
    img = qr.make_image()
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")


def _mark_habit(db: Session, habit: Habit, source: str) -> ActionResultOut:
    """Habit'i bugün toggle eder ve okutmayı kalıcı log'a yazar.

    source: "browser" (QR tarayıcıyla) veya "esp32" (makine/JSON API).
    """
    today = date_type.today()
    done = repo.toggle_habit_log(db, habit, today)
    repo.add_scan_log(db, habit, today, source=source, resulted_done=done)
    return ActionResultOut(habit=habit.name, date=today, done=done)


@app.post("/api/q/{token}", response_model=ActionResultOut)
def action_token_api(
    habit: Habit = Depends(get_habit_by_token),
    db: Session = Depends(get_db),
) -> ActionResultOut:
    """Makine/ESP32 için: token'a bağlı alışkanlığı bugün toggle eder (JSON)."""
    return _mark_habit(db, habit, source="esp32")


@app.get("/q", response_class=HTMLResponse)
def action_code_form() -> HTMLResponse:
    """Kamerasız kullanım: kutudaki kısa kodu elle girip işaretleme sayfası.

    Form gönderilince /q/<kod> sayfasına gider (toggle eden sayfanın aynısı).
    """
    html = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kod gir</title>
<style>
  body { margin:0; min-height:100vh; display:flex; align-items:center;
         justify-content:center; font-family:system-ui,sans-serif; background:#0f172a;
         color:#f1f5f9; }
  .card { background:#1e293b; padding:40px 32px; border-radius:20px; text-align:center;
          max-width:340px; box-shadow:0 10px 40px rgba(0,0,0,.4); }
  h1 { font-size:20px; margin:0 0 8px; }
  p { color:#94a3b8; margin:0 0 20px; font-size:14px; }
  input { width:100%; box-sizing:border-box; padding:14px; font-size:24px; text-align:center;
          letter-spacing:6px; text-transform:uppercase; border:none; border-radius:12px;
          background:#0f172a; color:#f1f5f9; margin-bottom:16px; }
  button { width:100%; padding:14px; font-size:16px; border:none; border-radius:12px;
           background:#22c55e; color:#06210f; font-weight:600; cursor:pointer; }
</style></head>
<body><div class="card">
  <h1>Kodu gir</h1>
  <p>Kutunun üstündeki 4 haneli kodu yaz</p>
  <form onsubmit="location.href='/q/'+document.getElementById('c').value.trim().toUpperCase();return false;">
    <input id="c" autofocus autocomplete="off" maxlength="4" placeholder="JK82">
    <button type="submit">İşaretle</button>
  </form>
</div></body></html>"""
    return HTMLResponse(content=html)


@app.get("/q/{token}", response_class=HTMLResponse)
def action_token_page(
    habit: Habit = Depends(get_habit_by_token),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    """Tarayıcı (QR okutma) için: toggle eder + onay sayfası gösterir."""
    result = _mark_habit(db, habit, source="browser")
    name = escape(habit.name)
    icon = escape(habit.icon)
    if result.done:
        msg, sub, bg = f"{icon} {name} işaretlendi", "Bugün yapıldı ✓", "#16a34a"
    else:
        msg, sub, bg = f"{name} işareti kaldırıldı", "Bugünkü işaret geri alındı", "#dc2626"
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name}</title>
<style>
  body {{ margin:0; min-height:100vh; display:flex; align-items:center;
         justify-content:center; font-family:system-ui,sans-serif; background:#0f172a;
         color:#f1f5f9; }}
  .card {{ background:#1e293b; padding:40px 32px; border-radius:20px; text-align:center;
          max-width:340px; box-shadow:0 10px 40px rgba(0,0,0,.4); }}
  .badge {{ display:inline-block; width:84px; height:84px; line-height:84px; font-size:40px;
           border-radius:50%; background:{bg}; margin-bottom:20px; }}
  h1 {{ font-size:20px; margin:0 0 8px; }}
  p {{ color:#94a3b8; margin:0; font-size:14px; }}
  .date {{ margin-top:18px; font-size:12px; color:#64748b; }}
</style></head>
<body><div class="card">
  <div class="badge">{icon}</div>
  <h1>{msg}</h1>
  <p>{sub}</p>
  <div class="date">{result.date.isoformat()}</div>
</div></body></html>"""
    return HTMLResponse(content=html)


# --- Body measurements ------------------------------------------------------


@app.get("/measurements", response_model=list[MeasurementOut])
def list_measurements(
    from_: date_type | None = None,
    to: date_type | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MeasurementOut]:
    rows = repo.list_measurements(db, user.id, start=from_, end=to)
    return [MeasurementOut.model_validate(m) for m in rows]


@app.get("/measurements/{day}", response_model=MeasurementOut)
def get_measurement(
    day: date_type,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeasurementOut:
    m = repo.get_measurement(db, user.id, day)
    if m is None:
        raise HTTPException(status_code=404, detail="Ölçü bulunamadı")
    return MeasurementOut.model_validate(m)


@app.put("/measurements/{day}", response_model=MeasurementOut)
def upsert_measurement(
    day: date_type,
    body: MeasurementIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeasurementOut:
    m = repo.upsert_measurement(db, user.id, day, **body.model_dump())
    if m is None:
        raise HTTPException(status_code=400, detail="En az bir ölçü değeri gerekli")
    return MeasurementOut.model_validate(m)


@app.delete("/measurements/{day}", status_code=204)
def delete_measurement(
    day: date_type,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    if not repo.delete_measurement(db, user.id, day):
        raise HTTPException(status_code=404, detail="Ölçü bulunamadı")
