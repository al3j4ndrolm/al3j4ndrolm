import { Platform } from 'react-native';
import Purchases, { type CustomerInfo, LOG_LEVEL } from 'react-native-purchases';
import RevenueCatUI, { PAYWALL_RESULT } from 'react-native-purchases-ui';
import { create } from 'zustand';
import { ENTITLEMENT_ID, REVENUECAT_IOS_KEY } from './config';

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

/** Shows the RevenueCat paywall (configured remotely in the RevenueCat dashboard). Returns true when unlocked. */
export async function showPaywall(): Promise<boolean> {
  if (!purchasesAvailable) return false;
  const result = await RevenueCatUI.presentPaywall({ displayCloseButton: true });
  if (result === PAYWALL_RESULT.PURCHASED || result === PAYWALL_RESULT.RESTORED) {
    apply(await Purchases.getCustomerInfo());
    return true;
  }
  return false;
}

export async function restorePurchases(): Promise<boolean> {
  if (!purchasesAvailable) return false;
  const info = await Purchases.restorePurchases();
  apply(info);
  return hasPro(info);
}
