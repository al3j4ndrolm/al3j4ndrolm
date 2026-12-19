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
  lockEnabled: boolean;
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

  completeOnboarding: (profile: Profile, alreadyCleanDays: number) => void;
  logUrge: (u: Omit<Urge, 'id' | 'at'>) => void;
  logRelapse: (r: { trigger: string | null; note: string }) => void;
  updateSettings: (s: Partial<Settings>) => void;
  markReviewPrompted: () => void;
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
  settings: { remindersOn: false, reminderHour: 21, lockEnabled: false } as Settings,
  reviewPromptedAt: null as number | null,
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
        const streakMs = now - get().startAt;
        set({
          relapses: [{ id: id(), at: now, trigger, note, streakMs }, ...get().relapses],
          bestStreakMs: Math.max(get().bestStreakMs, streakMs),
          startAt: now,
        });
      },

      updateSettings: (s) => set({ settings: { ...get().settings, ...s } }),

      markReviewPrompted: () => set({ reviewPromptedAt: Date.now() }),

      resetAll: () => set({ ...initial, startAt: Date.now() }),
    }),
    {
      name: 'clearstreak-v1',
      version: 1,
      storage: createJSONStorage(() => AsyncStorage),
      partialize: ({ completeOnboarding, logUrge, logRelapse, updateSettings, markReviewPrompted, resetAll, ...data }) =>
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
