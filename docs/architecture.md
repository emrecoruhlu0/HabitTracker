# Mimari Diyagram (kaynak)

> `docs/architecture.png` yerine geçici metin tasvir. PNG çıktısı için Excalidraw / draw.io / Mermaid kullanın ve repo'ya `architecture.png` olarak ekleyin.

## Mermaid kaynak (mermaid.live üzerinde render edilebilir)

```mermaid
flowchart LR
    User[Kullanıcı / Browser]

    subgraph K8s["Kubernetes (Minikube)"]
        direction TB
        Service[Service\n(NodePort 30080)]
        subgraph Deploy[Deployment - 2 replika]
            App1[FastAPI Pod 1]
            App2[FastAPI Pod 2]
        end
        CM[ConfigMap]
        Sec[Secret]
    end

    subgraph Data["Veri Katmanı"]
        PG[(PostgreSQL)]
        S3[(LocalStack S3)]
    end

    subgraph Obs["Observability"]
        Prom[Prometheus]
        Graf[Grafana]
        Jaeger[Jaeger - OTel]
    end

    subgraph CI["CI/CD"]
        GH[GitHub Actions]
    end

    User -->|HTTP| Service
    Service --> App1
    Service --> App2
    App1 --> PG
    App2 --> PG
    App1 --> S3
    App2 --> S3
    CM -.envFrom.-> App1
    Sec -.envFrom.-> App1

    App1 -.metrics.-> Prom
    App2 -.metrics.-> Prom
    Prom --> Graf
    App1 -.traces.-> Jaeger
    App2 -.traces.-> Jaeger

    GH -->|build & deploy| K8s
```

## Katmanlar

| Katman | Bileşen | Sorumluluk |
|---|---|---|
| Edge | NodePort Service | Cluster girişi |
| Compute | 2× FastAPI Pod | REST API + UI |
| Veri | PostgreSQL | Entry CRUD |
| Storage | LocalStack S3 | JSON yedek |
| Telemetri | Prometheus + Grafana | Metrik & dashboard |
| Tracing | Jaeger + OTel | Distributed trace |
| Pipeline | GitHub Actions | lint → test → build → deploy → smoke |
