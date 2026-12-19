import * as Notifications from 'expo-notifications';
import { router } from 'expo-router';
import { useEffect, useRef, useState } from 'react';
import { AppState, Platform } from 'react-native';
import { habitById } from './habits';
import { useAppLocked } from '../components/AppLock';
import { ACTION_NEED_HELP, syncNotifications } from './notifications';
import { usePro } from './purchases';
import { useStore } from './store';

// expo-notifications has no response API on web (it throws); Platform never changes at runtime.
const useLastResponse: () => Notifications.NotificationResponse | null | undefined =
  Platform.OS === 'web' ? () => null : Notifications.useLastNotificationResponse;

/**
 * Keeps engagement notifications in sync with the user's state and routes notification taps.
 * - Rebuilds on launch, on every return to the foreground (so re-engagement notes only reach
 *   people who actually stopped opening the app) and whenever streak, urges or settings change.
 * - "I need help" (or tapping a high-risk nudge) opens Urge SOS.
 */
export function useEngagementNotifications(ready: boolean) {
  const onboarded = useStore((s) => s.onboarded);
  const startAt = useStore((s) => s.startAt);
  const settings = useStore((s) => s.settings);
  const profile = useStore((s) => s.profile);
  const urges = useStore((s) => s.urges);
  const isPro = usePro((s) => s.status) === 'pro';
  const [foregrounds, setForegrounds] = useState(0);

  useEffect(() => {
    const sub = AppState.addEventListener('change', (s) => {
      if (s === 'active') setForegrounds((n) => n + 1);
    });
    return () => sub.remove();
  }, []);

  const urgeKey = urges.length ? `${urges.length}:${urges[0].at}` : '0';
  const reasonsKey = profile.reasons.join('|');

  useEffect(() => {
    // `ready` means storage is hydrated and subscription status is known.
    // Not onboarded (e.g. right after "Erase all data"): sync an empty plan to cancel everything.
    if (!ready) return;
    const { profile: p, urges: u, settings: s } = useStore.getState();
    const habitLabel = p.habit === 'custom' && p.customName ? p.customName : habitById(p.habit).label;
    syncNotifications({
      isPro: isPro && onboarded,
      startAt: useStore.getState().startAt,
      habitLabel,
      reasons: p.reasons,
      costPerWeek: p.costPerWeek,
      minutesPerDay: p.minutesPerDay,
      urgeTimes: u.map((x) => x.at),
      settings: { remindersOn: s.remindersOn, reminderHour: s.reminderHour, riskNudges: s.riskNudges, milestoneAlerts: s.milestoneAlerts },
    });
  }, [
    ready,
    onboarded,
    isPro,
    startAt,
    urgeKey,
    reasonsKey,
    foregrounds,
    profile.habit,
    profile.customName,
    profile.costPerWeek,
    profile.minutesPerDay,
    settings.remindersOn,
    settings.reminderHour,
    settings.riskNudges,
    settings.milestoneAlerts,
  ]);

  // Route taps once the protected app screens are available. Each response is handled once.
  const response = useLastResponse();
  const handled = useRef<string | null>(null);
  const locked = useAppLocked((s) => s.locked);
  useEffect(() => {
    if (Platform.OS === 'web' || !response || !ready || !onboarded || !isPro) return;
    // Never open a screen above the Face ID lock; this re-runs once the user unlocks.
    if (useAppLocked.getState().locked) return;
    const key = `${response.notification.request.identifier}:${response.notification.date}:${response.actionIdentifier}`;
    if (handled.current === key) return;
    handled.current = key;
    const url = response.notification.request.content.data?.url;
    if (response.actionIdentifier === ACTION_NEED_HELP || url === '/sos') router.push('/sos');
  }, [response, ready, onboarded, isPro, locked]);
}
