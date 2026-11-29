# TENUPS — The World, Ranked.

> **Discover More. Know More.**
> Global Digital Media, Top 10 Ranking, and Discovery Platform with strong representation of **Africa** and **Nigeria**.

---

## Architecture Overview

TENUPS is engineered with a strict **API-first, modular architecture** separating the Django REST backend from the Next.js frontend so that the exact same versioned API (`/api/v1/`) powers the public publication, the SaaS Admin Dashboard, and the upcoming **React Native (Expo)** Android & iOS mobile applications.

```
tenups/
├── backend/                  # Django 5.1 + DRF + PostgreSQL 16 + JWT + OpenAPI
│   ├── config/               # Settings (env-driven), URLs (/api/v1/, /api/docs/)
│   ├── apps/
│   │   ├── core/             # Pagination, structured error handling, seed_tenups
│   │   ├── accounts/         # Custom User, UserProfile, 6 RBAC Roles, JWT Rotation
│   │   ├── content/          # Categories, Articles, 10-to-1 RankingItems, Sources, Revisions, RSS
│   │   ├── engagement/       # Likes, Saves, History, Comments, Reader Poll Votes, Newsletter, Notifications
│   │   ├── ai_engine/        # Provider-independent AI Studio (Gemini, Groq, Ollama + fallback)
│   │   ├── media_library/    # Cloudinary + local fallback with copyright & attribution metadata
│   │   ├── monetisation/     # Configurable AdSense, Affiliate Click Tracking, Sponsored Campaigns
│   │   └── analytics/        # Dashboard telemetry, Search logs, AuditLog, Health Check
│   └── tests/                # Pytest integration, RBAC, AI guardrail, & mobile API tests
├── frontend/                 # Next.js 15 (App Router) + TypeScript + Tailwind + TanStack Query + Zustand
│   └── src/
│       ├── app/              # SSR Public Pages, SEO (sitemap/robots/manifest), SaaS /admin
│       ├── components/       # Brand wordmark, Editorial Cards, Interactive Voting/Comments, Admin Studio
│       ├── lib/              # SSR/Client API client
│       └── store/            # Zustand JWT auth state
├── docs/
│   ├── INSTALLATION.md       # Local development & Docker quickstart
│   ├── DEPLOYMENT.md         # Free-tier production deployment (Supabase + Vercel + Cloudinary + CI/CD)
│   └── MOBILE_APP_GUIDE.md   # Phase 6 React Native (Expo) integration specification
├── docker-compose.yml        # PostgreSQL + Django + Next.js local stack
└── .env.example              # Environment template (secrets never committed)
```

## Key Features Implemented

- **All 30 Database Models** in PostgreSQL with Django ORM migrations and indexes.
- **10 Core Content Categories**: World, Africa, Nigeria, Technology, Business, Entertainment, Sports, Science, History, Lifestyle.
- **Rich Demonstration Dataset**: 10 published Top 10 articles (100 ranked entries with facts, stats, and sources) clearly marked as demonstration content, plus draft/review/scheduled items.
- **Tenups AI Editorial Assistant**: Provider-independent adapter architecture for **Google Gemini**, **Groq**, and **Ollama** with automatic failover, token telemetry, and a hard guardrail ensuring AI drafts are **never auto-published**.
- **SaaS Admin Dashboard (`/admin`)**: All 20 operational modules including live Desktop/Mobile article preview, revision history, approval/scheduling workflow, media library, monetisation controls, AI configuration, and audit logs.
- **SEO & Discovery**: Server-side rendering, dynamic Open Graph & Twitter Cards, JSON-LD (`Article` + `BreadcrumbList`), XML Sitemap (`/sitemap.xml`), `robots.txt`, RSS Feed (`/api/v1/rss/`), and PWA manifest.
- **Transparent Monetisation & Reader Polls**: Reader-voted polls prevent duplicate votes and stay strictly separate from editorial rankings; ads, sponsors, and affiliate links carry clear disclosures.

## Demo Accounts (Seeded via `seed_tenups`)

Password for all seeded demo accounts: **`TenupsDemo2026!`**

| Role | Email | Access |
| --- | --- | --- |
| Super Admin | `admin@tenups.com` | Full Admin Dashboard, AI Config, Users, Publish |
| Editor | `editor@tenups.com` | Review, Approve, Schedule, Publish, AI Studio |
| Author | `amara.okafor@tenups.com` | Draft Articles, Research Briefs, AI Studio |
| Registered Reader | `reader@tenups.com` | Save Articles, Reading History, Likes, Polls |

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [Deployment & Free-Tier Production Guide](docs/DEPLOYMENT.md)
- [Mobile Application Development Guide (Phase 6 — React Native / Expo)](docs/MOBILE_APP_GUIDE.md)
