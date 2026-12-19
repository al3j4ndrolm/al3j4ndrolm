/**
 * Pure notification planner: given the user's state and "now", returns every local notification
 * that should be pending. No side effects, so it is unit-testable and the scheduler can rebuild
 * idempotently (stable ids per slot) on every app open.
 *
 * Design principles (from retention research):
 * - At most 2 per calendar day, at least 90 minutes apart: frequency is the #1 reason people
 *   turn notifications off.
 * - Personal and varied: the user's habit, reasons, streak and numbers; consecutive days never repeat.
 * - Supportive, never shaming: no guilt or "you broke your streak" language.
 * - Re-engagement is bounded: gentle notes on day 2, 4 and 7 without an open, then silence.
 * - Just-in-time support: a heads-up before the user's own high-risk hour (lapses often follow
 *   cravings within minutes).
 */
import { MILESTONES } from './habits';

export type PlanKind = 'checkin' | 'reengage' | 'risk' | 'milestone' | 'weekly';

export type PlannedNotification = {
  id: string;
  kind: PlanKind;
  date: number;
  title: string;
  body: string;
  /** iOS interruption level. 'passive' is delivered quietly to Notification Center. */
  level: 'passive' | 'active';
  /** Notification category with "Still going" / "I need help" actions. */
  category?: typeof CHECKIN_CATEGORY;
  /** In-app route to open when tapped. */
  url?: '/sos';
};

export type PlanSettings = {
  remindersOn: boolean;
  reminderHour: number;
  riskNudges: boolean;
  milestoneAlerts: boolean;
};

export type PlanInput = {
  now: number;
  startAt: number;
  habitLabel: string;
  reasons: string[];
  costPerWeek: number;
  minutesPerDay: number;
  urgeTimes: number[];
  settings: PlanSettings;
};

export const CHECKIN_CATEGORY = 'checkin';
export const MAX_PER_DAY = 2;
export const MIN_GAP_MS = 90 * 60_000;
/** iOS keeps at most 64 pending local notifications per app; leave room for the trial reminder. */
export const MAX_PENDING = 60;

const DAY = 86_400_000;
const CHECKIN_DAYS = 8; // today + 7: active users never reach the end because every open rebuilds
const REENGAGE_DAYS: Record<number, number> = { 2: 0, 4: 1, 7: 2 };
const RISK_DAYS = 7;
const MIN_URGES_FOR_RISK = 3;
const RISK_LOOKBACK_MS = 30 * DAY;
const PRIORITY: Record<PlanKind, number> = { milestone: 5, reengage: 4, risk: 3, checkin: 2, weekly: 1 };

/* ---------- helpers ---------- */

const atLocal = (base: number, dayOffset: number, hour: number, minute = 0) => {
  const d = new Date(base);
  d.setHours(0, 0, 0, 0);
  d.setDate(d.getDate() + dayOffset);
  d.setHours(hour, minute, 0, 0);
  return d.getTime();
};

