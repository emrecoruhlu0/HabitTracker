# Sunum Hazırlık Guide — SporKreatin Takip

> Bu doküman, dönem projesi şartnamesine (Bölüm 8: Final Sunum) göre **sunuma kadar
> yapılması** ve **sunumda anlatılması** gereken her şeyi adım adım sıralar.
> Şartname ile projenin gerçek durumu (Minikube yerine **VDS Docker deploy**, mevcut
> eksikler) birleştirilmiştir.
>
> İlgili dokümanlar: [PROJE_OZET.md](PROJE_OZET.md) (kod hakimiyeti + Q&A cevapları),
> [DEPLOY_NOTLARI.md](DEPLOY_NOTLARI.md) (VDS deploy akışı).

---

## 0. Sunum Künyesi (şartnameden)

| | |
|---|---|
| Süre | **20 dakika** — hard cap, 20. dakikada slot biter |
| Yapı | 10 dk slayt + 7 dk canlı demo + 3 dk Q&A |
| Slot | Google Calendar booking, tek temsilci seçer |
| Hazırlık | Slot saatinin **5 dk öncesinde** Meet'te + ekran paylaşımı test edilmiş |
| Final teslim | 4 Haziran 2026 23:59 — repo'da kod + `docs/final-report.pdf` + `docs/slides.pdf` |

---

# BÖLÜM A — Sunumdan Önce YAPILACAKLAR

Şartname Bölüm 5'e göre repoda **zorunlu** çıktılar. Aşağıdakiler şu an eksik
([PROJE_OZET.md](PROJE_OZET.md) Bölüm 9).

## ☐ Adım 1 — Coverage'ı teyit et (5 dk)

Slayt ve raporda "coverage %X" yazacaksın. Önce gerçek sayıyı al:

```powershell
pytest --cov=src --cov-report=term-missing
```

