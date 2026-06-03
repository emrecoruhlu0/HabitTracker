# SporKreatin Takip — Proje Hakimiyet Notları

> Bu doküman, sunumda ve Q&A'da projenin **her satırına** hakim olabilmek için hazırlanmıştır. "Bu kod ne yapıyor?", "Neden böyle yaptın?" sorularına buradan cevap verilebilir.
>
> _Güncel sürüm: v0.2 — çok kullanıcılı (email/şifre auth) + VDS Docker deploy._

---

## 1. Proje Nedir? (1 cümle)

Her kullanıcının **kendi hesabında** günlük **spor + kreatin** alışkanlığını boolean iki kutu ile takip ettiği, FastAPI tabanlı bir mikroservis. Şartnamenin 3. konusu olan **"Habit Tracker API"** kapsamına girer (streak hesaplama + kimlik doğrulama dahil).

**Neden bu konu:** Daha önce vanilla HTML + localStorage olarak yazılmıştı (`legacy-html` branch). Domain basit olduğu için odak "uygulamayı yazmak" değil **"endüstri standardı test/deploy pipeline + çok kullanıcılı auth kurmak"** olabildi — şartnamenin tam istediği şey.

---

## 2. Mimari Bakış (zihinsel harita)

```
[ Browser ]  ── httpOnly JWT cookie ──┐
    │ HTTPS                            │
    ▼                                  │
[ Cloudflare (Full SSL) ]             │
    │                                  │
    ▼                                  │
[ nginx (VDS) tracker.avesitesi.xyz ]─┘
    │ reverse proxy → :5001
    ▼
[ FastAPI container (sporkreatin-app) ]
    │  shared-db network
    ├─► [ merkezi PostgreSQL container ]   (kalıcı, kullanıcı-izole veri)
    ├─► [ LocalStack S3 ]                  (JSON backup — opsiyonel)
    ├─► [ Prometheus /metrics ]           (metrik)
    └─► [ Jaeger / OTel ]                  (trace — OTEL_ENABLED ile)

[ GitHub Actions CI ]  lint → test → newman → build → (smoke)
[ Deploy ]  vds-deploy MCP → image build → container_baslat → nginx + certbot
```

> **NOT (önceki sürümden değişti):** Deploy artık Minikube/K8s değil. `k8s/`, `helm/`, `monitoring/` klasörleri repoda **duruyor** ama canlı deploy **VDS üzerinde Docker** ile, merkezi Postgres'e bağlanarak yapılıyor (bkz. [DEPLOY_NOTLARI.md](DEPLOY_NOTLARI.md)). K8s manifestleri "yapabiliyorum" kanıtı / bonus olarak bırakıldı.

**Bileşen sözlüğü** (her birini açıklayabilmelisin):

