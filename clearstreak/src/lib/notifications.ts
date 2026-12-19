import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';
import { MILESTONES } from './habits';

const enabled = Platform.OS !== 'web';

export function configureNotificationHandler() {
  if (!enabled) return;
  Notifications.setNotificationHandler({
    handleNotification: async () => ({
      shouldShowBanner: true,
      shouldShowList: true,
      shouldPlaySound: false,
      shouldSetBadge: false,
    }),
  });
}

export async function requestNotificationPermission(): Promise<boolean> {
  if (!enabled) return false;
  const current = await Notifications.getPermissionsAsync();
  if (current.granted) return true;
  const res = await Notifications.requestPermissionsAsync();
  return res.granted;
}

/**
 * Rebuilds every local notification from current state. Idempotent: call after any change
 * to the streak start, reminder settings or habit.
 */
export async function syncNotifications(opts: {
  remindersOn: boolean;
  reminderHour: number;
  startAt: number;
  habitLabel: string;
}) {
  if (!enabled) return;
  await Notifications.cancelAllScheduledNotificationsAsync();
  const { granted } = await Notifications.getPermissionsAsync();
  if (!granted || !opts.remindersOn) return;

  await Notifications.scheduleNotificationAsync({
    content: {
      title: 'Daily check-in',
      body: `Still going strong? Tap to see your streak without ${opts.habitLabel.toLowerCase()}.`,
    },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DAILY, hour: opts.reminderHour, minute: 0 },
  });

  // Milestone celebrations: the next few upcoming ones (iOS caps pending notifications at 64).
  const now = Date.now();
  const upcoming = MILESTONES.filter((m) => opts.startAt + m.ms > now + 60_000).slice(0, 5);
  for (const m of upcoming) {
    await Notifications.scheduleNotificationAsync({
      content: { title: `🎉 ${m.label} free!`, body: 'You hit a new milestone. Open Clearstreak to celebrate it.' },
      trigger: { type: Notifications.SchedulableTriggerInputTypes.DATE, date: opts.startAt + m.ms },
    });
  }
}
