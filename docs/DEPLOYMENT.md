# TENUPS — Production Deployment & Free-Tier Strategy

TENUPS is architected to launch with **minimal operating expenses** using modular, replaceable free-tier cloud providers.

## Recommended Free-Tier Stack

| Component | Recommended Free-Tier Provider | Notes & Upgrade Triggers |
| --- | --- | --- |
| **PostgreSQL Database** | **Supabase** (Free Tier) | Set `DATABASE_URL` with `?sslmode=require`. Upgrade when DB exceeds 500 MB or needs dedicated compute. |
| **Next.js Frontend** | **Vercel** (Hobby Free Tier) | Auto-deploys from GitHub `main`. Set `NEXT_PUBLIC_API_BASE_URL` and `NEXT_PUBLIC_SITE_URL`. |
| **Django REST API** | **Render / Railway / Koyeb** (Free/Starter) or VPS Docker | Runs `gunicorn config.wsgi:application --workers 3`. Note: free web dynos may cold-start; upgrade (~$7/mo) for always-on production traffic. |
| **Media CDN** | **Cloudinary** (Free Tier) | Set `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET`. Automatic resizing & WebP/AVIF delivery. |
| **AI Editorial Engine** | **Google Gemini** (Primary) + **Groq** (Fallback) + **Ollama** (Local) | API keys live exclusively in backend environment variables. Automatic provider failover handles rate limits. |
| **Source Control & CI** | **GitHub + GitHub Actions** (Free) | Included `.github/workflows/ci.yml` runs backend & frontend tests on every push. |

---

## Production Security Checklist

1. Set `DJANGO_ENV=production` and `DJANGO_DEBUG=False`.
2. Generate a strong random `DJANGO_SECRET_KEY` (50+ characters).
3. Restrict `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` to your production domains (`https://tenups.com`, `https://api.tenups.com`).
4. Enforce HTTPS (handled automatically by Vercel, Render, and `SECURE_SSL_REDIRECT=True` in `config/settings.py`).
5. Rotate JWT refresh tokens (`ROTATE_REFRESH_TOKENS=True`, `BLACKLIST_AFTER_ROTATION=True` — enabled by default).
6. Never commit `.env` files or expose AI/Cloudinary keys to `NEXT_PUBLIC_*` variables.
7. Run `python manage.py collectstatic --noinput` during backend deployment (served via WhiteNoise).

---

## Database Backup Strategy

- **Supabase Managed Backups**: Enable daily automated snapshots in Supabase Dashboard (Pro tier adds Point-in-Time Recovery).
- **Automated `pg_dump` Backup Script** (free on any host or GitHub Actions scheduled workflow):
  ```bash
  pg_dump "$DATABASE_URL" --format=custom --no-owner --file="tenups_backup_$(date +%Y%m%d_%H%M%S).dump"
  ```
- **Restore Procedure**:
  ```bash
  pg_restore --clean --if-exists --no-owner --dbname="$DATABASE_URL" tenups_backup_YYYYMMDD.dump
  ```

---

## Health Monitoring & Scheduled Publishing

- Monitor `GET https://api.tenups.com/api/v1/health/` (returns `200 OK` when DB is reachable, `503` if degraded).
- Configure a recurring cron job (every 5 minutes) to execute:
  ```bash
  python manage.py publish_scheduled_articles
  ```
