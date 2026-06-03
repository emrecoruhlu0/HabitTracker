# SporKreatin Takip
## Habit Tracker API — Test & Deploy Pipeline

**Emre Çoruhlu**
MTH2526-B25 · Bulut Mimarilerinde Test Mühendisliği
Haziran 2026

`https://tracker.avesitesi.xyz`

<div class="page-break"></div>

# 1 · Problem & Çözüm

- **Konu:** Habit Tracker API (#3) — günlük spor + kreatin takibi, streak hesaplama
- Domain bilinçli olarak **basit** tutuldu (`User` + `Entry` + habits/measurements)
- **Amaç:** karmaşık uygulama değil → küçük servis için **endüstri standardı
  test + dağıtım altyapısı** kurmak (şartnamenin hedefi)
- Çok kullanıcılı: email/şifre auth, httpOnly JWT cookie, kullanıcı-izole veri

<div class="page-break"></div>

# 2 · Mimari

![Mimari](architecture.png)

Browser → Cloudflare (Full SSL) → nginx → FastAPI container → PostgreSQL
· Prometheus/Grafana · Jaeger (OTel) · GitHub Actions CI · vds-deploy

<div class="page-break"></div>

# 3 · Test Stratejisi

| Katman | Sayı | Araç |
|---|---|---|
| Unit (stats / repo / schemas) | 26 | Pytest |
| Integration — API | 23 | TestClient (SQLite) |
| Integration — Postgres / S3 | 3 | Testcontainers |
| Integration — factory / migration | 3 | Faker / Alembic |
| API smoke | 6 | Postman + Newman |
| E2E | 6 | Playwright |

**Coverage hedefi ≥%70 → ulaşılan %94.88.** Dış sistemler mock'lanmaz,
Testcontainers ile gerçek protokol üzerinden test edilir.

<div class="page-break"></div>

# 4 · CI/CD Pipeline

**GitHub Actions (tek workflow):**

`lint (ruff) → test (pytest + Postgres/LocalStack, %70 gate) → newman → build (multi-stage + smoke)`

**Deploy (CI dışı · vds-deploy):**
image build → VDS'e aktar → container_baslat (shared-db) → nginx + SSL → /health

- Migration: container açılışında `alembic upgrade head` (otomatik)
- Rollback: önceki image tag'i ile yeniden başlat (geri uyumlu migration)

<div class="page-break"></div>

# 5 · Monitoring & Observability

- **Grafana — 3 panel:** request rate · p95 latency · 5xx error ratio
- **Prometheus:** `/metrics` endpoint, otomatik instrument (her istek)
- **OpenTelemetry + Jaeger:** FastAPI→SQLAlchemy zinciri trace'lenir (bonus)
- `OTEL_ENABLED` ile prod'da açılıp kapatılabilir

<div class="page-break"></div>

# 6 · Sayılar

- **80 test** geçer (+4 testcontainers, lokal Docker)
- **Coverage %94.88** (hedef %70)
- **29 REST endpoint** + `/metrics`
- k6 p95 latency **<300 ms** hedefi karşılanıyor
- Multi-stage Docker imajı, non-root runtime
- **Canlı yayında** — `tracker.avesitesi.xyz`
- Bonus: Helm chart + OpenTelemetry

<div class="page-break"></div>

# 7 · Öğrendiklerim & Zorluklar

1. **`.env` prod URL'inin testlere sızması** → conftest'te `DATABASE_URL`
   SQLite'a sabitlenerek izolasyon sağlandı (coverage %77→%94.88)
2. **Auth eklerken eski veriyi koruma** → sahipsiz entry'ler ilk kullanıcıya
   devredilerek migration'da veri kaybı önlendi
3. **Minikube → VDS Docker** → K8s/Helm bonus olarak korundu, gerçek deploy
   daha sade tek-container modeline taşındı

<div class="page-break"></div>

# Teşekkürler

**Demo + Sorular**

`https://tracker.avesitesi.xyz`
github.com/.../SporKreatin-Takip
