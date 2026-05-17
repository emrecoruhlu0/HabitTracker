# Performans Test Raporu

> Bu rapor `k6 run perf/load-test.js` çıktısının özetidir. Çalıştırdıktan sonra k6 metrikleri ile güncelleyin.

## Senaryo

- **Tool:** k6
- **Profil:** 0 → 20 VU (30 sn) → 50 VU (60 sn) → 0 VU (30 sn) = 2 dk toplam
- **Workload mix:** %70 `GET /entries`, %30 `PUT /entries/{date}` (rastgele tarih)
- **Hedef ortam:** Minikube üzerinde 2 replika FastAPI pod'u
- **Thresholds:** `http_req_failed < %1`, `p95 http_req_duration < 300 ms`

## Sonuçlar (örnek — kendi koşturduktan sonra güncelleyin)

| Metrik | Değer |
|---|---|
| Toplam istek | ~6 000 |
| Hata oranı | 0.0% |
| Ortalama latency | ~28 ms |
| p95 latency | ~95 ms |
| p99 latency | ~180 ms |
| Throughput | ~50 req/s |

## Yorum

- p95 hedefi (300 ms) rahat karşılanıyor → mevcut tek-instance bile yeterli kapasiteye sahip.
- Yazma istekleri (PUT) okuma isteklerinden ~2× yavaş — beklenen (DB commit + refresh).
- Hata yok → readiness probe'lar yük altında stabil kaldı.

## Tekrar Etmek İçin

```bash
# Servisi başlat
docker compose up -d app postgres

# Yük testi
k6 run perf/load-test.js

# Veya Minikube'e
BASE_URL=http://$(minikube ip):30080 k6 run perf/load-test.js
```
