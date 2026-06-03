# Canlı Demo Script — 7 dakika

**Akış:** PR aç → CI → deploy → metric → E2E
**Kural:** 20. dakikada slot kapanır. Demo çökerse `docs/demo-video.md` linkindeki yedek video oynatılır (süre 7 dk'dan düşer).

---

## ⏱ SUNUM ÖNCESİ HAZIRLIK (slottan 10 dk önce — ekranda DEĞİL)

Bunları önceden yap, demo sırasında bekleme olmasın:

```bash
# 1. Minikube ayakta mı
minikube start
kubectl get nodes        # Ready görmeli

# 2. Image build + minikube'e yükle (docker pull beklenmez!)
minikube image build -t sporkreatin:latest .
# veya: eval $(minikube docker-env); docker build -t sporkreatin:latest .

# 3. Monitoring stack ayakta (Grafana/Prometheus demo için)
docker compose up -d prometheus grafana jaeger

# 4. Terminalleri aç ve hazırla:
#    Terminal A — git/PR
#    Terminal B — kubectl
#    Terminal C — pytest/playwright (E2E)
#    Tarayıcı sekmeleri: GitHub Actions, Grafana (localhost:3000), Jaeger (localhost:16686)

# 5. Demo branch'ini önceden hazırla ama PUSH ETME (canlı açacaksın)
git checkout -b demo/live-change
# küçük görünür bir değişiklik yap (örn. /health response'una version ekle)
git add -A && git commit -m "demo: health endpoint'e version alanı ekle"
git checkout main   # branch hazır bekliyor, sunumda push'layacaksın
```

> ✅ Ekran paylaşımını slottan 5 dk önce test et. Tüm üyeler Meet'te olsun.

---

## 🎬 CANLI DEMO (7 dk) — dakika dakika

### [0:00–1:30] Adım 1 — PR aç (Terminal A)
**Anlat:** "Küçük bir değişiklik yapıp PR açıyorum, pipeline'ı tetiklemek için."

```bash
git checkout demo/live-change
git push -u origin demo/live-change
gh pr create --title "Demo: health version alanı" --body "Canlı demo PR'ı" --base main
```
- Tarayıcıda **GitHub Actions** sekmesine geç → workflow'un **tetiklendiğini** göster.

### [1:30–3:30] Adım 2 — CI çalışıyor (tarayıcı: Actions)
**Anlat:** "5 aşamalı pipeline: lint → test → newman → build → deploy."
- Sırayla geçen job'ları göster:
  - **lint** (ruff) ✅
  - **test** → "32 test, %91 coverage, %70 gate'i geçti" cümlesini söyle
  - **newman** → Postman smoke
  - **build** → multi-stage Docker
- CI'ın bitmesini canlı beklemek **risklidir**. İki seçenek:
  - **(A) Hızlı job'ları göster**, sonra "build/deploy job'ı CI runner'da Minikube olmadığı için lokalde gösteriyorum" de ve Adım 3'e geç.
  - **(B)** Önceden başarıyla geçmiş bir run'ı yedek sekmede açık tut, gerekirse onu göster.

### [3:30–5:00] Adım 3 — Deploy (Terminal B — Minikube)
**Anlat:** "Aynı manifestler Minikube'e uygulanıyor. 2 replika, readiness/liveness probe'lu."

```bash
kubectl apply -f k8s/
kubectl get pods -w        # 2 pod Running olana kadar göster, sonra Ctrl+C
kubectl get svc sporkreatin   # NodePort 30080

# Servise eriş
minikube service sporkreatin --url
curl $(minikube service sporkreatin --url)/health   # değişikliğin canlıda olduğunu göster
```
> Helm bonusunu da söyle: "Aynı kaynaklar `helm install sporkreatin ./helm/sporkreatin` ile de paketli."

### [5:00–6:00] Adım 4 — Metric & Trace (tarayıcı: Grafana + Jaeger)
**Anlat:** "Her istek Prometheus'a metrik, Jaeger'a trace yayıyor."

> ⚠️ ÖNEMLİ: Metric ve trace'i **Compose app'i** (`localhost:8000`) üzerinden göster, Minikube'den DEĞİL.
> Sebebi: Minikube'de `OTEL_ENABLED=false` (k8s/configmap), o yüzden Minikube pod'u Jaeger'a trace YOLLAMAZ.
> Compose app'inde OTEL açık → Jaeger doluyor. Demo öncesi `docker compose up -d app postgres localstack prometheus grafana jaeger` ayakta olsun.

```bash
# Compose app'ine birkaç istek üret ki hem grafikte hem Jaeger'da hareket olsun
for i in {1..20}; do curl -s http://localhost:8000/entries > /dev/null; done
# Windows PowerShell: 1..20 | % { curl -s http://localhost:8000/entries }
```
- **Grafana** (localhost:3000) → dashboard'daki 3 paneli göster: **request rate**, **p95 latency**, **5xx ratio**.
- **Jaeger** (localhost:16686) → Service: `sporkreatin` seç → bir trace aç, FastAPI request span'ı + altında SQLAlchemy DB query span'ını göster → **OTel bonusu**.
- İstersen k6 sonucunu söyle: "k6 ile 50 VU yük testinde 9.969 istek, hata %0.03; p95 ≈ 475 ms — 300 ms hedefini OTEL/Jaeger export timeout'u yüzünden aştık, sebebi raporda yazılı" (`perf/report.md`).

### [6:00–7:00] Adım 5 — E2E (Terminal C — Playwright)
**Anlat:** "Gerçek tarayıcıda uçtan uca akış testi."

```bash
pytest tests/e2e/test_ui_flows.py -v
# 4 E2E testinin yeşil geçtiğini göster
```
**Kapanış cümlesi:** "PR'dan production-benzeri deploy'a kadar tüm pipeline otomatik; 32 test, %91 coverage, 50 VU yükte hata %0.03 (p95 ≈ 475 ms, hedef aşımının sebebi raporda analiz edildi), full observability."

---

## ⚠️ Risk Yönetimi (önemli)

| Risk | Önlem |
|---|---|
| CI canlıda yavaş/takılır | Yedek sekmede geçmiş başarılı run açık tut; (A) planına geç |
| Minikube pod ImagePull hatası | Image'ı önceden `minikube image build` ile yükle — **pull bekleme** |
| Grafana boş grafik | Demo öncesi birkaç istek atıp veri oluştur |
| Playwright browser eksik | Önceden `playwright install chromium` çalıştır |
| Her şey çöker | `docs/demo-video.md` → yedek 5 dk video oynat |

## Süre Disiplini
- Her adıma sadık kal, takılırsan **bir sonraki adıma geç** — eksik adım, sürenin bitmesinden iyidir.
- 7 dk'yı aşma; Q&A için 3 dk bırak.
