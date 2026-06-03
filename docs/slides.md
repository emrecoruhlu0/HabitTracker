# SporKreatin Takip
## Habit Tracker API — Test & Deploy Pipeline

**Emre Çoruhlu**
MTH2526-B25 · Bulut Mimarilerinde Test Mühendisliği
Haziran 2026

<div class="page-break"></div>

# 1 · Problem & Çözüm

- **Konu:** Habit Tracker API (#3) — günlük spor + kreatin takibi, streak hesaplama
- Tek entity: `Entry { date, sport, creatine }` · 8 REST endpoint
- **Amaç:** karmaşık uygulama değil → küçük servis için **endüstri standardı
  test + dağıtım altyapısı** kurmak (şartnamenin hedefi)
- İlk prototip vanilla HTML + localStorage idi (`legacy-html` branch); aynı domain
  FastAPI + tam pipeline'a taşındı

<div class="page-break"></div>

# 2 · Mimari

![Mimari](architecture.png)

Browser → NodePort Service → 2× FastAPI Pod (Minikube) → PostgreSQL + LocalStack S3
· Prometheus/Grafana · Jaeger (OTel) · GitHub Actions CI/CD

<div class="page-break"></div>

# 3 · Test Stratejisi

| Katman | Sayı | Araç |
|---|---|---|
| Unit (stats / repo / schemas) | 24 | Pytest |
| Integration — API (SQLite) | 6 | TestClient |
| Integration — Postgres / S3 | 3 | Testcontainers |
| Integration — factory verisi | 2 | Faker |
| E2E | 5 | Playwright |
| API smoke | 6 | Postman + Newman |

**Coverage hedefi ≥%70 → ulaşılan %96.65.** Dış sistemler (Postgres, S3)
mock'lanmaz, Testcontainers ile gerçek protokol üzerinden test edilir.

<div class="page-break"></div>

# 4 · CI/CD Pipeline

**GitHub Actions — tek workflow, beş aşama:**

`lint (ruff) → test (pytest + %70 gate) → newman (Postman) → build (multi-stage Docker + smoke) → deploy (Minikube)`

- K8s: Deployment (2 replika + probe), Service (NodePort 30080), ConfigMap, Secret
- Aynı kaynaklar **Helm chart** olarak da paketli → bonus

<div class="page-break"></div>

# 5 · Monitoring & Observability

- **Grafana — 3 panel:** request rate · p95 latency · 5xx error ratio
- **Prometheus:** `/metrics` endpoint, otomatik instrument (her istek)
- **OpenTelemetry + Jaeger:** FastAPI→SQLAlchemy zinciri trace'lenir → bonus

<div class="page-break"></div>

# 6 · Sayılar

- **40 test** geçer · **coverage %96.65** (hedef %70)
- **8 REST endpoint** + `/metrics`
- k6 yük testi: **9 969 istek**, hata **%0.03**, **p95 475.5 ms**
  (p95 hedefi 300 ms lokal tek-instance'ta aşıldı — sebep analiz edildi)
- Multi-stage Docker imajı, non-root runtime
- Bonus: Helm chart + OpenTelemetry

<div class="page-break"></div>

# 7 · Öğrendiklerim & Zorluklar

1. **Testcontainers vs Windows Docker** → Ryuk reaper port-mapping sorunu
   `TESTCONTAINERS_RYUK_DISABLED` ile çözüldü
2. **`.env` prod URL'inin testlere sızması** → conftest'te test engine'i
   global engine'in yerine geçirilerek izolasyon sağlandı
3. **Performans hedefi** → p95 (475 ms) 300 ms hedefini aştı; dürüstçe raporlandı,
   replika/connection-pool ile iyileştirme yolu belirlendi

<div class="page-break"></div>

# Teşekkürler

**Demo + Sorular**

github.com/.../SporKreatin-Takip
