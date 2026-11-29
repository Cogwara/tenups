# TENUPS — Mobile Application Development Guide (Phase 6: React Native + Expo)

The TENUPS Django REST API (`/api/v1/`) was engineered from day one as the **single source of truth** for both the Next.js web application and future **Android & iOS** mobile applications built with **React Native + Expo**.

> **Architectural Rule**: Do NOT duplicate editorial, ranking, authentication, or voting business logic inside the mobile app. All state mutations must go through `/api/v1/`.

---

## 1. Shared REST API Endpoints for Mobile Clients

Base URL: `https://api.tenups.com/api/v1` (OpenAPI spec at `/api/schema/` and Swagger UI at `/api/docs/`).

### Authentication (JWT with Rotation)
- `POST /auth/register/` — Register a new `Registered Reader` account; returns `{ user, tokens: { access, refresh } }`.
- `POST /auth/login/` — Email + password login; returns `{ user, tokens }`.
- `POST /auth/refresh/` — Rotate refresh token (`{ refresh } -> { access, refresh }`). Store tokens securely in **`expo-secure-store`**.
- `POST /auth/logout/` — Blacklist refresh token on sign-out.
- `GET /auth/me/` & `PATCH /auth/me/` — Read/update user profile, followed categories, preferred currency (`USD`, `NGN`, `GBP`, `EUR`), and Expo push token.

### Articles, Categories & Search
- `GET /articles/featured/`, `/articles/trending/`, `/articles/latest/`, `/articles/popular/`
- `GET /articles/{slug}/` — Full Top 10 article with `ranking_items` (ordered 10 → 1), `key_facts`, `supporting_stats`, `sources`, `affiliate_links`, and user-specific `is_liked`, `is_saved`, `user_voted_item_id`.
- `GET /articles/related/{slug}/`
- `GET /categories/` & `GET /categories/{slug}/articles/?sort=latest|trending|popular`
- `GET /search/?q=...&category=...&article_type=...`

### Reader Engagement & Personalization
- `GET /reader/saved/` & `POST /reader/saved/` (`{ article_id }`) & `DELETE /reader/saved/{id}/`
- `GET /reader/history/`
- `GET /reader/notifications/` & `POST /reader/notifications/` (mark all read)
- `POST /articles/{id}/like/` (toggle)
- `POST /articles/{id}/share/` (`{ platform: "mobile_share" }`)
- `GET /articles/{id}/comments/` & `POST /articles/{id}/comments/`
- `POST /reader/votes/` (`{ article_id, ranking_item_id }`) — Reader Poll (independent of editorial ranking).

---

## 2. Offline Reading of Saved Articles

1. When a reader taps **Save** in Expo:
   - Call `POST /api/v1/reader/saved/` to sync with the backend.
   - Fetch the full article payload from `GET /api/v1/articles/{slug}/` and persist the JSON + cached thumbnails locally using **SQLite (`expo-sqlite`)** or **AsyncStorage + `expo-file-system`**.
2. When offline (`@react-native-community/netinfo`), load saved articles directly from local storage and queue likes/comments for sync on reconnect.

---

## 3. Push Notifications (Expo Push Service)

1. Request notification permissions with `expo-notifications` and obtain the `ExpoPushToken[...]`.
2. Register the token on the backend via:
   ```http
   PATCH /api/v1/reader/profile/
   Authorization: Bearer <access_token>
   {
     "push_device_token": "ExponentPushToken[...]",
     "push_notifications": true,
     "followed_category_slugs": ["nigeria", "africa", "technology"]
   }
   ```
3. The backend already creates `Notification` records on `article_published` and `followed_category_article` events, ready to dispatch via Expo Push API.

---

## 4. Deep Linking & Brand Identity

- **Universal Links / App Links**: Map `https://tenups.com/article/{slug}` and `https://tenups.com/category/{slug}` directly to Expo Router screens (`app/article/[slug].tsx`, `app/category/[slug].tsx`).
- **Brand Tokens**:
  - Primary Navy: `#0F172A`
  - Accent Orange: `#F97316`
  - Background: `#F8FAFC` (Light) / `#0B1120` (Dark)
  - App Icon: Derived from `frontend/public/tenups-icon.svg`.
