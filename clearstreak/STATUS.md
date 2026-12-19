# Clearstreak – work status (resume point)

Branch: `claude/optimistic-albattani-rmug2i` · app lives in `clearstreak/`

## Done
- Expo SDK 58 app: onboarding quiz → hard paywall → Today / Why / Progress / Settings, SOS breathing, relapse sheet, Face ID lock
- Premium redesign: Instrument Serif display + SF Pro, warm paper/ink palette, sage accent, light + dark
- Custom paywall (RevenueCat offerings): trial timeline + reminder, annual default, savings anchor, one-time exit offer (`exit_offer` offering), trial-ending reminder notification
- New icon (light/dark/tinted), splash (light/dark), App Store screenshots generator
- Store copy (`store/metadata.md`), privacy policy (`docs/privacy.html`), launch steps (`LAUNCH.md`)

## In progress (parallel helpers)
- [ ] Layout QA: overlap, clipping and contrast fixes across all screens
- [ ] "Why" wall: photos/notes tab (`src/lib/wall.ts`, `src/app/(tabs)/why.tsx`, `src/app/why-new.tsx`)
- [ ] Engagement notifications (`src/lib/notificationPlan.ts`, `src/lib/notifications.ts`, `src/lib/useEngagementNotifications.ts`)
- [ ] Logic-bug audit: double taps, races, edge-case math

## Remaining before deploy
1. Integration pass: `npx tsc --noEmit`, `npx eslint src`, `EXPO_OFFLINE=1 npx expo export --platform ios`
2. Full click-through on web (light/dark, 402×874 and 375×667): zero console errors, no overlaps
3. Regenerate store screenshots (scratchpad `store2.js`, or rebuild from `store/` if the scratchpad is gone) and add a Why-wall shot
4. Update `store/metadata.md` and `LAUNCH.md` for the Why tab, notifications, exit offer and RevenueCat setup
5. Commit and push
6. Human-only steps: Apple Developer account, App Store Connect products, RevenueCat key in `eas.json`, `eas build` / `eas submit` (see LAUNCH.md)
