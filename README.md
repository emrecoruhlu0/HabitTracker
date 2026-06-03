# SporKreatin Takip

Spor ve kreatin alışkanlık takip mikroservisi. **Bulut Mimarilerinde Test Mühendisliği** (MTH2526-B25) dönem projesi.

> İlk prototip (vanilla HTML + localStorage) [`legacy-html`](https://github.com/emrecoruhlu0/HabitTracker/tree/legacy-html) branch'inde duruyor. Bu branch, şartnamenin gerektirdiği FastAPI + DevOps pipeline sürümüdür.

**🔗 Canlı:** https://tracker.avesitesi.xyz
**🎬 Demo videosu:** _(yedek — buraya Drive/YouTube linki yapıştır)_

## Mimari

- **Servis:** FastAPI (Python 3.13) + email/şifre auth (bcrypt + JWT httpOnly cookie)
- **DB:** SQLite (lokal) / PostgreSQL 16 (compose + CI + prod) + Alembic migration
- **Storage:** AWS S3 (LocalStack) — JSON yedek için
- **Container:** Multi-stage Docker (non-root runtime)
- **Deploy:** VDS Docker (Cloudflare + nginx + certbot) · `vds-deploy` otomasyonu
- **Orchestration (bonus):** Kubernetes manifestleri + Helm chart (repoda; canlıda kullanılmıyor)
- **CI/CD:** GitHub Actions (lint → test → newman → build)
- **Test:** Pytest, Testcontainers, Factory Boy + Faker, Postman/Newman, Playwright — **%94.88 coverage**
- **Monitoring:** Prometheus + Grafana (3 panel)
- **Tracing:** OpenTelemetry + Jaeger (bonus)
- **Performans:** k6

## Domain

Tek entity: `Entry { date, sport: bool, creatine: bool }`. Kullanıcı bir günü "spor yaptım" veya "kreatin aldım" olarak işaretler; servis streak, haftalık, aylık istatistikleri hesaplar.

## Endpoint'ler

| Method | Path | İş |
|---|---|---|
| GET | `/entries?from=&to=` | Tarih aralığında kayıtları listele |
| GET | `/entries/{date}` | Tek gün kaydı |
| PUT | `/entries/{date}` | Upsert |
| DELETE | `/entries/{date}` | Sil |
| GET | `/stats` | Streak'ler, aylık toplam, en iyi hafta |
| POST | `/backup` | Tüm veriyi S3'e yükle, presigned URL döndür |
| GET | `/health` | Sağlık kontrolü |
| GET | `/metrics` | Prometheus metrikleri |

## Hızlı Başlangıç

```bash
# Lokal geliştirme
docker compose up --build

# Test
pytest --cov=src --cov-fail-under=70

# Postman koleksiyonu
newman run postman/SporKreatin.postman_collection.json

# K8s deploy
minikube start
kubectl apply -f k8s/

# Helm ile (bonus)
helm install sporkreatin ./helm/sporkreatin

# Performans
k6 run perf/load-test.js
```

## Repo Yapısı

```
src/         FastAPI app, services, templates
tests/       unit + integration + e2e + factories
postman/     Newman koleksiyonu
k8s/         Deployment + Service + ConfigMap
helm/        Helm chart (bonus)
perf/        k6 senaryosu + p95 raporu
monitoring/  Prometheus + Grafana
.github/     CI/CD workflow
docs/        Mimari diyagram, slaytlar, final rapor
```

## Lisans

MIT — bkz. [LICENSE](LICENSE)
