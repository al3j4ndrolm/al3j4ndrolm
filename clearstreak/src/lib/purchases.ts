import { Platform } from 'react-native';
import Purchases, {
  type CustomerInfo,
  INTRO_ELIGIBILITY_STATUS,
  LOG_LEVEL,
  PURCHASES_ERROR_CODE,
  type PurchasesPackage,
} from 'react-native-purchases';
import { create } from 'zustand';
import { ENTITLEMENT_ID, EXIT_OFFERING_ID, REVENUECAT_IOS_KEY } from './config';
import { scheduleTrialReminder } from './notifications';

type ProState = {
  status: 'loading' | 'pro' | 'free';
  /** Dev-only unlock so the app is usable without a RevenueCat key (simulator, web preview). */
  devUnlock: () => void;
};

export const usePro = create<ProState>()((set) => ({
  status: 'loading',
  devUnlock: () => {
    if (__DEV__) set({ status: 'pro' });
  },
}));

export const purchasesAvailable = Platform.OS === 'ios' && REVENUECAT_IOS_KEY.length > 0;

const hasPro = (info: CustomerInfo) => info.entitlements.active[ENTITLEMENT_ID] !== undefined;
const apply = (info: CustomerInfo) => usePro.setState({ status: hasPro(info) ? 'pro' : 'free' });

let configured = false;

export async function initPurchases() {
  if (!purchasesAvailable) {
    usePro.setState({ status: 'free' });
    return;
  }
  if (!configured) {
    if (__DEV__) Purchases.setLogLevel(LOG_LEVEL.DEBUG);
    Purchases.configure({ apiKey: REVENUECAT_IOS_KEY });
    Purchases.addCustomerInfoUpdateListener(apply);
    configured = true;
  }
  try {
    apply(await Purchases.getCustomerInfo());
  } catch {
    // Offline on first launch: RevenueCat has no cache yet. Treat as free; the listener fixes it later.
    usePro.setState({ status: 'free' });
  }
}

/* ------------------------------------------------------------------ */
/* Plans                                                               */
/* ------------------------------------------------------------------ */

export type Plan = {
  id: 'annual' | 'weekly';
  pkg: PurchasesPackage | null; // null in the dev preview
  price: number;
  priceString: string; // localized, e.g. "$39.99"
  perWeekString: string | null; // localized weekly equivalent, annual only
  unit: 'year' | 'week';
  trialDays: number | null; // set only when this user is eligible for the free trial
};

export type PaywallData = {
  plans: Plan[]; // annual first (the default selection)
  exitOffer: Plan | null; // shown once, if the user backs out of the purchase sheet
  savingsPercent: number | null; // annual vs weekly, per week
};

function trialDaysOf(pkg: PurchasesPackage): number | null {
  const intro = pkg.product.introPrice;
  if (!intro || intro.price !== 0) return null;
  const n = intro.periodNumberOfUnits;
  switch (intro.periodUnit) {
    case 'DAY':
      return n;
    case 'WEEK':
      return n * 7;
    case 'MONTH':
      return n * 30;
    default:
      return null;
  }
}

function toPlan(pkg: PurchasesPackage, id: Plan['id'], eligible: boolean): Plan {
  const p = pkg.product;
  return {
    id,
    pkg,
    price: p.price,
    priceString: p.priceString,
    perWeekString: id === 'annual' ? p.pricePerWeekString : null,
    unit: id === 'annual' ? 'year' : 'week',
    trialDays: eligible ? trialDaysOf(pkg) : null,
  };
}

function savings(annual?: Plan, weekly?: Plan) {
  if (!annual || !weekly || weekly.price <= 0) return null;
  const pct = Math.round((1 - annual.price / 52 / weekly.price) * 100);
  return pct >= 10 ? pct : null;
}

