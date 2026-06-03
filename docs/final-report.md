# SporKreatin Takip — Final Rapor

**Ders:** MTH2526-B25 Bulut Mimarilerinde Test Mühendisliği
**Öğrenci:** Emre Çoruhlu
**Tarih:** Haziran 2026
**Konu:** Habit Tracker API (#3) — günlük alışkanlık takibi + streak hesaplama

> Bu Markdown kaynak dosyasıdır. Teslim için
> `pandoc docs/final-report.md -o docs/final-report.pdf` ile PDF üretin.

---

## 1. Giriş

SporKreatin Takip, kullanıcının günlük spor ve kreatin alışkanlığını basit boolean
işaretler ile takip eden bir mikroservistir. İlk prototip vanilla HTML + localStorage
olarak yazılmıştı (`legacy-html` branch). Bu projede şartnamenin gerektirdiği test
mühendisliği ve dağıtım katmanlarını uygulayabilmek için aynı domain modeli FastAPI
tabanlı, **çok kullanıcılı (email/şifre auth)** bir mikroservise taşındı.

Domain bilinçli olarak basit tutuldu (`Entry { date, sport, creatine }` + `User`);
amaç "karmaşık uygulama yazmak" değil, küçük bir servis için **endüstri standardında
test ve dağıtım altyapısı** kurmaktı — şartnamenin de istediği bu.

## 2. Mimari

Sistem, bir VDS üzerinde Docker container olarak çalışır. FastAPI container'ı
`shared-db` network'ü üzerinden merkezi bir PostgreSQL container'ına bağlanır. Trafik
Cloudflare (Full SSL) → nginx (reverse proxy + certbot TLS) zinciri üzerinden gelir.
Oturum, httpOnly JWT cookie ile yönetilir. CI/CD GitHub Actions ile, canlı dağıtım
`vds-deploy` otomasyonu ile yapılır.

![Mimari](architecture.png)

Bileşenler:
- **FastAPI** (Python 3.13) — REST API + Jinja2 UI + auth
- **SQLAlchemy 2.0 + Alembic** — ORM + migration (container açılışında otomatik)
- **PostgreSQL 16** — prod DB (merkezi container); lokal geliştirmede SQLite
- **bcrypt + python-jose (JWT)** — şifre hash + stateless oturum
- **LocalStack 3** — S3 emülasyonu (JSON yedek, opsiyonel)
- **Prometheus + Grafana** — metrik & 3 panel (request rate, p95, 5xx ratio)
- **Jaeger + OpenTelemetry** — distributed trace (bonus)
- **k6** — yük testi · **Playwright** — E2E

> `k8s/` (Deployment + Service + ConfigMap + Secret) ve `helm/` manifestleri repoda
> bonus olarak duruyor. Canlı deploy tek VDS'te merkezi Postgres'e bağlanan Docker
> container ile yapılıyor — bu ölçek için daha sade ve ekonomik.

## 3. Test Stratejisi

Test piramidi yaklaşımı (tümü lokalde + CI'da koşar):

| Katman | Sayı | Araç |
|---|---|---|
| Unit (stats, repository, schemas) | 26 | Pytest |
| Integration — API (auth + entries + action token) | 23 | Pytest + TestClient (SQLite) |
| Integration — Postgres | 2 | Testcontainers |
| Integration — LocalStack S3 | 1 | Testcontainers + LocalStack |
| Integration — Factory verisi / migration | 3 | Pytest + Faker / Alembic |
| API smoke | 6 | Postman + Newman |
| E2E | 6 | Playwright |

**Coverage hedefi:** ≥%70. **Ulaşılan: %94.88** (80 test geçer; 4 testcontainers
testi yalnızca lokal Docker'da koşar, CI'da gerçek service container ile geçer).

Stats katmanı saf fonksiyonlardan oluştuğu için %100 unit coverage'a sahip.
Repository ve API katmanı integration testlerle korunur; her sorgu `user_id` ile
filtreli olduğundan kullanıcı izolasyonu da test edilir. Dış sistemler (PostgreSQL, S3)
Testcontainers ile **gerçek protokol** üzerinden test edilir — mock'lanmaz.

En düşük coverage `services/backup.py` (%44): S3 yedek özelliği prod'da devre dışı
olduğu için kasıtlı az test edildi.

## 4. Pipeline & Deploy

GitHub Actions workflow'u tek dosyada dört aşama içerir:

1. **lint** — `ruff check src tests`
2. **test** — Pytest + coverage gate (%70); Postgres 16 + LocalStack service container
3. **newman** — uvicorn ayağa kaldırılır, Postman koleksiyonu koşar
4. **build** — multi-stage Docker build + smoke (`/health`)

**Deploy (CI dışı, `vds-deploy` ile):** image build → VDS'e aktar →
`container_baslat` (host `postgres`, network `shared-db`) → `nginx_config_uret`
(domain + SSL) → `saglik_kontrol /health`. Migration `docker-entrypoint.sh` içinde
`alembic upgrade head` ile container açılışında otomatik koşar.

**Rollback:** önceki image tag'i ile `container_baslat` tekrar çağrılır; Alembic
migration'ları geri uyumlu yazıldığı için şema sorun çıkarmaz.

## 5. Performans & Gözlemlenebilirlik

k6 yük testi (`perf/load-test.js`): 0 → 50 VU, ~2 dk, %70 GET / %30 PUT karışımı.
p95 latency hedefi: <300 ms (bkz. `perf/report.md`).

Grafana dashboard 3 panel: request rate (per handler), p95 latency, 5xx error ratio.
OpenTelemetry FastAPI + SQLAlchemy instrumentation'ı ile (`OTEL_ENABLED=true`) her
istek Jaeger UI'da trace olarak görülür → bonus.

## 6. Sonuç & Öğrendiklerim

**Sayılarla özet:**
- 80 otomatik test (+4 testcontainers), %94.88 coverage
- 29 REST endpoint (auth, entries, stats, backup, habits, QR/token, measurements, metrics)
- Multi-stage Docker imajı, non-root runtime
- Canlı yayında: `https://tracker.avesitesi.xyz`

**Zorluklar:**
1. **`.env` prod URL'inin testlere sızması** — VDS `DATABASE_URL`'i (host=postgres)
   lokal/CI testlerinde `init_db()` sırasında çözülemeyen hosta bağlanmaya çalışıp
   integration testlerini çökertiyordu. `tests/conftest.py` başında `DATABASE_URL`
   SQLite'a sabitlenerek çözüldü.
2. **Auth eklerken eski veriyi koruma** — auth öncesi yazılmış sahipsiz
   (`user_id IS NULL`) entry'ler, ilk kayıt olan kullanıcıya devredilerek migration'da
   veri kaybı önlendi.
3. **Minikube → VDS Docker geçişi** — K8s manifestleri korunup bonus bırakıldı; gerçek
   deploy daha sade ve ekonomik tek-container modeline taşındı.

**İleride yapılabilecekler:** mobil PWA, KEDA ile event-driven scale, ArgoCD ile GitOps.

## 7. Kaynaklar

- FastAPI — https://fastapi.tiangolo.com
- SQLAlchemy 2.0 — https://docs.sqlalchemy.org
- Alembic — https://alembic.sqlalchemy.org
- Testcontainers Python — https://testcontainers-python.readthedocs.io
- LocalStack S3 — https://docs.localstack.cloud/user-guide/aws/s3/
- Prometheus FastAPI Instrumentator — https://github.com/trallnag/prometheus-fastapi-instrumentator
- OpenTelemetry Python — https://opentelemetry.io/docs/languages/python/
- k6 — https://k6.io/docs/
- Playwright Python — https://playwright.dev/python/
