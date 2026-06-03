# SporKreatin — VDS Deploy Notlari (vds-deploy MCP ile)

Bu proje, merkezi postgres modeline uyarlanarak `vds-deploy` MCP motoru ile
deploy edilir. Projenin kendi `docker-compose.prod.yml`'i KULLANILMAZ (o kendi
postgres'ini ayaga kaldirir). Sadece Dockerfile build edilip container merkezi
`postgres` container'ina `shared-db` network'u uzerinden baglanir.

## Sabit bilgiler
- Tip: Python / FastAPI, ic port **8000**
- Dockerfile: hazir (multi-stage), entrypoint **alembic migration'i otomatik** yapar
- Domain: **tracker.avesitesi.xyz**
- DB modeli: merkezi `postgres` container + `shared-db` network
- DB adi/kullanici: `sporkreatin_db` / `sporkreatin_user` (db_olustur uretir)

## Deploy akisi (yeni Claude oturumunda)
1. `vds_kesfet()` -> bos dis_port (muhtemelen 5001), postgres + shared-db dogrula
2. `db_olustur('sporkreatin', onayli=False)` -> PLAN -> onay -> `onayli=True`
   - Donen SIFREYI .env'e kaydet, asagidaki DATABASE_URL'de kullan
3. `image_build_aktar('<bu klasor>', 'sporkreatin', onayli=False)` -> PLAN -> onay -> True
   - Mevcut Dockerfile build edilir, VDS'e aktarilir
4. `container_baslat('sporkreatin', 'sporkreatin', ic_port=8000, dis_port=<5001>, env={...}, onayli=False)`
   -> PLAN -> onay -> True
5. `nginx_config_uret('sporkreatin', 'tracker.avesitesi.xyz', <dis_port>, ssl=True)`
   -> donen sudo komutunu SEN VDS'te calistir (motor sudo yapamaz)
6. `saglik_kontrol('sporkreatin', dis_port=<5001>, yol='/health')` -> 200 bekle
7. `proje_kaydet('sporkreatin', {...}, onayli=False)` -> PLAN -> onay -> True

## container_baslat icin ENV (KRITIK uyarlama)
```
DATABASE_URL=postgresql+psycopg2://sporkreatin_user:<DB_OLUSTUR_SIFRESI>@postgres:5432/sporkreatin_db
JWT_SECRET=<openssl rand -hex 32 ile uret>
COOKIE_SECURE=true
COOKIE_SAMESITE=lax
OTEL_ENABLED=false
```
- host = `postgres` (merkezi container adi), network = `shared-db`
- Migration entrypoint'te otomatik kosar; ekstra adim gerekmez

## proje_kaydet icin kayit semasi
```python
{
  "tip": "python", "alt_tip": "fastapi",
  "yerel_yol": "<bu klasorun tam yolu>",
  "image_etiketi": "sporkreatin",
  "container": {"ad": "sporkreatin-app", "ic_port": 8000, "dis_port": <5001>,
                "network": "shared-db", "restart": "unless-stopped"},
  "db": {"host": "postgres", "ad": "sporkreatin_db", "kullanici": "sporkreatin_user",
         "sifre_ref": "env:SPORKREATIN_DB_PASSWORD", "port": 5432},
  "nginx": {"domain": "tracker.avesitesi.xyz", "ssl": True},
  "saglik_kontrolu": {"yol": "/health", "beklenen_kod": 200}
}
```

## DNS hatirlatmasi
`tracker.avesitesi.xyz` subdomain'inin VDS IP'sine (213.142.151.216) A kaydi
ile yonlendirilmis olmasi gerekir; yoksa nginx/certbot domaini dogrulayamaz.
```
