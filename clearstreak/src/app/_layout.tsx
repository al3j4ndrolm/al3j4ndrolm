import { SplashScreen, Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { AppLock } from '../components/AppLock';
import { habitById } from '../lib/habits';
import { configureNotificationHandler, syncNotifications } from '../lib/notifications';
import { initPurchases, usePro } from '../lib/purchases';
import { useStore } from '../lib/store';
import { colors } from '../lib/theme';

SplashScreen.preventAutoHideAsync();
configureNotificationHandler();

function useHydrated() {
  const [hydrated, setHydrated] = useState(useStore.persist.hasHydrated());
  useEffect(() => {
    if (hydrated) return;
    return useStore.persist.onFinishHydration(() => setHydrated(true));
  }, [hydrated]);
  return hydrated;
}

export default function RootLayout() {
  const hydrated = useHydrated();
  const pro = usePro((s) => s.status);
  const onboarded = useStore((s) => s.onboarded);
  const startAt = useStore((s) => s.startAt);
  const settings = useStore((s) => s.settings);
  const profile = useStore((s) => s.profile);

  useEffect(() => {
    initPurchases();
  }, []);

  const ready = hydrated && pro !== 'loading';
  useEffect(() => {
    if (ready) SplashScreen.hideAsync();
  }, [ready]);

  useEffect(() => {
    if (!hydrated || !onboarded) return;
    const label = profile.habit === 'custom' && profile.customName ? profile.customName : habitById(profile.habit).label;
    syncNotifications({ remindersOn: settings.remindersOn, reminderHour: settings.reminderHour, startAt, habitLabel: label }).catch(() => {});
  }, [hydrated, onboarded, startAt, settings.remindersOn, settings.reminderHour, profile.habit, profile.customName]);

  if (!ready) return null;

  const isPro = pro === 'pro';

  return (
    <>
      <StatusBar style="light" />
      <Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
        <Stack.Protected guard={!onboarded}>
          <Stack.Screen name="onboarding" />
        </Stack.Protected>
        <Stack.Protected guard={onboarded && !isPro}>
          <Stack.Screen name="paywall" options={{ gestureEnabled: false }} />
        </Stack.Protected>
        <Stack.Protected guard={onboarded && isPro}>
          <Stack.Screen name="(tabs)" />
          <Stack.Screen name="sos" options={{ presentation: 'fullScreenModal' }} />
          <Stack.Screen name="relapse" options={{ presentation: 'formSheet', sheetAllowedDetents: [0.75], sheetGrabberVisible: true }} />
        </Stack.Protected>
      </Stack>
      {onboarded && isPro && <AppLock />}
    </>
  );
}
