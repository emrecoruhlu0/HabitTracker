# SporKreatin Takip

Spor ve kreatin alışkanlık takip mikroservisi. **Bulut Mimarilerinde Test Mühendisliği** (MTH2526-B25) dönem projesi.

> İlk prototip (vanilla HTML + localStorage) [`legacy-html`](https://github.com/emrecoruhlu0/HabitTracker/tree/legacy-html) branch'inde duruyor. Bu branch, şartnamenin gerektirdiği FastAPI + DevOps pipeline sürümüdür.

## Mimari

- **Servis:** FastAPI (Python 3.11)
- **DB:** SQLite (lokal) / PostgreSQL (compose + CI)
- **Storage:** AWS S3 (LocalStack) — JSON yedek için
- **Container:** Multi-stage Docker
- **Orchestration:** Kubernetes (Minikube) + Helm
- **CI/CD:** GitHub Actions
- **Test:** Pytest, Testcontainers, Factory Boy + Faker, Postman/Newman, Playwright
- **Monitoring:** Prometheus + Grafana
- **Tracing:** OpenTelemetry + Jaeger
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
