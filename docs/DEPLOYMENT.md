# VDS Dağıtım Rehberi — SporKreatin Takip

Bu rehber, uygulamayı bir VDS (Ubuntu/Debian varsayılır) üzerinde **Docker Compose +
Nginx + HTTPS** ile, internete açık ve güvenli şekilde yayınlamak içindir.

Mimari: Internet → **Nginx (443/HTTPS)** → `127.0.0.1:8000` (app container) → Postgres (container, dışarı kapalı).

---

## 0. Ön koşullar
- VDS'e SSH erişimi (tercihen SSH key ile, parola ile root login kapalı).
- Bir alan adı (örn. `takip.alanadin.com`) ve DNS yönetimi.
- VDS'te Docker + Docker Compose plugin kurulu.

```bash
# Docker kurulumu (yoksa)
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # tekrar login gerekebilir
```

---

## 1. Kodu VDS'e al
```bash
git clone <repo-url> sporkreatin && cd sporkreatin
```

## 2. Secret'ları ayarla (`.env`)
```bash
cp .env.example .env
# Güçlü değerler üret:
openssl rand -hex 32          # -> JWT_SECRET
openssl rand -base64 24       # -> POSTGRES_PASSWORD
nano .env
```
`.env` içinde **mutlaka** değiştir:
- `JWT_SECRET` — yukarıdaki rastgele değer.
- `POSTGRES_PASSWORD` ve `DATABASE_URL` içindeki şifre — **aynı** güçlü değer.
- `COOKIE_SECURE=true` (HTTPS arkasında).
- `OTEL_ENABLED=false`.

> `.env` `.gitignore`'dadır, asla commit edilmez.

## 3. Uygulamayı başlat
```bash
docker compose -f docker-compose.prod.yml up -d --build
```
- Container başlarken **otomatik `alembic upgrade head`** çalışır (şema kurulur/güncellenir).
- VDS'te zaten eski (tek kullanıcılı) `entries` verisi varsa korunur; **ilk kayıt olan
  hesap** bu eski verileri devralır (orphan adoption).

Kontrol:
```bash
docker compose -f docker-compose.prod.yml ps
docker logs sporkreatin-app | head -n 20      # migration loglarını görün
curl -s http://127.0.0.1:8000/health          # {"status":"ok"}
```

> Postgres portu (5432) ve app portu (8000) **yalnızca localhost/iç ağ**da; internete açık değil.

---

## 4. Nginx + HTTPS (Let's Encrypt)

### 4.1 Nginx kur
```bash
sudo apt update && sudo apt install -y nginx
```

### 4.2 DNS
Alan adının **A kaydını** VDS'in public IP'sine yönlendirin. `dig +short takip.alanadin.com`
ile yayıldığını doğrulayın.

### 4.3 Reverse proxy konfigürasyonu
`/etc/nginx/sites-available/sporkreatin`:
```nginx
server {
    listen 80;
    server_name takip.alanadin.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```
```bash
sudo ln -s /etc/nginx/sites-available/sporkreatin /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 4.4 Ücretsiz SSL (certbot)
```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d takip.alanadin.com
```
Certbot HTTP→HTTPS yönlendirmesini ve otomatik yenilemeyi kurar. Test:
```bash
curl -sI https://takip.alanadin.com/health
```

> HTTPS aktif olunca `.env`'de `COOKIE_SECURE=true` kalmalı (cookie yalnızca HTTPS'te gönderilir).

---

## 5. Firewall (ufw)
```bash
sudo ufw allow OpenSSH        # 22
sudo ufw allow 'Nginx Full'   # 80 + 443
sudo ufw enable
sudo ufw status
```
- **Açık**: 22, 80, 443.
- **Kapalı (dışarıya)**: 8000, 5432, 3000, 9090, 16686 — bunlar yalnızca iç ağda.

### Sunucu sıkılaştırma (öneri)
- `/etc/ssh/sshd_config`: `PermitRootLogin no`, `PasswordAuthentication no` (SSH key ile).
- Otomatik güvenlik güncellemeleri: `sudo apt install unattended-upgrades`.

---

## 6. Yedekleme (Postgres)
VDS tek nokta arızadır; düzenli dump alın.
```bash
# Tek seferlik
docker exec sporkreatin-postgres pg_dump -U sporkreatin sporkreatin > backup_$(date +%F).sql

# Cron (her gün 03:00)
0 3 * * * docker exec sporkreatin-postgres pg_dump -U sporkreatin sporkreatin \
  | gzip > /home/USER/backups/sporkreatin_$(date +\%F).sql.gz
```
Geri yükleme:
```bash
cat backup.sql | docker exec -i sporkreatin-postgres psql -U sporkreatin -d sporkreatin
```

---

## 7. Güncelleme (yeni sürüm deploy)
```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
# entrypoint yeni migration'ları otomatik uygular
```

---

## 8. Yayın öncesi kontrol listesi (özet)
- [ ] `.env` dolduruldu; `JWT_SECRET` ve `POSTGRES_PASSWORD` güçlü ve **commit edilmedi**.
- [ ] `COOKIE_SECURE=true`.
- [ ] `docker compose -f docker-compose.prod.yml up -d --build` çalışıyor, `/health` 200.
- [ ] Migration logları temiz (`docker logs sporkreatin-app`).
- [ ] Nginx + Let's Encrypt HTTPS aktif (tarayıcıda yeşil kilit).
- [ ] ufw: yalnızca 22/80/443 açık; 8000 ve 5432 dışarıdan erişilemiyor.
- [ ] İlk kayıt yapıldı → eski veriler (varsa) bu hesaba devredildi.
- [ ] `pg_dump` cron yedeği kuruldu.
```bash
# Dışarıdan port kapalı mı? (başka bir makineden)
nc -zv VDS_IP 5432   # bağlanmamalı
nc -zv VDS_IP 8000   # bağlanmamalı
```
