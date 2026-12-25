# Deployment Guide — DigitalOcean + CloudFlare

**Target:** `marinssolutions.com` on DigitalOcean Droplet  
**Droplet Spec:** Basic Premium Intel, 2 vCPU, 4 GB RAM, 120 GB SSD, 4 TB bandwidth  
**Cost:** ~$24-42/month (droplet) + CloudFlare Free ($0)

For a company profile on its own server, see [Company deployment](COMPANY_DEPLOYMENT.md).

---

## 1. Prerequisites

Before deploying, ensure you have:

- [ ] DigitalOcean account with a Droplet provisioned
- [ ] `marinssolutions.com` configured in CloudFlare DNS
- [ ] GitHub repository with the Alter-Ego code
- [ ] SSH access to the droplet (root or sudo user)

---

## 2. GitHub Secrets (for CI/CD)

Go to **Settings → Secrets and variables → Actions** and add:

| Secret              | Description                                                                                                                                           |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `DO_HOST`           | Your droplet's public IP address                                                                                                                      |
| `DO_USER`           | SSH username (e.g. `root` or `deploy`)                                                                                                                |
| `DO_SSH_KEY`        | Private SSH key (pem format)                                                                                                                          |
| `POSTGRES_USER`     | Database username (default: `rag_user`)                                                                                                               |
| `POSTGRES_PASSWORD` | Strong random password                                                                                                                                |
| `POSTGRES_DB`       | Database name (default: `rag_db`)                                                                                                                     |
| `PINECONE_API_KEY`  | Pinecone API key                                                                                                                                      |
| `OPENAI_API_KEY`    | OpenAI API key                                                                                                                                        |
| `ANTHROPIC_API_KEY` | Anthropic API key                                                                                                                                     |
| `SECRET_KEY`        | JWT signing key (`openssl rand -hex 32`)                                                                                                              |
| `ANON_SECRET_KEY`   | Anonymous token key (`openssl rand -hex 32`)                                                                                                          |
| `REDIS_PASSWORD`    | Redis auth (AE-0302, `openssl rand -hex 32`) — required; Redis and the backend fail closed without it |
| `LANGFUSE_CLOUD_PUBLIC_KEY` | Langfuse Cloud project public key (`pk-lf-…`), optional: tracing is off without it (AE-0545) |
| `LANGFUSE_CLOUD_SECRET_KEY` | Langfuse Cloud project secret key (`sk-lf-…`), optional: tracing is off without it (AE-0545) |

Repository variable `LANGFUSE_CLOUD_HOST` (optional): the Langfuse Cloud region, `https://cloud.langfuse.com` (EU,
default) or `https://us.cloud.langfuse.com` (US).

Repository variable `SCHEDULER_URL` (optional): the public Cal.com link that `/book` continues to, for example
`https://cal.com/<user>/<event>`. It must be an https address on cal.com, the scheduler the privacy pages name. Anything
else, or empty, means `/book` offers LinkedIn instead. The deploy writes it to `.env` and `docker-compose.prod.yml`
passes it to the frontend and the backend container, so a change needs a deploy. The public chat reads the open times
of the event from Cal.com's public API, without a key; for that the link needs the form `https://cal.com/<user>/<event>`
(no team or organization). With any other value the chat links to `/book`. The Cal.com event needs a booking question whose
identifier is set by hand to `service`; the site fills it with `assessment`, `sprint`, `fractional`, `partner` or
`unsure`. A "Select" question needs exactly those options, a "Short text" one needs none.

---

## 3. Initial Server Setup

SSH into your droplet and run the automated deployment script:

```bash
ssh root@<DROPLET_IP>
curl -fsSL https://raw.githubusercontent.com/YOUR_USER/alter-ego/main/scripts/deploy.sh | bash
```

Or manually step-by-step:

### 3.1 Install Dependencies

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git nginx certbot python3-certbot-nginx
```

### 3.2 Install Docker

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
```

### 3.3 Clone Repository

