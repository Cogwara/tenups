# TENUPS Mobile App (React Native + Expo — iPhone Liquid Glass UI)

Native Android & iOS companion application for **TENUPS — The World, Ranked.**, powered by the exact same Django REST API (`https://tenups-api.vercel.app/api/v1`) as the Next.js website.

## Features
- **iPhone Liquid Glass UI/UX**: Native translucent `expo-blur` (`BlurView`) frosted cards, floating glass tab bar dock, light & dark theme adaptation, and tactile iOS haptics.
- **Shared JWT Authentication**: Encrypted token storage via `expo-secure-store` (`/auth/login/`, `/auth/register/`, `/auth/logout/`).
- **Offline Reading**: Saving any Top 10 ranking caches the full article & 10-to-1 countdown locally via `AsyncStorage` for 100% offline access.
- **Engagement**: Reader Poll voting (separate from editorial rankings), article likes, native iOS/Android sharing, reading history, and currency preferences (`USD`, `NGN`, `GBP`, `EUR`).
- **Push Notifications**: `expo-notifications` registration syncing device push tokens to `PATCH /api/v1/reader/profile/`.
- **Deep Linking**: `tenups://` scheme + Universal Links (`https://tenups.vercel.app/article/*` & `/category/*`).

## Quick Start (Expo Go)
```bash
cd mobile
npm install
npx expo start
```
Scan the QR code with **Expo Go** on iPhone or Android.

## Production Android / iOS Builds (EAS)
```bash
npm install -g eas-cli
eas login
eas build --platform android --profile preview   # Generates installable APK
eas build --platform ios --profile production    # App Store IPA
```
