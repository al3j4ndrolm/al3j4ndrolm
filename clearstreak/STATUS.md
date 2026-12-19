# Clearstreak – work status

Branch: `claude/optimistic-albattani-rmug2i` · app lives in `clearstreak/`

## Done (code complete, verified)
- Expo SDK 58 app: onboarding quiz → hard paywall → Today / Why / Progress / Settings, SOS breathing, relapse sheet, Face ID lock with app-switcher privacy cover
- Premium design: Instrument Serif display + SF Pro, warm paper/ink palette, sage accent, light + dark
- Custom paywall (RevenueCat offerings): trial timeline + reminder, annual default, savings anchor, one-time exit offer (`exit_offer`), trial shown only to eligible users, Ask to Buy (pending) handled
- Why wall: photo/note cards, shown again during SOS
- Engagement notifications: daily check-in, hard-hour nudge, re-engagement, milestones, weekly summary (max 2/day, local only)
- Delight: motion, haptics, sounds (respect the silent switch and Reduce Motion)
- Logic audit: double-tap guards, races, edge-case math
- Store copy (`store/metadata.md`), 5 screenshots (`store/screenshots/`, regenerate with `node scripts/store-screenshots.js`), privacy policy (`docs/privacy.html`), launch steps (`LAUNCH.md`)

## Checks (last run)
- `npx tsc --noEmit` ✓ · `npx eslint src` ✓ · `EXPO_OFFLINE=1 npx expo export --platform ios` ✓
- Layout QA: 104 screens (light/dark, 402×874 and 375×667): 0 overlap/clipping/contrast/tap-size issues
- Double-tap regression suite: all pass

## Left for a human (see LAUNCH.md)
1. Delete the unused template files `App.tsx` and `index.ts` (entry is `expo-router/entry`)
2. Apple Developer account, App Store Connect app + 3 subscriptions
3. RevenueCat project, offerings `default` and `exit_offer`, public key in `eas.json`
4. Publish `docs/` with GitHub Pages (privacy policy URL)
5. `eas init`, `npm run build:ios`, `npm run submit:ios`
6. On a real device: check sounds, haptics, Face ID and notifications before submitting