- Çıkan yüzdeyi not al (şartname kuralı: **≥ %70**).
- **Son ölçüm (3 Haziran 2026): coverage %94.88 — 80 passed, 4 skipped.**
  (4 skipped = lokalde Docker gerektiren testcontainers testleri; CI'da koşar.)
- En düşük coverage'lı dosya: `src/services/backup.py` (%44, S3 yedek — opsiyonel/kullanılmıyor).
  Q&A'da "neden burası düşük?" sorulursa: S3 backup özelliği prod'da devre dışı,
  bu yüzden kasıtlı az test edildi.

> **Önemli düzeltme (yapıldı):** `.env` dosyasındaki VDS prod `DATABASE_URL` (host=postgres)
> lokal/CI testlerine sızıp integration testlerini çökertiyordu. `tests/conftest.py`
> en başında `DATABASE_URL` SQLite'a sabitlendi. Bu düzeltmeden önce coverage yanıltıcı
> şekilde %77 görünüyordu (testlerin yarısı çöküyordu); şimdi gerçek değer %94.88.

## ☑ Adım 2 — `docs/architecture.png` üret (zorunlu çıktı) — TAMAM

> ✅ Üretildi (güncel VDS + auth mimarisi). Kaynak: `docs/architecture.mmd`.
> Yeniden üretmek için: `npx -y @mermaid-js/mermaid-cli -i docs/architecture.mmd -o docs/architecture.png -b white -w 1600`

<details><summary>Orijinal manuel talimat (gerekmez, otomatik üretildi)</summary>

- Kaynak hazır: [docs/architecture.md](docs/architecture.md) (Mermaid).
- Araç: Excalidraw / Draw.io / Mermaid / PlantUML — **PNG** olarak `docs/`'a koy.
- Hızlı yol: `architecture.md` içindeki Mermaid'i https://mermaid.live 'da açıp PNG export et.

</details>

## ☑ Adım 3 — `docs/final-report.pdf` üret (zorunlu çıktı, 4-6 sayfa) — TAMAM

> ✅ Üretildi (`docs/final-report.pdf`, mimari görsel gömülü). Kaynak güncellendi:
> auth + VDS + gerçek sayılar (%94.88, 80 test, 29 endpoint). Şartname Bölüm 9'daki
> 7 başlığın tamamı var.
> Yeniden üretmek için: `npx -y md-to-pdf docs/final-report.md`
> (pandoc kuruluysa: `pandoc docs/final-report.md -o docs/final-report.pdf`)
>
> **Kontrol et:** PDF'i bir aç, mimari görselin göründüğünü ve 4-6 sayfa olduğunu doğrula.
> Bireysel proje olduğu için "İş Paylaşımı" bölümü ZORUNLU değil.

## ☑ Adım 4 — `docs/slides.pdf` hazırla (7-8 slayt) — TAMAM

> ✅ Üretildi (`docs/slides.pdf`, yatay A4, 9 slayt: kapak + 7 zorunlu başlık + kapanış).
> Kaynak: `docs/slides.md`. Mimari görsel slayt 2'de gömülü.
> İçerik **BÖLÜM B**'deki yapıyı izler.
>
> **İsteğe bağlı:** PowerPoint/Google Slides'da daha şık tasarım istersen `slides.md`
> içeriğini oraya kopyalayabilirsin; mevcut PDF teslim için yeterli.

## ☐ Adım 5 — Demo videosu çek + README'ye link koy ← **SENDE KALAN TEK İŞ**

- Canlı demo çökerse oynatılacak **yedek**. 5 dk ekran kaydı yeterli.
- README'de link yeri **hazır** (`🎬 Demo videosu:` satırı) — sadece linki yapıştır.
- Drive/YouTube'a yükle.
- İçerik: BÖLÜM C'deki demo akışının tamamı.

## ☐ Adım 6 — Demo ortamını önceden hazırla (sunumdan 30 dk önce)

- [ ] VDS canlı site açık: `tracker.avesitesi.xyz`
- [ ] İki test hesabı önceden oluşturulmuş (izolasyon demosu için)
- [ ] Terminal açık, `k6` kurulu, `pytest`/Playwright çalışır halde
- [ ] GitHub'da gösterilecek PR/branch hazır
- [ ] Yedek video bilgisayarda açık

---

# BÖLÜM B — Slaytlar (10 dk · ~1.5 dk/slayt)

Şartname Bölüm 8.3 zorunlu slayt yapısı.

### Slayt 1 — Problem & Çözüm
Habit Tracker API (konu #3): kullanıcı günlük spor + kreatin alışkanlığını takip eder,
streak hesaplanır. Domain bilinçli olarak basit; amaç **endüstri standardı test/deploy
pipeline** kurmak — şartnamenin istediği de bu.

### Slayt 2 — Mimari Diyagram
`docs/architecture.png`'i tam ekran göster. Tüm bileşenler tek sayfada:
servis, DB, AWS (LocalStack), deploy, monitoring.

### Slayt 3 — Test Stratejisi (test piramidi)
- **Unit** (taban): stats 14 + repository 7 + schemas 5
- **Integration**: API 12, Postgres testcontainers 2, S3 1, factory 2, migration 1
- **E2E** (Playwright): 6
- Toplam **80 test geçer** (+4 testcontainers, lokal Docker'da), coverage **%94.88**

### Slayt 4 — CI/CD Pipeline
`lint (ruff) → test (pytest + Postgres/LocalStack) → newman → build (multi-stage + smoke)`.
Deploy CI dışında `vds-deploy` MCP ile (build → aktar → container → nginx + SSL).

### Slayt 5 — Monitoring & Observability
Grafana 3 panel: request rate, p95 latency, 5xx ratio. + Bonus: OpenTelemetry/Jaeger trace.

### Slayt 6 — Sayılar
80 test (+4 testcontainers), coverage %94.88, k6 p95 latency, build süresi, deploy süresi.

### Slayt 7 — Öğrendiklerim & Zorluklar (3 madde)
Örnek: (1) Testcontainers ile production parity, (2) auth eklerken eski "sahipsiz" veriyi
devralma migration'ı, (3) Minikube'den VDS Docker'a geçiş kararı (sadelik + maliyet).

---

# BÖLÜM C — Canlı Demo Sırası (7 dk)

Şartname Minikube akışı önerir; sende **VDS Docker** olduğu için uyarlanmış hali:

1. **Canlı site** → kayıt ol / giriş yap (auth çalışıyor) — 1 dk
2. **Takvim** → spor/kreatin işaretle, sayfa yenile → veri kalıcı (Postgres) — 1 dk
3. **İzolasyon** → 2. hesapla gir, verilerin ayrı olduğunu göster — 1 dk
4. **PR + CI** → GitHub Actions yeşil: lint → test → newman → build — 1 dk
5. **k6 load test** → `k6 run perf/load-test.js`, p95 oku — 1 dk
6. **E2E** → `pytest tests/e2e -v --headed` — 1.5 dk
7. **Buffer / yedek video** — 0.5 dk

> ⚠️ Slayt 4 veya demoda **mutlaka belirt**: "Şartname Minikube istiyor; ben K8s
> manifestlerini repoda bonus olarak bıraktım ama gerçek deploy'u tek VDS'te merkezi
> Postgres'e bağlanan Docker container ile yaptım — daha sade ve ekonomik." Bu, mimari
> kararı savunduğunu gösterir.

---

# BÖLÜM D — Q&A Hazırlığı (3 dk)

Eğitmen repodan rastgele kod açıp "ne yapıyor?" soracak. Hazır cevaplar
[PROJE_OZET.md](PROJE_OZET.md) Bölüm 8'de. En kritik 4 soru:

- [ ] Şifreleri nasıl saklıyorsun? → **bcrypt** salt'lı hash
- [ ] Neden JWT + httpOnly cookie? → XSS'e karşı, stateless oturum
- [ ] Neden multi-stage Dockerfile? → küçük image, az saldırı yüzeyi
- [ ] Deploy çökerse rollback? → önceki image tag'ine `container_baslat`, DB migration geri uyumlu

Ayrıca hazır ol: "Coverage neden buradan düşük?", "Testcontainers vs mock neden?",
"Bir kullanıcı başkasının verisini görebilir mi?" (→ hayır, repo katmanı `user_id` filtreli).

---

# Öncelik Sırası (zaman darsa)

1. **Coverage teyidi** (Adım 1) — sayıyı her yerde kullanacaksın
2. **architecture.png** (Adım 2) — zorunlu çıktı
3. **slides.pdf** (Adım 4) — sunumun kalbi
4. **final-report.pdf** (Adım 3) — zorunlu çıktı
5. **Demo videosu** (Adım 5) — yedek

---

# Sunum Günü Son Kontrol Listesi

- [ ] Repo çalışır halde, son commit push'lanmış
- [ ] `docs/slides.pdf`, `docs/final-report.pdf`, `docs/architecture.png` repoda
- [ ] README'de demo video linki
- [ ] VDS site ayakta, 2 test hesabı hazır
- [ ] Terminal + k6 + Playwright hazır, GitHub PR açık
- [ ] Meet'e slottan 5 dk önce gir, ekran paylaşımını test et
