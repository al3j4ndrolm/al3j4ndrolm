import AsyncStorage from '@react-native-async-storage/async-storage';
import { create } from 'zustand';
import { createJSONStorage, persist } from 'zustand/middleware';
import type { HabitId } from './habits';

export type Frequency = 'many-daily' | 'daily' | 'weekly' | 'sometimes';

export type Profile = {
  habit: HabitId;
  customName: string;
  frequency: Frequency;
  costPerWeek: number; // USD
  minutesPerDay: number;
  reasons: string[];
  goalDays: number;
};

export type Urge = {
  id: string;
  at: number;
  intensity: number; // 1..5
  trigger: string | null;
  resisted: boolean;
};

export type Relapse = {
  id: string;
  at: number;
  trigger: string | null;
  note: string;
  streakMs: number;
};

export type Settings = {
  remindersOn: boolean;
  reminderHour: number;
  /** Heads-up shortly before the user's own high-risk hour (needs a few logged urges). */
  riskNudges: boolean;
  milestoneAlerts: boolean;
  lockEnabled: boolean;
  /** Soft UI sounds (always silent when the iPhone's ring/silent switch is on silent). */
  soundsOn: boolean;
};

type State = {
  onboarded: boolean;
  profile: Profile;
  startAt: number;
  bestStreakMs: number;
  urges: Urge[];
  relapses: Relapse[];
  settings: Settings;
  reviewPromptedAt: number | null;
  exitOfferSeen: boolean;
  /** Milestones already celebrated in the current streak; null until Today first renders. */
  celebratedMilestones: number | null;

  completeOnboarding: (profile: Profile, alreadyCleanDays: number) => void;
  logUrge: (u: Omit<Urge, 'id' | 'at'>) => void;
  logRelapse: (r: { trigger: string | null; note: string }) => void;
  updateSettings: (s: Partial<Settings>) => void;
  markReviewPrompted: () => void;
  markExitOfferSeen: () => void;
  setCelebratedMilestones: (n: number) => void;
  resetAll: () => void;
};

const id = () => `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;

const defaultProfile: Profile = {
  habit: 'scrolling',
  customName: '',
  frequency: 'daily',
  costPerWeek: 0,
  minutesPerDay: 60,
  reasons: [],
  goalDays: 30,
};

const initial = {
  onboarded: false,
  profile: defaultProfile,
  startAt: Date.now(),
  bestStreakMs: 0,
  urges: [] as Urge[],
  relapses: [] as Relapse[],
  settings: { remindersOn: false, reminderHour: 21, riskNudges: true, milestoneAlerts: true, lockEnabled: false, soundsOn: true } as Settings,
  reviewPromptedAt: null as number | null,
  exitOfferSeen: false,
  celebratedMilestones: null as number | null,
};

export const useStore = create<State>()(
  persist(
    (set, get) => ({
      ...initial,

      completeOnboarding: (profile, alreadyCleanDays) =>
        set({ onboarded: true, profile, startAt: Date.now() - alreadyCleanDays * 86_400_000 }),

      logUrge: (u) => set({ urges: [{ ...u, id: id(), at: Date.now() }, ...get().urges] }),

      logRelapse: ({ trigger, note }) => {
        const now = Date.now();
        // Clamp: the device clock can move backwards (manual change, timezone travel).
        const streakMs = Math.max(0, now - get().startAt);
        set({
          relapses: [{ id: id(), at: now, trigger, note, streakMs }, ...get().relapses],
          bestStreakMs: Math.max(get().bestStreakMs, streakMs),
          startAt: now,
          celebratedMilestones: 0, // a new streak earns its milestones again
        });
      },

      updateSettings: (s) => set({ settings: { ...get().settings, ...s } }),

      markReviewPrompted: () => set({ reviewPromptedAt: Date.now() }),

      markExitOfferSeen: () => set({ exitOfferSeen: true }),

      setCelebratedMilestones: (n) => set({ celebratedMilestones: n }),

      // Keeps exitOfferSeen: erasing data must not re-arm the one-time offer.
      resetAll: () => set({ ...initial, startAt: Date.now(), exitOfferSeen: get().exitOfferSeen }),
    }),
    {
      name: 'clearstreak-v1',
      version: 1,
      storage: createJSONStorage(() => AsyncStorage),
      // Deep-merge settings so keys added in later versions get their defaults for existing users.
      merge: (persisted, current) => {
        const p = (persisted ?? {}) as Partial<State>;
        return { ...current, ...p, settings: { ...current.settings, ...p.settings } };
      },
      partialize: ({ completeOnboarding, logUrge, logRelapse, updateSettings, markReviewPrompted, markExitOfferSeen, setCelebratedMilestones, resetAll, ...data }) =>
        data,
    },
  ),
);

/** Derived numbers for the current streak. */
export function streakStats(state: Pick<State, 'profile' | 'startAt' | 'bestStreakMs'>, now: number) {
  const elapsed = Math.max(0, now - state.startAt);
  const days = elapsed / 86_400_000;
  return {
    elapsed,
    saved: (state.profile.costPerWeek / 7) * days,
    minutesReclaimed: state.profile.minutesPerDay * days,
    best: Math.max(state.bestStreakMs, elapsed),
  };
}