| Bileşen | Görevi | Neden bu seçildi |
|---|---|---|
| **FastAPI** | REST API + UI sunucusu | Async, Pydantic ile otomatik validation, OpenAPI ücretsiz gelir |
| **bcrypt + python-jose (JWT)** | Şifre hash + oturum token'ı | Şifre asla düz tutulmaz; oturum stateless JWT, httpOnly cookie'de |
| **SQLAlchemy 2.0** | ORM | Tip güvenli, hem SQLite hem Postgres çalışır |
| **Alembic** | DB migration | Şema değişimi versiyonlanır; container açılışında otomatik koşar |
| **PostgreSQL 16** | Prod DB (VDS'te merkezi container) | Şartname testcontainers istiyor; Postgres endüstri standardı |
| **SQLite** | Lokal dev DB | Tek dosya, kurulum derdi yok |
| **LocalStack** | AWS S3 emülasyonu | Gerçek AWS hesabı gerekmez (şartname Ek A önerisi) |
| **Testcontainers** | Test sırasında gerçek Postgres + LocalStack açar | Mock yerine gerçek protokol = production'a daha yakın |
| **Factory Boy + Faker** | Test verisi üretimi | El ile veri yazmak yerine 100 entry tek satırda |
| **Prometheus** | Metrik toplama | `/metrics` endpoint scrape edilir |
| **Grafana** | Metrik görselleştirme | 3 panel: request rate, p95 latency, 5xx ratio |
| **k6** | Yük testi | JS senaryo, p95 raporu |
| **Playwright** | E2E test | Selenium'dan daha hızlı, async friendly |
| **Newman** | Postman CLI runner | CI'da koleksiyonu koşturur |
| **OpenTelemetry + Jaeger** | Distributed tracing | Bonus puan (+5) |
| **Helm / K8s manifest** | Paketleme örneği | Bonus puan (+5) — canlıda kullanılmıyor |
| **vds-deploy MCP** | VDS'e Docker deploy otomasyonu | Build → aktar → container → nginx + SSL akışını yönetir |

### Tam Teknoloji Envanteri (`pyproject.toml` ile birebir)

> Sözlük "neden seçildi" odaklıydı; bu tablo **kurulu her paketi** kategori kategori listeler — "şu import nereden geliyor?" sorusuna buradan cevap ver.

**Runtime bağımlılıkları (uygulama çalışırken gerekli):**

| Paket | Kategori | Ne işe yarar |
|---|---|---|
| `fastapi` | Web framework | REST API + routing + OpenAPI |
| `uvicorn[standard]` | ASGI server | Uygulamayı asıl çalıştıran sunucu (`uvicorn src.main:app`) |
| `sqlalchemy` | ORM | Model ↔ tablo eşlemesi, sorgular |
| `alembic` | Migration | Şema versiyonlama (`alembic upgrade head`) |
| `psycopg2-binary` | DB sürücü | PostgreSQL bağlantısı |
| `pydantic` | Validation | Request/response şemaları, tip doğrulama |
| `pydantic-settings` | Config | `.env` / env değişkenlerini `Settings`'e okur |
| `python-multipart` | Form parsing | Form-encoded body (login vb.) için gerekli |
| `email-validator` | Validation | Pydantic `EmailStr` bunu kullanır |
| `bcrypt` | Güvenlik | Şifre hash + doğrulama |
| `python-jose[cryptography]` | Güvenlik | JWT encode/decode (oturum token'ı) |
| `jinja2` | Template | `index.html` takvim UI'ı render |
| `boto3` | AWS SDK | S3'e (LocalStack) JSON backup yükleme |
| `prometheus-fastapi-instrumentator` | Metrik | `/metrics` endpoint + otomatik instrument |
| `opentelemetry-api` / `-sdk` | Tracing | OTel çekirdek (trace üretimi) |
| `opentelemetry-instrumentation-fastapi` | Tracing | FastAPI isteklerini otomatik trace'ler |
| `opentelemetry-instrumentation-sqlalchemy` | Tracing | DB sorgularını trace'ler |
| `opentelemetry-exporter-otlp` | Tracing | Trace'leri Jaeger'a OTLP ile gönderir |

**Geliştirme / test bağımlılıkları (`dev` extra):**

| Paket | Kategori | Ne işe yarar |
|---|---|---|
| `pytest` | Test runner | Tüm test paketini koşar |
| `pytest-cov` | Coverage | `--cov` ile kapsam raporu (`fail_under=70`) |
| `pytest-asyncio` | Test | Async testler için |
| `httpx` | HTTP client | FastAPI `TestClient` altyapısı |
| `factory-boy` | Test verisi | `EntryFactory` ile veri üretimi |
| `faker` | Test verisi | Rastgele tarih/boolean üretir |
| `testcontainers[postgres]` | Test altyapı | Gerçek Postgres/LocalStack container açar |
| `playwright` + `pytest-playwright` | E2E | Tarayıcıda gerçek tıklama testleri |
| `ruff` | Lint/format | Kod stili + statik kontrol (CI lint job) |
| `mypy` | Tip kontrolü | Statik tip denetimi |

**Altyapı / harici servisler (kod değil, image/araç):**

| Araç | Nerede | Ne işe yarar |
|---|---|---|
| `postgres:16-alpine` | compose + VDS | Kalıcı veritabanı |
| `localstack:3.0` | compose | AWS S3 emülasyonu |
| `prom/prometheus` | compose | Metrik toplama |
| `grafana/grafana` | compose | Metrik dashboard (3 panel) |
| `jaegertracing/all-in-one` | compose | Trace görselleştirme |
| **k6** | `perf/` | Yük testi (JS senaryo, p95) — ayrı binary |
| **Newman** | CI | Postman koleksiyonu CLI runner |
| **Docker (multi-stage)** | build + deploy | Image paketleme |
| **nginx + certbot** | VDS | Reverse proxy + TLS |
| **Cloudflare** | DNS/edge | Full SSL, edge proxy |
| **GitHub Actions** | CI | lint → test → newman → build |
| **Helm / K8s** | `helm/`, `k8s/` | Bonus paketleme örneği (canlıda kullanılmıyor) |
| **vds-deploy MCP** | deploy | VDS Docker deploy otomasyonu |

---

## 3. Dosya Dosya Ne Var? (rehber)

### `src/` — Uygulama kodu

| Dosya | Sorumluluk | Anahtar nokta |
|---|---|---|
| `main.py` | FastAPI app + endpoint tanımları | `lifespan` → `init_db()`, auth cookie helper, Prometheus, OTel setup |
| `db.py` | SQLAlchemy engine + `get_db()` dependency | `DATABASE_URL` env'den okur (default SQLite) |
| `models.py` | `User` + `Entry` ORM modelleri | `User`↔`Entry` 1-N; `Entry` (user_id, date) unique |
| `schemas.py` | Pydantic DTO'lar | `UserRegister/Login/Out`, `EntryIn/Out`, `StatsOut`, `BackupOut` |
| `config.py` | Ortam değişkenlerinden konfig | DATABASE_URL, **JWT_SECRET / cookie ayarları**, S3, OTel |
| `dependencies.py` | **`get_current_user`** — cookie'den JWT çözer | Token yok/geçersiz/kullanıcı yok → 401 |
| `services/auth.py` | **Auth servisi** | `hash_password`, `verify_password`, JWT encode/decode, `register_user`, `authenticate` |
| `telemetry.py` | OpenTelemetry tracing setup | Jaeger'a OTLP exporter (`OTEL_ENABLED` ile) |
| `services/repository.py` | DB CRUD katmanı | `list/get/upsert/delete_entry` — **hepsi `user_id` ile filtreli** |
| `services/stats.py` | İş mantığı — saf fonksiyonlar | Streak hesapları (aşağıda detay) |
| `services/backup.py` | S3'e JSON yedek yükler | boto3 ile LocalStack endpoint |
| `templates/index.html` | Jinja2 UI (takvim ekranı) | Oturum açıldıktan sonra veriyi client-side fetch eder |

### Auth modeli — nasıl çalışıyor? (Q&A için kritik)

- **Kayıt** (`POST /auth/register`): email + şifre (min 8 karakter). Şifre **bcrypt** ile hash'lenir, `users` tablosuna yazılır, hemen oturum cookie'si set edilir.
- **Giriş** (`POST /auth/login`): email/şifre doğrulanır → JWT üretilir → `access_token` httpOnly cookie.
- **Oturum**: Her korumalı endpoint `Depends(get_current_user)` ile cookie'deki JWT'yi çözer; `sub` claim'i = user_id.
- **İzolasyon**: Tüm `/entries` ve `/stats` çağrıları `user.id` ile filtrelenir — bir kullanıcı başkasının verisini göremez.
- **Veri devralma (özel detay)**: İlk kayıt olan kullanıcı, auth öncesi yazılmış "sahipsiz" (`user_id IS NULL`) eski entry'leri devralır — böylece migration sonrası eski veriler kaybolmaz (`auth.register_user`).
- **Şifre güvenliği**: bcrypt 72 baytla sınırlı olduğu için şifre sessizce kırpılmadan açıkça `[:72]`'ye indirgenir.

### `alembic/` — DB migration

- `env.py` + `versions/` — şema versiyonları. `docker-entrypoint.sh` container açılışında `alembic upgrade head` koşar, böylece prod DB şeması otomatik güncellenir.

### `tests/` — Üç katmanlı test piramidi

```
tests/
├── unit/              # Dış bağımlılık yok, <1 sn
│   ├── test_stats.py        # Streak/aylık toplam fonksiyonları (14)
│   ├── test_repository.py   # Repo CRUD, user_id filtreli (7)
│   └── test_schemas.py      # Pydantic validation (5)
├── integration/       # API + gerçek DB/S3
│   ├── test_entries_api.py       # TestClient: auth + entries akışı (12)
│   ├── test_db_postgres.py       # Testcontainers Postgres (2)
│   ├── test_backup_s3.py         # Testcontainers LocalStack (1)
│   ├── test_factory_data.py      # Factory Boy + Faker doğrulama (2)
│   └── test_migration_postgres.py # Alembic migration Postgres'te koşar (1)
├── e2e/               # Playwright
│   └── test_ui_flows.py     # Tarayıcıda gerçek tıklama (5)
├── factories.py       # EntryFactory (Faker tarih + boolean)
└── conftest.py        # Pytest fixtures (DB, TestClient, auth'lu client)
```

### `k8s/` — Kubernetes manifestleri (bonus / kullanılmıyor)

- **`deployment.yaml`** — 2 replika, readiness/liveness probe `/health`
- **`service.yaml`** — NodePort, port 80→8000
- **`configmap.yaml`** — non-secret env
- **`secret.yaml`** — DB credentials

> Canlı deploy bunları kullanmıyor (VDS Docker'a geçildi); "K8s da yapabiliyorum" kanıtı olarak duruyor.

### `monitoring/`

- `prometheus.yml` — `/metrics` scrape config
- `grafana-datasources.yml` + `grafana-dashboards.yml` + `grafana-dashboard.json` — 3 panel:
  1. **Request rate** (`rate(http_requests_total[1m])`)
  2. **p95 latency** (`histogram_quantile(0.95, ...)`)
  3. **5xx ratio** (`sum(rate(...status=~"5.."[5m]))`)

### `perf/`

- `load-test.js` — k6 senaryosu (ramp 0→50 VU, 30 sn sürüş)
- `report.md` — p95 sonucu + yorum

### `postman/`

- `SporKreatin.postman_collection.json` — health, list, upsert, get, delete, stats. CI'da Newman ile koşar.

### `helm/sporkreatin/` (Bonus +5)

- Chart şablonu — `helm install sporkreatin ./helm/sporkreatin`.

### Deploy dosyaları (VDS)

| Dosya | Görevi |
|---|---|
| `Dockerfile` | Multi-stage build (builder + slim runtime, non-root, port 8000) |
| `docker-entrypoint.sh` | Açılışta `alembic upgrade head` → sonra uvicorn |
| `docker-compose.yml` | Lokal geliştirme (app + postgres + localstack) |
| `docker-compose.prod.yml` | Kendi başına çalışan prod compose (VDS'te **kullanılmıyor** — merkezi Postgres tercih edildi) |
| `alembic.ini` | Alembic konfig |
| `.env.example` | Gerekli env değişkenlerinin şablonu |
| [DEPLOY_NOTLARI.md](DEPLOY_NOTLARI.md) | VDS deploy adım adım talimat (vds-deploy MCP) |

### `.github/workflows/ci.yml` — CI jobları

```
lint (ruff)
   ▼
test (pytest + Postgres + LocalStack services, coverage hedefi)
   ▼
newman (uygulamayı uvicorn ile ayağa kaldır, Postman koleksiyonunu koş)
   ▼
build (multi-stage Docker, smoke run: container'ı kaldır + /health)
```

> Eskiden bir de `deploy → Minikube` job'ı vardı; canlı deploy VDS'e taşındığı için artık dağıtım CI dışında `vds-deploy` MCP ile yapılıyor.

### `docs/`

- `architecture.md` — Mermaid diyagram kaynağı
- `architecture.png` — **EKSİK** (Mermaid'den export edilmeli)
- `final-report.md` — rapor markdown'ı
- `final-report.pdf` — **EKSİK** (`pandoc` ile üret)
- `slides.pdf` — **EKSİK** (sunum slaytları)
- `DEPLOYMENT.md` — deployment detayı

---

## 4. Endpoint'ler (savunabilmen gerek)

| Method | Path | Auth? | Ne yapar |
|---|---|:---:|---|
| GET | `/health` | — | Liveness — `{"status": "ok"}` |
| POST | `/auth/register` | — | Kayıt; şifre bcrypt hash, cookie set, 201 |
| POST | `/auth/login` | — | Giriş; doğrulanırsa JWT cookie, yanlışsa 401 |
| POST | `/auth/logout` | — | Cookie siler, 204 |
| GET | `/auth/me` | ✅ | Oturumdaki kullanıcıyı döner |
| GET | `/` | — | HTML takvim sayfası (Jinja2) |
| GET | `/entries?from=&to=` | ✅ | Kullanıcının tarih aralığındaki entry'leri |
| GET | `/entries/{day}` | ✅ | Tek gün; yoksa default `False/False` döner (404 değil) |
| PUT | `/entries/{day}` | ✅ | Upsert — sport/creatine günceller |
| DELETE | `/entries/{day}` | ✅ | Sil; yoksa 404 |
| GET | `/stats?today=` | ✅ | Streak + aylık toplam hesabı (kullanıcıya özel) |
| POST | `/backup` | ✅ | Kullanıcının entry'lerini JSON olarak S3'e yükler |
| GET | `/metrics` | — | Prometheus scrape endpoint |

> **Auth'lu** endpoint'ler `get_current_user` dependency'sine bağlı; cookie yoksa/geçersizse **401** döner.

---

## 5. İş Mantığı — `stats.py` Detay (Q&A için kritik)

Bu dosya **saf fonksiyonlardan** oluşur (DB yok, side-effect yok). `repo.list_entries(db, user.id)` ile kullanıcının entry listesi alınıp pure hesap yapılır.

### `calc_creatine_streak(entries, today)`

Bugünden geriye doğru ardışık `creatine=True` günleri sayar. İlk `False` veya kayıt yok gününde döngü kırılır.

```python
streak = 0
cursor = today
while True:
    e = by_date.get(cursor)
    if e is None or not e.creatine:
        break
    streak += 1
    cursor -= timedelta(days=1)
```

### `calc_weekly_sport_streak(entries, today, goal=3)`

"Bu haftadan geriye, haftada en az 3 spor yaptığım kaç ardışık hafta var?" Pazartesi haftanın başı.

### `calc_best_weekly_sport_streak`

Tüm geçmişteki en uzun "haftada ≥3 spor" serisi.

### `calc_month_totals(entries, year, month)`

Verilen ay için toplam spor + kreatin günü.

**Neden iki streak (weekly vs best):** Kullanıcı motivasyonu için "şu an" + "rekor" gösterilir.

---

## 6. CI + Deploy Akış Detayı

### CI (GitHub Actions)

- **Lint:** `ruff check src tests` — geçmezse hiçbir şey çalışmaz.
- **Test:** Postgres 16 + LocalStack S3 service container; `pytest --cov`. Bazı testcontainer'lı testler CI'da Docker-in-Docker maliyeti yüzünden `--ignore` ile dışlanır, lokalde tam koşar.
- **Newman:** `uvicorn` arka planda başlatılır, `/health` cevap verene kadar beklenir, Postman koleksiyonu koşar.
- **Build:** `docker/build-push-action` multi-stage build + buildx cache; smoke olarak container kaldırılıp `/health` çağrılır.

### Deploy (VDS — vds-deploy MCP, CI dışı)

`DEPLOY_NOTLARI.md`'deki akış:

1. `vds_kesfet()` → boş dış port (≈5001), postgres + shared-db doğrula
2. `db_olustur('sporkreatin')` → `sporkreatin_db` / `sporkreatin_user` + şifre üretir (→ `.env`)
3. `image_build_aktar(...)` → mevcut Dockerfile build edilip VDS'e aktarılır
4. `container_baslat('sporkreatin', ic_port=8000, dis_port=5001, env={DATABASE_URL, JWT_SECRET, COOKIE_*, OTEL_ENABLED})` — host `postgres`, network `shared-db`
5. `nginx_config_uret('tracker.avesitesi.xyz', 5001, ssl=True)` → dönen sudo komutu VDS'te çalıştırılır
6. `saglik_kontrol(... yol='/health')` → 200 bekle
7. `proje_kaydet(...)` → kayıt

**Migration:** `docker-entrypoint.sh` container açılışında `alembic upgrade head` koşar — ekstra adım yok.

**Cloudflare:** Full SSL + 443 origin-cert; nginx config'i sub-path 404 vermeyecek şekilde (parfum deseni) ayarlanır.

**DNS:** `tracker.avesitesi.xyz` → VDS IP (213.142.151.216) A kaydı gerekli; yoksa certbot domaini doğrulayamaz.

---

## 7. Test Sayıları (Sunum için ezber)

| Katman | Dosya | Sayı |
|---|---|---|
| Unit — stats | `test_stats.py` | 14 |
| Unit — repository | `test_repository.py` | 7 |
| Unit — schemas | `test_schemas.py` | 5 |
| Integration — API (auth + entries) | `test_entries_api.py` | 12 |
| Integration — Postgres (testcontainers) | `test_db_postgres.py` | 2 |
| Integration — LocalStack S3 | `test_backup_s3.py` | 1 |
| Integration — Factory verisi | `test_factory_data.py` | 2 |
| Integration — Alembic migration | `test_migration_postgres.py` | 1 |
| E2E — Playwright | `test_ui_flows.py` | 5 |
| **TOPLAM** | | **~49** |

> Coverage hedefi şartname gereği ≥%70; stats katmanı ~%100, services yüksek, en düşük yer infrastructure/lifespan boilerplate. (Kesin coverage'ı sunumdan önce `pytest --cov` ile teyit et.)

---

## 8. Sık Gelecek Q&A Soruları + Hazır Cevaplar

**S: Şifreleri nasıl saklıyorsun?**
A: Asla düz metin değil. `bcrypt.hashpw` ile salt'lı hash üretip `users.password_hash`'e yazıyorum. Girişte `bcrypt.checkpw` ile karşılaştırıyorum. bcrypt 72 bayt sınırına takılmamak için girdiyi açıkça 72 bayta indiriyorum.

**S: Oturumu nasıl yönetiyorsun? Neden JWT + cookie?**
A: Giriş başarılıysa `sub=user_id` claim'li bir JWT üretip **httpOnly** cookie'ye koyuyorum. httpOnly olduğu için JS erişemez → XSS ile token çalınamaz. Stateful session tablosu tutmama gerek yok; her istekte `get_current_user` token'ı çözüyor. `cookie_secure` + `samesite=lax` ile CSRF/sniffing yüzeyini daraltıyorum.

**S: Bir kullanıcı başkasının verisini görebilir mi?**
A: Hayır. Repository katmanındaki tüm sorgular `user_id` ile filtreli. Endpoint'ler `Depends(get_current_user)` ile gelen `user.id`'yi geçiyor; cookie'siz istek 401 alır.

**S: Auth eklemeden önceki veriler ne oldu?**
A: `Entry.user_id` nullable. Auth öncesi kayıtlar `NULL` sahiple duruyordu; **ilk** kayıt olan kullanıcı bu sahipsiz entry'leri devralıyor (`register_user` içinde `UPDATE ... WHERE user_id IS NULL`). Böylece migration'da veri kaybı olmadı.

**S: Migration'ı nasıl yönetiyorsun?**
A: Alembic. Şema değişiklikleri `versions/` altında versiyonlanıyor. Container açılışında `docker-entrypoint.sh` `alembic upgrade head` koşuyor, prod DB otomatik güncel. `test_migration_postgres.py` migration'ın gerçek Postgres'te temiz koştuğunu doğruluyor.

**S: Neden K8s'i bırakıp VDS Docker'a geçtin?**
A: K8s manifestleri + Helm chart "yapabildiğimi" göstermek için repoda duruyor (bonus). Ama gerçek deploy için tek VDS'te merkezi bir Postgres'e bağlanan tek container daha sade ve ekonomik. `vds-deploy` MCP ile build→aktar→nginx+SSL akışını otomatikleştirdim; Cloudflare Full SSL arkasında `tracker.avesitesi.xyz`'de yayında.

**S: Bu Dockerfile'da neden multi-stage?**
A: Build sırasında lazım olan derleyici/dev paketleri runtime image'a girmesin diye. İki stage ile son image'a sadece site-packages + uygulama kodu girer → küçük image, az saldırı yüzeyi, non-root user.

**S: Neden Postgres + SQLite ikisi de var?**
A: Lokal geliştirmede sıfır kurulum için SQLite. Prod ve testcontainers testleri için gerçek Postgres. Aynı SQLAlchemy modeli ikisinde de çalışıyor — `DATABASE_URL` env'i belirliyor.

**S: Streak hesabı neden saf fonksiyon?**
A: DB'den ayrı olunca (1) test için DB gerekmez, (2) iş mantığı I/O'dan ayrışır, (3) ileride cache'lemek kolay. Repo'dan `entries` listesi alıp pure hesap yapıyor.

**S: Testcontainers vs mock neden?**
A: Mock yazsam Postgres'in gerçek davranışını (UNIQUE constraint, transaction, migration) test etmemiş olurum. Testcontainers gerçek Postgres'i saniyeler içinde ayağa kaldırıyor — production parity yüksek.

**S: Prometheus metriği nereden geliyor?**
A: `prometheus_fastapi_instrumentator` her isteği otomatik instrument ediyor (`http_requests_total`, `http_request_duration_seconds`), `/metrics`'te sunuluyor.

**S: OpenTelemetry ne işe yarıyor?**
A: `OTEL_ENABLED` açıkken her isteğe trace ID atanıp FastAPI→SQLAlchemy→S3 zinciri Jaeger'da görülüyor. Bonus (+5). Prod'da kapalı tutulabiliyor.

---

## 9. Eksikler (Sunumdan Önce Tamamla)

- [ ] `docs/final-report.pdf` — `pandoc docs/final-report.md -o docs/final-report.pdf`
- [ ] `docs/architecture.png` — Mermaid kaynak var, PNG export gerekli (auth + VDS akışını da yansıt)
- [ ] `docs/slides.pdf` — 7-8 slayt sunum
- [ ] Coverage'ı `pytest --cov` ile teyit edip bölüm 7'ye kesin sayıyı yaz
- [ ] README'de demo video linki (sunumda canlı çökerse yedek)

---

## 10. Demo Sırası (7 dakika)

1. **Canlı site** (1 dk) → `tracker.avesitesi.xyz` aç, **kayıt ol / giriş yap** göster (auth çalışıyor)
2. **Takvim** (1 dk) → spor/kreatin işaretle, sayfa yenile → veri kalıcı (Postgres)
3. **İzolasyon** (1 dk) → ikinci hesapla gir, verilerin ayrı olduğunu göster
4. **PR + CI** (1 dk) → GitHub Actions yeşil: lint → test → newman → build
5. **k6 load test** (1 dk) → `k6 run perf/load-test.js`, p95 sayısını oku
6. **E2E Playwright** (1.5 dk) → `pytest tests/e2e -v --headed`
7. **Buffer** (0.5 dk) → yedek video / Grafana panelleri

---

## 11. Puan Tahmini

| Kalem | Puan | Durum |
|---|---|---|
| Repo + Kod Kalitesi | 20 | ✅ (auth + migration eklendi) |
| Test Çeşitliliği | 15 | ✅ |
| CI/CD Pipeline | 15 | ✅ |
| Container & Deploy (VDS) | 15 | ✅ canlı yayında |
| AWS / LocalStack | 5 | ✅ |
| Monitoring | 5 | ✅ |
| Performans Raporu | 5 | ✅ |
| Final Demo + Sunum | 15 | slides.pdf bitince ✅ |
| Final Rapor | 5 | PDF export gerek |
| **TOPLAM** | **100** | |
| Bonus: Helm / K8s manifest | +5 | ✅ |
| Bonus: OpenTelemetry | +5 | ✅ |
| **GENEL** | **110** | |
