import * as Notifications from 'expo-notifications';
import { Platform } from 'react-native';
import { CHECKIN_CATEGORY, type PlanInput, planNotifications } from './notificationPlan';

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

export const TRIAL_REMINDER_ID = 'trial-reminder';
export const TRIAL_REMINDER_LEAD_DAYS = 2;

/** Whether we can (or may still ask to) send notifications. False only when the user said no. */
export async function canNotify(): Promise<boolean> {
  if (!enabled) return true;
  const p = await Notifications.getPermissionsAsync();
  return p.granted || p.canAskAgain;
}

/**
 * Trial-ending reminder, sent before the first charge. Showing this promise on the paywall
 * ("we'll remind you") is a proven conversion lever and reduces refunds and chargebacks.
 */
export async function scheduleTrialReminder(trialEndsAt: Date, priceLabel: string) {
  if (!enabled) return;
  if (!(await requestNotificationPermission())) return;
  const fireAt = trialEndsAt.getTime() - TRIAL_REMINDER_LEAD_DAYS * 86_400_000;
  if (fireAt <= Date.now() + 60_000) return;
  await Notifications.cancelScheduledNotificationAsync(TRIAL_REMINDER_ID).catch(() => {});
  await Notifications.scheduleNotificationAsync({
    identifier: TRIAL_REMINDER_ID,
    content: {
      title: 'Your free trial ends in 2 days',
      body: `After that, Clearstreak Pro renews at ${priceLabel}. You can cancel anytime in Settings.`,
    },
    trigger: { type: Notifications.SchedulableTriggerInputTypes.DATE, date: fireAt },
  });
}

export const ACTION_STILL_GOING = 'still-going';
export const ACTION_NEED_HELP = 'need-help';

let categoryReady = false;

/** "Still going" acknowledges without opening the app; "I need help" opens Urge SOS. */
async function ensureCheckinCategory() {
  if (categoryReady) return;
  await Notifications.setNotificationCategoryAsync(CHECKIN_CATEGORY, [
    { identifier: ACTION_STILL_GOING, buttonTitle: 'Still going', options: { opensAppToForeground: false } },
    { identifier: ACTION_NEED_HELP, buttonTitle: 'I need help', options: { opensAppToForeground: true } },
  ]);
  categoryReady = true;
}

export type SyncInput = Omit<PlanInput, 'now'> & {
  /** Only subscribers get engagement notifications: they lead into the app, not to the paywall. */
  isPro: boolean;
};

let queue: Promise<void> = Promise.resolve();

/**
 * Rebuilds every engagement notification from current state. Idempotent and serialized:
 * each slot has a stable identifier, so re-running replaces rather than stacks. Call it on
 * launch, on every return to the foreground (which pushes re-engagement notes further out)
 * and after any change to the streak, urges or settings. Never touches the trial reminder.
 */
export function syncNotifications(input: SyncInput): Promise<void> {
  queue = queue.then(() => doSync(input)).catch(() => {});
  return queue;
}

async function doSync({ isPro, ...input }: SyncInput) {
  if (!enabled) return;
  const { granted } = await Notifications.getPermissionsAsync();
  const plan = granted && isPro ? planNotifications({ ...input, now: Date.now() }) : [];
  if (plan.some((n) => n.category)) await ensureCheckinCategory();

  const wanted = new Set(plan.map((n) => n.id));
  const scheduled = await Notifications.getAllScheduledNotificationsAsync();
  await Promise.all(
    scheduled
      .filter((n) => n.identifier !== TRIAL_REMINDER_ID && !wanted.has(n.identifier))
      .map((n) => Notifications.cancelScheduledNotificationAsync(n.identifier)),
  );

  for (const n of plan) {
    await Notifications.scheduleNotificationAsync({
      identifier: n.id,
      content: {
        title: n.title,
        body: n.body,
        interruptionLevel: n.level,
        ...(n.category ? { categoryIdentifier: n.category } : {}),
        data: n.url ? { url: n.url } : {},
      },
      trigger: { type: Notifications.SchedulableTriggerInputTypes.DATE, date: n.date },
    });
  }
}