/** Preview data for development builds without a RevenueCat key. Never used in production. */
const DEV_PREVIEW: PaywallData = {
  plans: [
    { id: 'annual', pkg: null, price: 39.99, priceString: '$39.99', perWeekString: '$0.77', unit: 'year', trialDays: 7 },
    { id: 'weekly', pkg: null, price: 5.99, priceString: '$5.99', perWeekString: null, unit: 'week', trialDays: null },
  ],
  exitOffer: { id: 'annual', pkg: null, price: 24.99, priceString: '$24.99', perWeekString: '$0.48', unit: 'year', trialDays: 7 },
  savingsPercent: 87,
};

export async function loadPaywall(): Promise<PaywallData | null> {
  if (!purchasesAvailable) return __DEV__ ? DEV_PREVIEW : null;

  const offerings = await Purchases.getOfferings();
  const current = offerings.current;
  if (!current) return null;
  const exit = offerings.all[EXIT_OFFERING_ID]?.annual ?? null;

  const pkgs = [current.annual, current.weekly, exit].filter((x): x is PurchasesPackage => !!x);
  let eligibility: Record<string, { status: INTRO_ELIGIBILITY_STATUS }> = {};
  try {
    eligibility = await Purchases.checkTrialOrIntroductoryPriceEligibility(pkgs.map((x) => x.product.identifier));
  } catch {
    // Unknown eligibility: StoreKit still applies the trial at purchase if eligible; we just don't promise it.
  }
  // Promise a free trial only when StoreKit confirms eligibility (App Review guideline 3.1.2).
  // If unsure, the trial is still applied at checkout when eligible; we just don't advertise it.
  const isEligible = (pkg: PurchasesPackage) =>
    eligibility[pkg.product.identifier]?.status === INTRO_ELIGIBILITY_STATUS.INTRO_ELIGIBILITY_STATUS_ELIGIBLE;

  const annual = current.annual ? toPlan(current.annual, 'annual', isEligible(current.annual)) : undefined;
  const weekly = current.weekly ? toPlan(current.weekly, 'weekly', isEligible(current.weekly)) : undefined;
  const plans = [annual, weekly].filter((x): x is Plan => !!x);
  if (!plans.length) return null;

  return {
    plans,
    exitOffer: exit ? toPlan(exit, 'annual', isEligible(exit)) : null,
    savingsPercent: savings(annual, weekly),
  };
}

/** 'pending': Ask to Buy / deferred payment, or a purchase with no active entitlement yet. */
export type PurchaseOutcome = 'purchased' | 'cancelled' | 'pending';

export async function purchase(plan: Plan): Promise<PurchaseOutcome> {
  if (!plan.pkg) {
    // Only the dev preview has no package; production always loads real packages.
    if (!__DEV__) throw new Error('This plan is unavailable right now.');
    usePro.getState().devUnlock();
    return 'purchased';
  }
  try {
    const { customerInfo } = await Purchases.purchasePackage(plan.pkg);
    apply(customerInfo);
    const ent = customerInfo.entitlements.active[ENTITLEMENT_ID];
    if (ent?.periodType === 'TRIAL' && ent.expirationDate) {
      scheduleTrialReminder(new Date(ent.expirationDate), `${plan.priceString}/${plan.unit}`).catch(() => {});
    }
    // A completed transaction without the entitlement is not a cancel: never show the exit offer for it.
    return hasPro(customerInfo) ? 'purchased' : 'pending';
  } catch (e) {
    const err = e as { code?: string; userCancelled?: boolean };
    if (err.userCancelled || err.code === PURCHASES_ERROR_CODE.PURCHASE_CANCELLED_ERROR) return 'cancelled';
    if (err.code === PURCHASES_ERROR_CODE.PAYMENT_PENDING_ERROR) return 'pending';
    throw e;
  }
}

export async function restorePurchases(): Promise<boolean> {
  if (!purchasesAvailable) return false;
  const info = await Purchases.restorePurchases();
  apply(info);
  return hasPro(info);
}
