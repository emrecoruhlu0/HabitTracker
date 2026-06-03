# Mimari Diyagram (kaynak)

> PNG çıktısı için bu dosyadaki Mermaid bloğunu https://mermaid.live adresine
> yapıştır → **Actions → PNG** ile indir → repoya `docs/architecture.png` olarak ekle.

## Mermaid kaynak (mermaid.live üzerinde render edilebilir)

```mermaid
flowchart TB
    User[Kullanici / Browser]

    subgraph Edge["Edge / TLS"]
        CF[Cloudflare\nFull SSL]
        NG[nginx + certbot\ntracker.avesitesi.xyz]
    end

    subgraph VDS["VDS - Docker (shared-db network)"]
        App[FastAPI container\nsporkreatin-app :5001 -> :8000]
        PG[(PostgreSQL 16\nmerkezi container)]
    end

    subgraph Obs["Observability (opsiyonel/bonus)"]
        Prom[Prometheus /metrics]
        Graf[Grafana - 3 panel]
        Jaeger[Jaeger - OTel trace]
    end

    subgraph CI["CI/CD - GitHub Actions"]
        GH[lint -> test -> newman -> build]
    end

    Deploy[vds-deploy MCP\nbuild -> aktar -> container -> nginx+SSL]

    User -->|HTTPS| CF
    CF -->|443 origin-cert| NG
    NG -->|reverse proxy :5001| App
    App -->|JWT httpOnly cookie ile oturum| User
    App --> PG
    App -.metrics.-> Prom
    Prom --> Graf
    App -.traces OTEL_ENABLED.-> Jaeger

    GH -. image .-> Deploy
    Deploy -->|deploy| VDS
```

## Katmanlar

| Katman | Bileşen | Sorumluluk |
|---|---|---|
| Edge | Cloudflare + nginx | TLS sonlandırma, reverse proxy |
| Compute | FastAPI container | REST API + Jinja2 UI + auth |
| Veri | PostgreSQL (merkezi) | User + Entry CRUD, kullanıcı-izole |
| Telemetri | Prometheus + Grafana | Metrik & 3 panel |
| Tracing | Jaeger + OTel | Distributed trace (OTEL_ENABLED ile) |
| Pipeline | GitHub Actions | lint → test → newman → build |
| Deploy | vds-deploy MCP | build → aktar → container → nginx + SSL |

> **Not:** `k8s/` (Deployment + Service + ConfigMap + Secret) ve `helm/` manifestleri
> repoda bonus olarak duruyor; canlı deploy VDS Docker ile yapılıyor (sadelik + maliyet).
> Migration container açılışında `docker-entrypoint.sh` → `alembic upgrade head` ile otomatik koşar.