const dayKey = (ts: number) => {
  const d = new Date(ts);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

/** Days since a fixed epoch in local time: stable index for rotating copy. */
const dayIndex = (ts: number) => Math.floor((ts - new Date(ts).getTimezoneOffset() * 60_000) / DAY);

const lowerFirst = (s: string) => s.charAt(0).toLowerCase() + s.slice(1);
const money = (n: number) => (n >= 1000 ? `$${(n / 1000).toFixed(1)}k` : `$${Math.round(n)}`);
const streakDays = (input: PlanInput, at: number) => Math.max(0, Math.floor((at - input.startAt) / DAY));

/** The hour (0–23) with the most urges, smoothed over neighbouring hours; null without enough data. */
export function peakUrgeHour(urgeTimes: number[], now: number): number | null {
  const recent = urgeTimes.filter((t) => t <= now && now - t <= RISK_LOOKBACK_MS);
  if (recent.length < MIN_URGES_FOR_RISK) return null;
  const hist = new Array(24).fill(0);
  for (const t of recent) hist[new Date(t).getHours()] += 1;
  let best = -1;
  let bestScore = 0;
  for (let h = 0; h < 24; h++) {
    const score = hist[h] * 2 + hist[(h + 23) % 24] + hist[(h + 1) % 24];
    if (score > bestScore) {
      best = h;
      bestScore = score;
    }
  }
  return best >= 0 && hist[best] >= 2 ? best : null;
}

/* ---------- copy ---------- */

type Copy = { title: string; body: string };

function checkinCopy(input: PlanInput, at: number): Copy {
  const n = streakDays(input, at);
  const habit = input.habitLabel.toLowerCase();
  const reason = input.reasons.length ? input.reasons[dayIndex(at) % input.reasons.length] : null;
  if (n < 1) return { title: 'Your first day', body: 'The first day asks the most of you. You’re doing it. Take a moment to check in.' };

  const saved = (input.costPerWeek / 7) * n;
  const options: Copy[] = [
    { title: `Day ${n}`, body: new Date(at).getHours() >= 15 ? 'How did today go? Ten seconds to check in.' : 'A new day on your streak. Ten seconds to check in.' },
    new Date(at).getHours() >= 17
      ? { title: 'Evening check-in', body: `${n} days without ${habit}. What helped most today?` }
      : { title: 'Morning check-in', body: `${n} days without ${habit}. What will help you today?` },
    reason
      ? { title: 'Remember why', body: `You’re doing this for ${lowerFirst(reason)}. Today counts.` }
      : { title: 'A quiet moment', body: `Another day free from ${habit}. That counts.` },
    { title: 'One day at a time', body: `Your streak is at ${n} days. Open Clearstreak to keep it close.` },
    saved >= 5
      ? { title: `${money(saved)} saved`, body: `That’s what ${n} days without ${habit} looks like.` }
      : { title: 'Still going', body: `${n} days in. Notice how far you’ve come.` },
  ];
  return options[dayIndex(at) % options.length];
}

function reengageCopy(input: PlanInput, at: number, step: number): Copy {
  const n = streakDays(input, at);
  const reason = input.reasons[0];
  switch (step) {
    case 0:
      return { title: 'Your streak is waiting', body: n >= 1 ? `Day ${n} is ready for a check-in whenever you are.` : 'Whenever you’re ready, check in.' };
    case 1:
      return { title: 'No pressure', body: 'Your progress is right where you left it. Come back whenever it suits you.' };
    default:
      return {
        title: 'Still with you',
        body: reason ? `${reason} still matters. Clearstreak is here when you want it.` : 'Clearstreak is here when you want it.',
      };
  }
}

const PARTS = ['night', 'morning', 'afternoon', 'evening'] as const;
const partOfDay = (h: number) => (h >= 5 && h < 12 ? PARTS[1] : h >= 12 && h < 17 ? PARTS[2] : h >= 17 && h < 22 ? PARTS[3] : PARTS[0]);

function riskCopy(at: number, peakHour: number): Copy {
  const options: Copy[] = [
    { title: 'A heads-up', body: `${partOfDay(peakHour).replace(/^./, (c) => c.toUpperCase())}s tend to be harder for you. A slow minute of breathing can help.` },
    { title: 'Your tricky hour', body: 'Cravings often show up around now. If one does, tap and breathe through it with us.' },
    { title: 'Stay ahead of it', body: 'Plan something for the next hour: a walk, a glass of water, a call.' },
  ];
  return options[dayIndex(at) % options.length];
}

function milestoneCopy(label: string, habit: string, i: number): Copy {
  const bodies = [
    'A new milestone. Take a moment to notice how far you’ve come.',
    'Proof you can do hard things. Open Clearstreak to mark it.',
    'Quietly, steadily, you did this.',
  ];
  return { title: `${label} free from ${habit.toLowerCase()}`, body: bodies[i % bodies.length] };
}

/* ---------- planner ---------- */

export function planNotifications(input: PlanInput): PlannedNotification[] {
  const { now, settings } = input;
  const out: PlannedNotification[] = [];
  const habit = input.habitLabel;

  // Daily check-ins (+ bounded re-engagement on days 2, 4 and 7 without an open).
  if (settings.remindersOn) {
    for (let d = 0; d < CHECKIN_DAYS; d++) {
      const at = atLocal(now, d, settings.reminderHour);
      const step = REENGAGE_DAYS[d];
      if (step !== undefined) {
        out.push({ id: `reengage-${dayKey(at)}`, kind: 'reengage', date: at, level: 'active', ...reengageCopy(input, at, step) });
      } else {
        out.push({ id: `checkin-${dayKey(at)}`, kind: 'checkin', date: at, level: 'active', category: CHECKIN_CATEGORY, ...checkinCopy(input, at) });
      }
    }

    // Weekly reflection: Sunday 10:00, delivered quietly, once there is something to reflect on.
    for (let d = 0, found = 0; d < 14 && found < 2; d++) {
      const at = atLocal(now, d, 10);
      if (new Date(at).getDay() !== 0) continue;
      found++;
      const days = (at - input.startAt) / DAY;
      if (days < 3) continue;
      const saved = (input.costPerWeek / 7) * days;
      const hours = Math.round((input.minutesPerDay * days) / 60);
      out.push({
        id: `weekly-${dayKey(at)}`,
        kind: 'weekly',
        date: at,
        level: 'passive',
        title: 'Your week, in numbers',
        body: saved >= 5 ? `${money(saved)} saved and ${hours} hours back since you started.` : `${hours} hours back in your life since you started.`,
      });
    }
  }

  // High-risk window: 15 minutes before the user's own peak urge hour.
  const peak = settings.riskNudges ? peakUrgeHour(input.urgeTimes, now) : null;
  if (peak !== null) {
    for (let d = 0; d < RISK_DAYS; d++) {
      const at = atLocal(now, d, peak) - 15 * 60_000;
      const h = new Date(at).getHours();
      if (h < 7 || h >= 23) continue; // never wake anyone up
      out.push({ id: `risk-${dayKey(at)}`, kind: 'risk', date: at, level: 'active', category: CHECKIN_CATEGORY, url: '/sos', ...riskCopy(at, peak) });
    }
  }

  // Milestones, moved into waking hours (9:00–21:00).
  if (settings.milestoneAlerts) {
    MILESTONES.filter((m) => input.startAt + m.ms > now)
      .slice(0, 4)
      .forEach((m, i) => {
        let at = input.startAt + m.ms;
        const h = new Date(at).getHours();
        if (h < 9) at = atLocal(at, 0, 9);
        else if (h >= 21) at = atLocal(at, 1, 9);
        out.push({ id: `milestone-${m.label.replace(/\s+/g, '-')}`, kind: 'milestone', date: at, level: 'active', ...milestoneCopy(m.label, habit, i) });
      });
  }

  return enforceLimits(out, now);
}

/** Drop past items, keep at most MAX_PER_DAY per day spaced MIN_GAP_MS apart (by priority), cap the total. */
function enforceLimits(items: PlannedNotification[], now: number): PlannedNotification[] {
  const future = items.filter((n) => n.date > now + 60_000);
  const byDay = new Map<string, PlannedNotification[]>();
  for (const n of [...future].sort((a, b) => PRIORITY[b.kind] - PRIORITY[a.kind] || a.date - b.date)) {
    const key = dayKey(n.date);
    const kept = byDay.get(key) ?? [];
    if (kept.length >= MAX_PER_DAY) continue;
    if (kept.some((k) => Math.abs(k.date - n.date) < MIN_GAP_MS)) continue;
    kept.push(n);
    byDay.set(key, kept);
  }
  const ids = new Set<string>();
  return [...byDay.values()]
    .flat()
    .filter((n) => (ids.has(n.id) ? false : (ids.add(n.id), true)))
    .sort((a, b) => a.date - b.date)
    .slice(0, MAX_PENDING);
}
