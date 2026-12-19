# Enhancements: small moments of delight

Principles: calm, never gamey. Motion is short (150–450 ms), ease-out or soft spring, and gives feedback rather than decoration. Sounds are original, soft, and under a second. They follow the iOS silent switch and the Settings → Sounds toggle. With Reduce Motion on, every animation falls back to a fade or a static state.

| # | Moment | Effect | Why it feels good | Cost |
|---|---|---|---|---|
| 1 | Any button press | Spring scale to 0.98 and back, plus the existing selection haptic | Physical, "real object" feedback the way Apple's controls behave | S |
| 2 | Choosing an option (onboarding, SOS, relapse) | Checkmark scales and fades in (180 ms) | Confirms the choice without noise | S |
| 3 | Each onboarding question | Question and options fade in and rise 8 pt | Calm pacing; every screen feels considered | S |
| 4 | Plan screen | "Saved" and "hours" numbers count up from 0 (900 ms, ease-out) | Makes the payoff feel earned and tangible | S |
| 5 | Paywall plan switch | The selected card springs (1 → 1.015 → 1) and the radio dot pops | Satisfying, decisive selection | S |
| 6 | Today, on open | A greeting by time of day above the overline ("Good evening") | Warm and personal; the app notices you | XS |
| 7 | Today, day count changes | The new number rolls up (odometer-style slide and fade) | Progress you can see happen | S |
| 8 | Milestone reached since last visit | Sage ring pulse and six petals drifting out from the number, warm 3-note chime, success haptic, caption "1 week free." Once per milestone | Celebration that matches the brand: quiet and meaningful | M |
| 9 | "I resisted it" | Success haptic, soft two-note chime, and a brief "Well done. That's one more beaten." before closing | Rewards the most important behaviour in the app | S |
| 10 | SOS breathing | Soft low swell at each inhale (optional via Sounds), haptic on each phase change | Guides the breath when your eyes are closed | S |
| 11 | Relapse sheet | Content fades in gently (no sound) | Non-judgmental; a slip should feel held, not punished | XS |
| 12 | Why wall | Cards fade and rise in a 40 ms stagger on first view | Like pinning photos one by one | S (proposed to main: different owner) |

Rejected: confetti bursts, streak-loss shaking, an idle shimmer on the progress line, and sound on every tap. They're too busy for a calm app, and repeated sounds get muted fast.

## Status

Items 1–11 are implemented. Item 12 (Why wall stagger) was sent to the main agent as a ready-to-paste patch, because `why.tsx` belongs to the Why wall helper.
- Motion helpers: `src/components/motion.tsx` (FadeIn, PopIn, CountUp, Rolling, useSelectSpring, Bloom). Animations use the native driver on iOS.
- Reduce Motion: `src/lib/useReducedMotion.ts`. With it on, there's no movement: fades only, the bloom is just the ring, and numbers appear without counting up.
- Sounds: `src/lib/sound.ts` plays `assets/sounds/*.m4a`. Settings → Feel → Sounds turns them off. They respect the silent switch, mix with music, and are silent on web.
