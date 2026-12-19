import { InstrumentSerif_400Regular, InstrumentSerif_400Regular_Italic, useFonts } from '@expo-google-fonts/instrument-serif';
import { SplashScreen, Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useSyncExternalStore } from 'react';
import { AppLock } from '../components/AppLock';
import { configureNotificationHandler } from '../lib/notifications';
import { initPurchases, usePro } from '../lib/purchases';
import { useStore } from '../lib/store';
import { useTheme } from '../lib/theme';
import { useEngagementNotifications } from '../lib/useEngagementNotifications';

SplashScreen.preventAutoHideAsync();
configureNotificationHandler();

// Race-free: reads the live flag and subscribes in one step, so a hydration that finishes
// between the first render and an effect can never leave the app stuck on the splash screen.
const subscribeHydration = (cb: () => void) => useStore.persist.onFinishHydration(cb);
const getHydrated = () => useStore.persist.hasHydrated();

function useHydrated() {
  return useSyncExternalStore(subscribeHydration, getHydrated, getHydrated);
}

export default function RootLayout() {
  const t = useTheme();
  const hydrated = useHydrated();
  const [fontsLoaded, fontError] = useFonts({ InstrumentSerif_400Regular, InstrumentSerif_400Regular_Italic });
  const pro = usePro((s) => s.status);
  const onboarded = useStore((s) => s.onboarded);

  useEffect(() => {
    initPurchases();
  }, []);

  const ready = hydrated && (fontsLoaded || !!fontError) && pro !== 'loading';
  useEffect(() => {
    if (ready) SplashScreen.hideAsync();
  }, [ready]);

  useEngagementNotifications(ready);

  if (!ready) return null;

  const isPro = pro === 'pro';

  return (
    <>
      <StatusBar style="auto" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: t.bg } }}>
        <Stack.Protected guard={!onboarded}>
          <Stack.Screen name="onboarding" />
        </Stack.Protected>
        <Stack.Protected guard={onboarded && !isPro}>
          <Stack.Screen name="paywall" options={{ gestureEnabled: false }} />
        </Stack.Protected>
        <Stack.Protected guard={onboarded && isPro}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="sos" options={{ presentation: 'fullScreenModal', animation: 'fade' }} />
          <Stack.Screen
            name="relapse"
            options={{ presentation: 'formSheet', sheetAllowedDetents: [0.8], sheetGrabberVisible: true, sheetCornerRadius: 28 }}
          />
          <Stack.Screen
            name="why-new"
            options={{ presentation: 'formSheet', sheetAllowedDetents: [0.92], sheetGrabberVisible: true, sheetCornerRadius: 28 }}
          />
        </Stack.Protected>
      </Stack>
      {onboarded && isPro && <AppLock />}
    </>
  );
}
