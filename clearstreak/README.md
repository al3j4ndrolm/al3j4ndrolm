# Clearstreak

Private, on-device iOS app for quitting any habit: live streak, urge SOS (guided breathing + trigger log), trigger insights, milestones, reminders and a Face ID lock. Monetized with a hard paywall after a personalized onboarding quiz (RevenueCat).

- **Stack:** Expo SDK 58, Expo Router (native tabs), Zustand + AsyncStorage, RevenueCat, EAS Build/Submit
- **Code:** routes in `src/app`, logic in `src/lib`, UI in `src/components`
- **Ship it:** see [LAUNCH.md](LAUNCH.md). Store copy is in `store/metadata.md`, screenshots in `store/screenshots/`

```bash
npm install
npx expo start --web     # preview
npm run typecheck && npm run lint
```