```bash
git clone https://github.com/YOUR_USER/alter-ego.git /opt/alter-ego
cd /opt/alter-ego
```

### 3.4 Create Environment File

**Secret files must be mode 600, owned by root (AE-0301).** The deploy
workflow writes `.env` under `umask 077` and ends with a stat assertion
(`scripts/deploy/check-env-permissions.sh`) that **fails the deploy** if
`/opt/alter-ego/.env` or `/opt/alter-ego/backend/.env` is not `600 root`, or
if any plaintext `.env.backup.*` exists in `/opt/alter-ego`. Never create
world-readable copies of these files. Rotation runbook:
[ae-0301-key-rotation-runbook.md](ae-0301-key-rotation-runbook.md).

```bash
umask 077
cat > /opt/alter-ego/.env << 'EOF'
POSTGRES_USER=rag_user
POSTGRES_PASSWORD=$(openssl rand -base64 32)
POSTGRES_DB=rag_db
PINECONE_API_KEY=your_key
OPENAI_API_KEY=your_key
ANTHROPIC_API_KEY=your_key
SECRET_KEY=$(openssl rand -hex 32)
ANON_SECRET_KEY=$(openssl rand -hex 32)
ALLOWED_ORIGINS=https://marinssolutions.com
EOF
```

### 3.5 Obtain SSL Certificate

```bash
sudo certbot --nginx -d marinssolutions.com -d www.marinssolutions.com
```

### 3.6 Deploy Application

```bash
cd /opt/alter-ego
docker compose -f docker-compose.prod.yml up -d --build
```

---

## 4. CloudFlare DNS Configuration

