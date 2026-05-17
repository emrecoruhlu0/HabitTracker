from contextlib import asynccontextmanager
from datetime import date as date_type

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.orm import Session

from src.db import get_db, init_db
from src.schemas import BackupOut, EntryIn, EntryOut, StatsOut
from src.services import backup as backup_service
from src.services import repository as repo
from src.services.stats import build_stats
from src.telemetry import setup_tracing


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="SporKreatin Takip", version="0.1.0", lifespan=lifespan)
templates = Jinja2Templates(directory="src/templates")

setup_tracing(app)
Instrumentator().instrument(app).expose(app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    entries = repo.list_entries(db)
    return templates.TemplateResponse(
        "index.html", {"request": request, "entries": entries}
    )


@app.get("/entries", response_model=list[EntryOut])
def list_entries(
    from_: date_type | None = None,
    to: date_type | None = None,
    db: Session = Depends(get_db),
) -> list[EntryOut]:
    entries = repo.list_entries(db, start=from_, end=to)
    return [EntryOut.model_validate(e) for e in entries]


@app.get("/entries/{day}", response_model=EntryOut)
def get_entry(day: date_type, db: Session = Depends(get_db)) -> EntryOut:
    entry = repo.get_entry(db, day)
    if entry is None:
        return EntryOut(date=day, sport=False, creatine=False)
    return EntryOut.model_validate(entry)


@app.put("/entries/{day}", response_model=EntryOut)
def upsert_entry(day: date_type, body: EntryIn, db: Session = Depends(get_db)) -> EntryOut:
    entry = repo.upsert_entry(db, day, sport=body.sport, creatine=body.creatine)
    return EntryOut(date=day, sport=entry.sport, creatine=entry.creatine)


@app.delete("/entries/{day}", status_code=204)
def delete_entry(day: date_type, db: Session = Depends(get_db)) -> None:
    if not repo.delete_entry(db, day):
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")


@app.get("/stats", response_model=StatsOut)
def stats(today: date_type | None = None, db: Session = Depends(get_db)) -> StatsOut:
    entries = repo.list_entries(db)
    return build_stats(entries, today or date_type.today())


@app.post("/backup", response_model=BackupOut)
def backup(db: Session = Depends(get_db)) -> BackupOut:
    entries = repo.list_entries(db)
    return backup_service.upload_backup(entries)
