# Launch Clearstreak tonight (iOS)

Stack: Expo SDK 58 + Expo Router · RevenueCat (StoreKit 2 + remote paywall) · EAS Build/Submit (cloud, no Xcode required).

"Tonight" means **submitted for review tonight**. Apple reviews most apps within 24 hours, so it should be live in 1–2 days.
**Blocker:** you need an active Apple Developer Program membership ($99/yr). A new enrollment can take 24–48 h to approve.

## 1. Apple (App Store Connect), ~30 min
1. **Apps → + New App**: iOS, name `Clearstreak: Quit Habit Tracker`, bundle ID `com.bizarrdev.clearstreak` (register it under Certificates, Identifiers & Profiles first, or let `eas build` register it in step 4), SKU `clearstreak-ios`.
2. **Monetization → Subscriptions**: create group `Clearstreak Pro` with
   - `clearstreak_pro_annual`: 1 year, $39.99, Introductory Offer = Free, 1 week
   - `clearstreak_pro_weekly`: 1 week, $5.99
   - `clearstreak_pro_annual_offer`: 1 year, $24.99, Introductory Offer = Free, 1 week (the one-time exit offer, optional)
   Fill in the display name and description, and upload a review screenshot of the paywall for each.
3. **Users and Access → Integrations → In-App Purchase**: generate a key (.p8) for RevenueCat. Note its Key ID and Issuer ID.
4. Sign the **Paid Apps agreement** and fill in tax and banking details (Business). Subscriptions don't work until you do.

## 2. RevenueCat, ~20 min
1. Create a project and add an **App Store** app with the bundle ID. Upload the In-App Purchase key (.p8).
2. **Products**: import both product IDs.
3. **Entitlements**: create `pro` and attach both products.
4. **Offerings**: create `default` (mark it current) with packages `$rc_annual` → annual and `$rc_weekly` → weekly.
5. **Exit offer (optional, recommended)**: create an offering named exactly `exit_offer` with one `$rc_annual` package → `clearstreak_pro_annual_offer`. The app shows it once, when someone backs out of the App Store sheet. Leave it out and the app skips the offer.
   No RevenueCat Paywall template is needed: the app has its own native paywall, which reads prices and trials from these offerings.
6. **API keys**: copy the public iOS key (`appl_…`) and put it in `eas.json` in place of `appl_REPLACE_WITH_REVENUECAT_PUBLIC_KEY`. It's a public key, so committing it is fine.

## 3. Privacy policy URL, ~5 min
Put `docs/` on GitHub Pages so `https://al3j4ndrolm.github.io/clearstreak/privacy.html` resolves. The easiest way is a public `clearstreak` repo with Pages set to serve `main /docs`.

## 4. Build and upload, ~25 min (runs in the cloud)
```bash
cd clearstreak
npm install
npx eas-cli@latest login
npx eas-cli@latest init            # links the project and writes the projectId into app.json
npm run build:ios                  # EAS creates certs/profiles; log in with your Apple ID when asked
npm run submit:ios                 # uploads the build to App Store Connect / TestFlight
```

## 5. Test on TestFlight, ~15 min
Install from TestFlight, go through onboarding, then buy annual. TestFlight uses the sandbox, so it's free. Check that the app unlocks, **Restore** works, and reminders and Face ID work.

## 6. Submit, ~20 min
1. Paste the copy from `store/metadata.md`: name, subtitle, keywords, description, review notes.
2. Upload the five 6.9" screenshots from `store/screenshots/` (1320×2868, in file order). Apple scales them down for smaller iPhones.
3. Fill in App Privacy and the age rating (see `store/metadata.md`).
4. On the version page, under **In-App Purchases and Subscriptions**, add all three subscriptions (including the exit offer). **Your first subscriptions must be submitted with an app version.**
5. Select the build → **Add for Review** → **Submit**.

## Local development
```bash
npx expo start --web           # quick UI preview; "Continue" on the paywall unlocks in dev
npx eas-cli@latest build -p ios --profile development   # dev client for a simulator or device (RevenueCat needs native)
npm run typecheck && npm run lint
```

## After launch (what works in this category)
- **Short-form video (TikTok, Reels, Shorts)** is the main acquisition channel for quit apps. Post daily: "Day N without vaping" style content, or hire UGC creators.
- **Apple Search Ads** on keywords like "quit vaping" or "sobriety counter". Start at $20/day, then scale whatever has a CAC under your 60-day revenue per install.
- **Paywall experiments** in RevenueCat: test trial length and price without shipping an update.
- **Ship weekly**: a home-screen widget and a "streak share card" are the next highest-impact features.