1. Log in to [CloudFlare Dashboard](https://dash.cloudflare.com)
2. Select `marinssolutions.com`
3. Go to **DNS → Records**
4. Add an `A` record:
   - Name: `@` (root domain)
   - IPv4 address: `<your-droplet-ip>`
   - Proxy status: **Orange cloud** (Proxied)
5. Add another `A` record:
   - Name: `www`
   - IPv4 address: `<your-droplet-ip>`
   - Proxy status: **Orange cloud** (Proxied)
6. Go to **SSL/TLS → Overview**
7. Set encryption mode to **Full (strict)**

---

## 5. Verify Deployment

```bash
# Check application health
curl -s https://marinssolutions.com/health | jq .

# Check container status
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f

# Check SSL certificate
openssl s_client -connect marinssolutions.com:443 -servername marinssolutions.com </dev/null
```

---

## 6. Updates & Rollbacks

### Automatic (GitHub Actions)

Push to `main` branch triggers automatic deployment:

```bash
git push origin main
```

### Manual

```bash
ssh root@<DROPLET_IP>
cd /opt/alter-ego
git pull origin main
docker compose -f docker-compose.prod.yml down
docker compose -f docker-compose.prod.yml up -d --build
```

### Rollback

```bash
cd /opt/alter-ego
git log --oneline -5
git reset --hard <PREVIOUS_COMMIT>
docker compose -f docker-compose.prod.yml up -d --build
```

---

## 7. Monitoring

### View Logs

```bash
# All services
docker compose -f docker-compose.prod.yml logs -f

# Backend only
docker compose -f docker-compose.prod.yml logs -f backend

# Nginx access logs
docker compose -f docker-compose.prod.yml exec nginx tail -f /var/log/nginx/access.log
```

### Check Resource Usage

```bash
docker stats
```

### Database Backups

```bash
# Manual backup
docker compose -f docker-compose.prod.yml exec postgres pg_dump -U rag_user rag_db > backup_$(date +%Y%m%d).sql

# Automated (add to crontab)
0 2 * * * cd /opt/alter-ego && docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U rag_user rag_db > /backups/rag_db_$(date +\%Y\%m\%d).sql
```

### Client Addresses and Rate Limits

The backend's rate limits (login and change-password: 5 per minute) key on the visitor's address:

- nginx reads the visitor from `CF-Connecting-IP`, only when the peer is a Cloudflare range (`set_real_ip_from` in
  `nginx/nginx.conf.ssl`). It sends `X-Forwarded-For: $remote_addr` upstream, never an appended client-supplied header.
- The Cloudflare ranges are a pinned list (checked 2026-11-01), not fetched at deploy time, so a Cloudflare outage can
  never break a deploy. To refresh: copy <https://www.cloudflare.com/ips-v4> and <https://www.cloudflare.com/ips-v6>
  into the `set_real_ip_from` lines of both `nginx/nginx.conf.ssl` and `nginx/nginx.conf`, run
  `docker run --rm -v "$PWD/nginx/nginx.conf.ssl:/etc/nginx/nginx.conf:ro" nginx:alpine nginx -t`, and ship it as a
  normal PR. A missing range only makes those visitors key on the Cloudflare edge again (no spoofing risk). The
  weekly `Cloudflare Ranges (Weekly)` workflow (`.github/workflows/cloudflare-ranges.yml`, Mondays 06:00 UTC, or run
  it by hand) compares both configs with the published lists via `python3 scripts/ci/check_cloudflare_ranges.py`. A
  red run lists the added and removed ranges in its log and step summary; exit 2 means a list could not be fetched,
  not that the ranges match.
- nginx has the fixed address `172.18.200.10` on the pinned compose network (`172.18.0.0/16`, dynamic addresses from
  `172.18.0.0/17` only). The backend runs uvicorn with `--proxy-headers` and `FORWARDED_ALLOW_IPS=127.0.0.1,172.18.200.10`,
  so it trusts `X-Forwarded-For` from nginx and nobody else.
- Server-side calls from the frontend container (the no-JavaScript `/auth/login` form) reach `backend:8000` directly and
  key on the frontend container. nginx's per-visitor `limit_req` on `/auth/login` covers that path.

Check: `docker compose -f docker-compose.prod.yml logs --tail=50 backend` shows visitor addresses on `/api/auth/*`, not
`172.18.200.10`.

---

## 8. Troubleshooting

| Issue                      | Solution                                                                                                                                    |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| SSL certificate error      | Run `sudo certbot renew --force-renewal`                                                                                                    |
| 502 Bad Gateway            | Check backend health: `docker compose -f docker-compose.prod.yml ps`                                                                        |
| WebSocket not connecting   | Verify Nginx proxy config includes `upgrade` headers                                                                                        |
| CORS errors                | Check `ALLOWED_ORIGINS` in `.env` matches domain                                                                                            |
| Database connection failed | Verify `.env` credentials match PostgreSQL container                                                                                        |
| Out of memory              | Upgrade droplet or add swap: `sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile` |

---

## 9. Security Checklist

- [ ] UFW firewall enabled (`sudo ufw status`)
- [ ] SSH key authentication only (no password)
- [ ] Fail2Ban installed (`sudo apt install fail2ban`)
- [ ] Automatic security updates (`sudo apt install unattended-upgrades`)
- [ ] Docker socket not exposed
- [ ] `.env` file permissions: `chmod 600 .env`
- [ ] **Only compose-managed containers running** (`docker ps` shows nothing outside `docker-compose.prod.yml`; ad-hoc test containers are removed in the session that creates them — AE-0304, see [ae-0304-orphan-container-removal.md](ae-0304-orphan-container-removal.md))
- [ ] SSL certificate auto-renewal configured
- [ ] Database backups scheduled
- [ ] No secrets committed to git

---

## 10. Cost Breakdown

| Service                            | Monthly Cost      |
| ---------------------------------- | ----------------- |
| DigitalOcean Droplet (2vCPU/4GB)   | ~$24              |
| CloudFlare (DNS + SSL + CDN)       | $0                |
| Pinecone (serverless, low traffic) | ~$0-5             |
| OpenAI API                         | ~$5-20            |
| Anthropic API                      | ~$5-20            |
| **Total**                          | **~$34-69/month** |

---

_Last updated: 2026-04-28_
