export type HabitId =
  | 'scrolling'
  | 'vaping'
  | 'smoking'
  | 'alcohol'
  | 'porn'
  | 'sugar'
  | 'gambling'
  | 'weed'
  | 'custom';

export type Habit = {
  id: HabitId;
  label: string;
  emoji: string;
  triggers: string[];
};

export const HABITS: Habit[] = [
  { id: 'scrolling', label: 'Doomscrolling', emoji: '📱', triggers: ['Boredom', 'In bed', 'Procrastinating', 'Stress', 'Tired'] },
  { id: 'vaping', label: 'Vaping', emoji: '💨', triggers: ['Stress', 'After meals', 'Social', 'Coffee', 'Driving'] },
  { id: 'smoking', label: 'Smoking', emoji: '🚬', triggers: ['Stress', 'After meals', 'Social', 'Coffee', 'Alcohol'] },
  { id: 'alcohol', label: 'Drinking', emoji: '🍷', triggers: ['Social', 'Stress', 'After work', 'Weekend', 'Loneliness'] },
  { id: 'porn', label: 'Porn', emoji: '🔞', triggers: ['Boredom', 'In bed', 'Loneliness', 'Stress', 'Alone'] },
  { id: 'sugar', label: 'Sugar', emoji: '🍩', triggers: ['Cravings', 'Stress', 'After meals', 'Tired', 'Boredom'] },
  { id: 'gambling', label: 'Gambling', emoji: '🎰', triggers: ['Payday', 'Boredom', 'Stress', 'Sports', 'Ads'] },
  { id: 'weed', label: 'Weed', emoji: '🌿', triggers: ['Evening', 'Stress', 'Social', 'Boredom', 'Sleep'] },
  { id: 'custom', label: 'Something else', emoji: '✨', triggers: ['Stress', 'Boredom', 'Loneliness', 'Tired', 'Social'] },
];

export const habitById = (id: HabitId) => HABITS.find((h) => h.id === id) ?? HABITS[HABITS.length - 1];

export const REASONS = [
  'My health',
  'More money',
  'More time',
  'Better sleep',
  'My relationships',
  'Self-respect',
  'Focus & energy',
  'My family',
  'Mental clarity',
  'Prove I can',
];

export const DAY = 86_400_000;
export const HOUR = 3_600_000;

export type Milestone = { ms: number; label: string };

export const MILESTONES: Milestone[] = [
  { ms: 1 * HOUR, label: '1 hour' },
  { ms: 12 * HOUR, label: '12 hours' },
  { ms: 1 * DAY, label: '1 day' },
  { ms: 3 * DAY, label: '3 days' },
  { ms: 7 * DAY, label: '1 week' },
  { ms: 14 * DAY, label: '2 weeks' },
  { ms: 30 * DAY, label: '1 month' },
  { ms: 60 * DAY, label: '2 months' },
  { ms: 90 * DAY, label: '90 days' },
  { ms: 180 * DAY, label: '6 months' },
  { ms: 365 * DAY, label: '1 year' },
];

export function milestoneProgress(elapsedMs: number) {
  const nextIdx = MILESTONES.findIndex((m) => m.ms > elapsedMs);
  if (nextIdx === -1) {
    const years = Math.floor(elapsedMs / (365 * DAY)) + 1;
    const target = years * 365 * DAY;
    const prev = (years - 1) * 365 * DAY;
    return {
      next: { ms: target, label: `${years} years` },
      progress: (elapsedMs - prev) / (target - prev),
      achieved: MILESTONES.length,
    };
  }
  const prevMs = nextIdx === 0 ? 0 : MILESTONES[nextIdx - 1].ms;
  const next = MILESTONES[nextIdx];
  return { next, progress: (elapsedMs - prevMs) / (next.ms - prevMs), achieved: nextIdx };
}
