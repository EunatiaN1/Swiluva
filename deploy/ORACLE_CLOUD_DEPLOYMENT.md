# Deploying Swiluva to Oracle Cloud Always Free (ARM64)

Target host: **Oracle Cloud Always Free Ampere A1 (`VM.Standard.A1.Flex`)** — 2 OCPU, 12 GB RAM, Ubuntu 24.04 LTS (`aarch64` / `linux/arm64`).

## 1. ARM64 Image Verification

Every image in `docker-compose.yml` supports `linux/arm64`:

| Service | Image / Base | `linux/arm64` Confirmed |
|---|---|---|
| `db` | `timescale/timescaledb-ha:pg16` (PostgreSQL 16 + PostGIS + TimescaleDB) | Yes (official multi-arch manifest) |
| `redis` | `redis:7-alpine` | Yes (official multi-arch) |
| `nginx` | `nginx:1.27-alpine` | Yes (official multi-arch) |
| `backend` | `python:3.12-slim` | Yes (official multi-arch) |
| `inference` | `python:3.12-slim` | Yes (official multi-arch) |
| `web-admin` | `node:22-alpine` -> `nginx:1.27-alpine` | Yes (official multi-arch) |

Verify on the host before starting:
```bash
docker manifest inspect timescale/timescaledb-ha:pg16 | grep -A2 arm64
docker manifest inspect redis:7-alpine | grep -A2 arm64
docker manifest inspect nginx:1.27-alpine | grep -A2 arm64
```

## 2. Oracle VCN Security List & OS Firewall (`ufw` / `iptables`)

1. In Oracle Cloud Console -> **Networking -> Virtual Cloud Networks -> Default Security List**, add Ingress Rules:
   - TCP `22` (SSH — restrict to operator CIDR)
   - TCP `80` (HTTP / Let's Encrypt ACME challenge) — `0.0.0.0/0`
   - TCP `443` (HTTPS API, Web Admin, WhatsApp & Africa's Talking USSD webhooks) — `0.0.0.0/0`
2. On Ubuntu 24.04 (Oracle images include restrictive default `iptables` rules):
```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

## 3. Nginx + Let's Encrypt SSL Setup

Point DNS A-records `api.swiluva.org` and `admin.swiluva.org` to the Oracle public IP, then obtain certificates:
```bash
sudo apt-get update && sudo apt-get install -y certbot
sudo certbot certonly --standalone -d api.swiluva.org -d admin.swiluva.org --agree-tos -m ops@swiluva.org
```
Start the stack:
```bash
cp .env.example .env  # Fill in production secrets & GEMINI_KEY_TIER=paid (if enabling Gemini)
docker compose up -d --build
```

## 4. Scheduled Jobs (systemd timer)

Install the 6-hourly pipeline timer (weather snapshot, NDVI update, hazard zones, feed regeneration, outbreak detection, alert dispatch):
```bash
sudo cp deploy/systemd/swiluva-jobs.service /etc/systemd/system/
sudo cp deploy/systemd/swiluva-jobs.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now swiluva-jobs.timer
```

## 5. Oracle Always Free Idle-Prevention Cron

Oracle may reclaim Always Free Ampere instances if 7-day 95th-percentile CPU, network, and memory utilisation all fall below 10%. Add to root crontab (`sudo crontab -e`):
```cron
0 */4 * * * /opt/swiluva/deploy/scripts/idle_prevent.sh >> /var/log/swiluva-idle.log 2>&1
```

## 6. Daily Database Backups to Attached Block Volume

Mount your attached Oracle Block Volume at `/mnt/swiluva-backups`, make executable, and schedule daily at 02:15 UTC:
```bash
chmod +x /opt/swiluva/deploy/scripts/backup_db.sh /opt/swiluva/deploy/scripts/idle_prevent.sh
```
Crontab entry:
```cron
15 2 * * * /opt/swiluva/deploy/scripts/backup_db.sh >> /var/log/swiluva-backup.log 2>&1
```

## 7. Webhook Endpoints (Public HTTPS)

- **WhatsApp Business Cloud API:** `https://api.swiluva.org/api/webhooks/whatsapp` (GET verification + POST inbound messages/photos)
- **Africa's Talking USSD Gateway:** `https://api.swiluva.org/api/webhooks/ussd` (POST form callback)
