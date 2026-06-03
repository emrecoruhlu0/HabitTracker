# SporKreatin Takip — Final Rapor

**Ders:** MTH2526-B25 Bulut Mimarilerinde Test Mühendisliği
**Öğrenci:** Emre Çoruhlu
**Tarih:** 2026

> Bu Markdown kaynak dosyasıdır. Teslim için `pandoc docs/final-report.md -o docs/final-report.pdf` ile PDF üretin.

---

## 1. Giriş

SporKreatin Takip, kullanıcının günlük spor ve kreatin alışkanlığını basit boolean işaretler ile takip eden bir mikroservistir. İlk prototip vanilla HTML + localStorage olarak yazılmıştı (`legacy-html` branch'inde duruyor). Bu projede şartnamenin gerektirdiği test mühendisliği ve dağıtım katmanlarını uygulayabilmek için aynı domain modeli FastAPI tabanlı bir mikroservise taşındı. Tek entity (`Entry { date, sport, creatine }`) ve 8 REST endpoint ile "küçük servis + tam pipeline" hedefine sadık kalındı.

## 2. Mimari

Sistem, Kubernetes (Minikube) üzerinde 2 replika FastAPI pod'u olarak çalışır. Pod'lar PostgreSQL'den okur/yazar, JSON yedeklerini LocalStack S3'e yükler, Prometheus'a metrik ve Jaeger'a (OpenTelemetry) trace yayar. Trafik bir NodePort Service üzerinden gelir. CI/CD GitHub Actions ile yönetilir.

Bileşenler:
- **FastAPI** (Python 3.11) — REST API + Jinja2 UI
- **SQLAlchemy 2.0** — ORM
- **PostgreSQL 16** — prod DB; lokal geliştirmede SQLite
- **LocalStack 3** — S3 emülasyonu
- **Prometheus + Grafana** — metrik & 3 panel (request rate, p95, 5xx ratio)
- **Jaeger + OTel** — trace
- **k6** — yük testi
- **Playwright** — E2E

![Mimari](architecture.png)

## 3. Test Stratejisi

Test piramidi yaklaşımı:

| Katman | Sayı | Araç |
|---|---|---|
| Unit — stats | 14 | Pytest |
| Unit — repository | 5 | Pytest |
| Unit — schemas | 5 | Pytest |
| Integration — API (SQLite) | 6 | Pytest + TestClient |
| Integration — PostgreSQL | 2 | Testcontainers |
| Integration — S3 | 1 | Testcontainers + LocalStack |
| Integration — Factory verisi | 2 | Pytest + Faker |
| E2E | 5 | Playwright |
| API smoke | 6 | Postman + Newman |

**Coverage hedefi:** ≥%70. **Ulaşılan: %96.65** (40 pytest testi geçer; PostgreSQL/S3
testcontainers testleri lokalde Docker ile, CI'da service container ile koşar).

Stats katmanı saf fonksiyonlardan oluştuğu için yüksek unit oranı buradan geliyor. Repository ve API katmanı integration testlerle korunuyor. Dış sistemler (PostgreSQL, S3) Testcontainers ile gerçek protokol üzerinden test ediliyor — mock'lanmıyor.

## 4. Pipeline & Deploy

GitHub Actions workflow'u tek dosyada beş aşama içerir:

1. **lint** — `ruff check`
2. **test** — Pytest + coverage gate (%70)
3. **newman** — Postman koleksiyonu
4. **build** — multi-stage Docker build + smoke
5. **deploy** — Minikube'e `kubectl apply -f k8s/`

K8s manifestleri: `Deployment` (2 replika, readiness/liveness probe), `Service` (NodePort 30080), `ConfigMap` (S3, OTel ayarları), `Secret` (DB URL, S3 anahtarları). Aynı kaynaklar Helm chart olarak da paketlenmiştir (`helm/sporkreatin/`) → bonus +5.

## 5. Performans & Gözlemlenebilirlik

k6 yük testi (`perf/load-test.js`): 0 → 50 VU, 2 dk, %70 GET / %30 PUT karışımı.
Gerçek sonuç (9 969 istek): hata oranı **%0.03**, ortalama 212.8 ms, **p95 = 475.5 ms**.
p95 hedefi (<300 ms) lokal tek-instance ortamda **aşıldı**; yazma (PUT) istekleri
DB commit + refresh nedeniyle daha yavaş. Üretimde replika sayısı artırılarak veya
DB connection pool ayarıyla iyileştirilebilir (dürüst raporlama: hedef tutmadı, sebebi
analiz edildi). Ayrıntı: `perf/report.md`.

Grafana dashboard 3 panel: request rate (per handler), p95 latency, 5xx error ratio. OpenTelemetry FastAPI + SQLAlchemy instrumentation'ı ile her istek Jaeger UI'da trace olarak görülür → bonus +5.

## 6. Sonuç & Öğrendiklerim

**Sayılarla özet:**
- 40 otomatik test, %96.65 coverage
- 8 REST endpoint + Prometheus `/metrics`
- Docker imajı çok aşamalı, non-root runtime
- k6 yük testi: 9 969 istek, %0.03 hata, p95 475.5 ms

**Zorluklar:**
1. **Testcontainers vs Windows Docker** — lokal geliştirmede Docker Desktop'ın WSL2 backend'ine geçişi sırasında testcontainers'lar başlatma zaman aşımına uğradı. CI'da `services:` Docker compose entegrasyonu kullanılarak çözüldü.
2. **FastAPI lifespan vs on_event** — başta deprecated `@app.on_event("startup")` ile başlanmıştı; FastAPI 0.110+ uyarısı üzerine `asynccontextmanager` lifespan deseni'ne taşındı.
3. **Pytest fixture izolasyonu** — `init_db` global engine'e bağlı çalışıyordu, test başına izolasyon için `dependency_overrides` ile `get_db` override yapıldı.

**İleride yapılabilecekler:** kimlik doğrulama (JWT), çok kullanıcılı veri modeli, mobil PWA, KEDA ile event-driven scale.

## 7. Kaynaklar

- FastAPI dokümantasyonu — https://fastapi.tiangolo.com
- Testcontainers Python — https://testcontainers-python.readthedocs.io
- LocalStack S3 docs — https://docs.localstack.cloud/user-guide/aws/s3/
- Prometheus FastAPI Instrumentator — https://github.com/trallnag/prometheus-fastapi-instrumentator
- OpenTelemetry Python — https://opentelemetry.io/docs/languages/python/
- k6 Documentation — https://k6.io/docs/
- Playwright Python — https://playwright.dev/python/
- Helm — https://helm.sh/docs/
