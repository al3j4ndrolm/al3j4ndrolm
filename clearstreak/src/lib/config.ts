// Public, non-secret values. RevenueCat "appl_" keys are designed to ship in the app binary.
const rawKey = process.env.EXPO_PUBLIC_REVENUECAT_IOS_KEY ?? '';
export const REVENUECAT_IOS_KEY = rawKey.startsWith('appl_') && !rawKey.includes('REPLACE') ? rawKey : '';
export const ENTITLEMENT_ID = 'pro';

// Host docs/ with GitHub Pages and use the same URLs in App Store Connect.
export const PRIVACY_URL = 'https://al3j4ndrolm.github.io/clearstreak/privacy.html';
// Apple's standard EULA, accepted by App Review for auto-renewable subscriptions.
export const TERMS_URL = 'https://www.apple.com/legal/internet-services/itunes/dev/stdeula/';
export const SUPPORT_EMAIL = 'lopezalejandro5b@gmail.com';
export const MANAGE_SUBSCRIPTIONS_URL = 'https://apps.apple.com/account/subscriptions';

// RevenueCat offering shown once when a user backs out of the purchase sheet (optional).
export const EXIT_OFFERING_ID = 'exit_offer';
