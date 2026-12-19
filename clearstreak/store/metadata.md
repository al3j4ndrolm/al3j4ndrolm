# App Store Connect metadata (copy/paste)

**Name (30):** Clearstreak: Quit Habit Tracker
**Subtitle (30):** Quit vaping, scrolling & more
**Category:** Health & Fitness (secondary: Lifestyle)
**Bundle ID:** com.bizarrdev.clearstreak · **SKU:** clearstreak-ios
**Privacy Policy URL:** https://al3j4ndrolm.github.io/clearstreak/privacy.html
**Support URL:** https://al3j4ndrolm.github.io/clearstreak/privacy.html (or any page with a contact email)

**Keywords (100, comma-separated, no spaces):**
`quit,sober,streak,vape,smoking,nofap,addiction,counter,sobriety,habit,breaker,craving,detox,urge,clean`

**Promotional text (170):**
Every urge you beat counts. Track your streak to the second, see the money and hours you get back, and get through cravings with a 60-second breathing SOS.

**Description:**
```
Quit the habit that's holding you back: vaping, smoking, drinking, doomscrolling, porn, sugar, gambling, weed, or anything else.

Clearstreak builds a quitting plan around your triggers, your goals and your reasons, then keeps you on track every day.

LIVE STREAK
• Your streak counted to the second
• Milestones from 1 hour to 1 year
• Money saved and hours reclaimed, updated live

URGE SOS
• Hit the SOS button when a craving hits
• 60 seconds of guided breathing to ride it out
• Log the trigger and intensity so you learn your patterns

YOUR WHY WALL
• Pin photos and notes that remind you why you started
• They show up when a craving hits, right when you need them

DAILY CHECK-INS
• A gentle check-in at the time you choose
• A heads-up before your hardest hour of the day
• Milestone celebrations and a weekly summary

INSIGHTS
• Your top triggers, ranked
• Your high-risk time of day
• Full history of every streak

PRIVATE BY DESIGN
• No account, no sign-up
• Everything stays on your iPhone
• Optional Face ID lock

A slip isn't the end. Your best streak and history are always kept, so every restart is smarter than the last.

SUBSCRIPTION
Clearstreak Pro is an auto-renewing subscription. Payment is charged to your Apple ID at confirmation of purchase. It renews automatically unless cancelled at least 24 hours before the end of the current period. Manage or cancel any time in your App Store account settings.

Terms of Use: https://www.apple.com/legal/internet-services/itunes/dev/stdeula/
Privacy Policy: https://al3j4ndrolm.github.io/clearstreak/privacy.html
```

## Subscriptions (group: "Clearstreak Pro")

| Product ID | Duration | Price (US) | Intro offer |
|---|---|---|---|
| `clearstreak_pro_annual` | 1 year | $39.99 | 1-week free trial |
| `clearstreak_pro_weekly` | 1 week | $5.99 | none |
| `clearstreak_pro_annual_offer` | 1 year | $24.99 | 1-week free trial (one-time exit offer, offering `exit_offer`) |

Why: RevenueCat's 2026 data shows hard paywalls convert ~5x freemium, and longer trials convert better than <4-day ones. Lead with annual + trial; weekly is the anchor that makes annual look cheap. Test prices later with RevenueCat Experiments, no app update needed.

## App Privacy ("nutrition label")
- **Data used to track you:** None
- **Data linked to you:** Purchases → Purchase History (App Functionality), via RevenueCat. Check RevenueCat's "Apple App Privacy" doc page for its current guidance before submitting.
- Everything else: not collected (habit data never leaves the device).

## Age rating
Answer the questionnaire honestly. The app references alcohol, tobacco, drugs, gambling and pornography as habits to quit (no explicit content), so expect a mature rating such as 16+ or 18+.

## App Review notes
```
Clearstreak is a habit-quitting tracker. All user data is stored locally; there is no account or login.
Flow: onboarding questions → personalized plan → subscription paywall (RevenueCat/StoreKit) → app.
The paywall offers annual (1-week free trial) and weekly subscriptions and includes Restore Purchases, Terms and Privacy links.
If the paywall is dismissed once, a one-time discounted annual offer is shown (separate product, clearstreak_pro_annual_offer).
Please use a sandbox account to subscribe. After subscribing, try "I feel an urge" on the Today tab (guided breathing + urge log), the Why tab (add a note, or a photo from the library/camera; photos are copied into the app's own storage and never uploaded), the Progress tab, and Settings (reminders, sounds, Face ID lock, restore, erase data).
Notifications are local only (daily check-in, milestone, trial-ending reminder); nothing is sent to a server.
```
