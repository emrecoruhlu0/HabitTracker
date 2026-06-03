# Performans Test Raporu

> Bu rapor `k6 run perf/load-test.js` çıktısının özetidir. Son koşum: **2026-06-03**.

## Senaryo

- **Tool:** k6 (Docker imajı `grafana/k6` üzerinden, kurulum gerekmeden)
- **Profil:** 0 → 20 VU (30 sn) → 50 VU (60 sn) → 0 VU (30 sn) = 2 dk toplam
- **Workload mix:** %70 `GET /entries`, %30 `PUT /entries/{date}` (rastgele tarih)
- **Hedef ortam:** Docker Compose üzerinde tek FastAPI instance (`app:8000`), Postgres 16,
  k6 aynı compose network'ünde koşturuldu
- **Thresholds:** `http_req_failed < %1`, `p95 http_req_duration < 300 ms`

## Sonuçlar (2026-06-03 koşumu)

| Metrik | Değer |
|---|---|
| Toplam istek | 9 969 |
| Throughput | ~83 req/s |
| Hata oranı | **%0.03** (9969'da 3) |
| Ortalama latency | 212.8 ms |
| Medyan latency | 198.2 ms |
| p90 latency | 413.6 ms |
| **p95 latency** | **475.5 ms** |
| Maks latency | 1469 ms |
| Yazma (PUT) p95 | 492.2 ms |
| VU (maks) | 50 |

### Threshold sonucu

| Threshold | Hedef | Sonuç | Durum |
|---|---|---|---|
| `http_req_failed` | < %1 | %0.03 | ✅ Geçti |
| `http_req_duration p95` | < 300 ms | 475.5 ms | ❌ Kaldı |

## Yorum

- **Hata oranı hedefi rahat karşılanıyor** (%0.03) — uygulama 50 eşzamanlı VU altında
  neredeyse hiç hata vermeden ayakta kaldı.
- **p95 latency hedefi (300 ms) aşıldı (475 ms).** Tek instance + her PUT'ta DB commit
  yükü altında 50 VU'da gecikme yükseliyor. Bu koşumda OpenTelemetry tracing açıktı ve
  Jaeger'a export sürekli timeout'a düşüyordu (`jaeger:4317 UNAVAILABLE`); bu retry'lar
  istek başına ek gecikme yaratmış olabilir. OTEL kapalı / Jaeger erişilebilir bir koşum
  daha düşük p95 verebilir.
- Yazma istekleri (PUT p95 ≈ 492 ms) okumalardan beklendiği gibi daha yavaş (DB commit).

### İyileştirme önerileri
- Yatay ölçek (2+ replika) veya tek instance'ta worker sayısını artırmak.
- OTEL export'unu async/batch yapmak ya da yük testinde tracing'i kapatmak.
- PUT yolunda gereksiz `refresh`/commit'leri azaltmak.

## Tekrar Etmek İçin

```bash
# Servisi başlat
docker compose up -d app postgres localstack

# k6 kurulu ise
k6 run perf/load-test.js

# k6 kurulu değilse — Docker imajıyla, compose network'ünde
docker run --rm -v "$PWD/perf:/perf" \
  --network sporkreatintakip_default \
  -e BASE_URL=http://app:8000 \
  grafana/k6 run --summary-export=/perf/summary.json /perf/load-test.js
```

> Not: Windows'ta `host.docker.internal:8000` üzerinden bağlanmak host'taki başka bir
> servise düşüp 401 verebilir; k6'yı **compose network'ünde `app:8000`** ile koşturmak
> en güvenilir yol.
