import { useEffect, useMemo, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Pressable, ScrollView, StyleSheet, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Card, Chip, Txt, tap } from '../components/ui';
import { HABITS, REASONS, habitById } from '../lib/habits';
import { money } from '../lib/format';
import { requestNotificationPermission } from '../lib/notifications';
import { type Frequency, type Profile, useStore } from '../lib/store';
import { colors, radius } from '../lib/theme';

const FREQUENCIES: { id: Frequency; label: string }[] = [
  { id: 'many-daily', label: 'Several times a day' },
  { id: 'daily', label: 'About once a day' },
  { id: 'weekly', label: 'A few times a week' },
  { id: 'sometimes', label: 'Every now and then' },
];
const COSTS = [0, 10, 25, 50, 100, 200];
const MINUTES = [15, 30, 60, 120, 180, 300];
const CLEAN_FOR = [
  { label: 'Starting right now', days: 0 },
  { label: 'Since yesterday', days: 1 },
  { label: '3 days', days: 3 },
  { label: 'A week', days: 7 },
];
const GOALS = [7, 30, 90, 365];

const STEPS = ['welcome', 'habit', 'frequency', 'cost', 'time', 'reasons', 'clean', 'goal', 'reminders', 'analyzing', 'plan'] as const;

export default function Onboarding() {
  const insets = useSafeAreaInsets();
  const complete = useStore((s) => s.completeOnboarding);
  const updateSettings = useStore((s) => s.updateSettings);

  const [step, setStep] = useState(0);
  const [p, setP] = useState<Profile>({
    habit: 'scrolling',
    customName: '',
    frequency: 'daily',
    costPerWeek: 0,
    minutesPerDay: 60,
    reasons: [],
    goalDays: 30,
  });
  const [cleanDays, setCleanDays] = useState(0);
  const set = (patch: Partial<Profile>) => setP((prev) => ({ ...prev, ...patch }));
  const name = p.habit === 'custom' ? p.customName.trim() || 'your habit' : habitById(p.habit).label.toLowerCase();
  const current = STEPS[step];
  const next = () => setStep((s) => Math.min(s + 1, STEPS.length - 1));

  useEffect(() => {
    if (current !== 'analyzing') return;
    const t = setTimeout(next, 2200);
    return () => clearTimeout(t);
  }, [current]);

  const plan = useMemo(() => {
    const days = p.goalDays;
    return { saved: (p.costPerWeek / 7) * days, hours: (p.minutesPerDay * days) / 60 };
  }, [p]);

  const finish = () => complete(p, cleanDays);

  let body: React.ReactNode;
  let cta: { title: string; onPress: () => void; disabled?: boolean } | null = { title: 'Continue', onPress: next };

  switch (current) {
    case 'welcome':
      body = (
        <View style={{ flex: 1, justifyContent: 'center' }}>
          <Txt style={{ fontSize: 64 }}>🌱</Txt>
          <Txt variant="title" style={{ fontSize: 38, marginTop: 16 }}>
            Break the habit.{'\n'}Keep the streak.
          </Txt>
          <Txt variant="muted" style={{ marginTop: 14, fontSize: 18, lineHeight: 26 }}>
            Answer a few quick questions and we’ll build a quitting plan around your triggers, your goals and your reasons.
          </Txt>
          <Txt variant="small" style={{ marginTop: 24 }}>
            🔒 Private by design. No account. Your data never leaves your phone.
          </Txt>
        </View>
      );
      cta = { title: "Let's start", onPress: next };
      break;

    case 'habit':
      body = (
        <>
          <Q title="What do you want to quit?" />
          <View style={styles.grid}>
            {HABITS.map((h) => (
              <Pressable
                key={h.id}
                onPress={() => {
                  tap();
                  set({ habit: h.id });
                }}
                style={[styles.tile, p.habit === h.id && styles.tileOn]}
              >
                <Txt style={{ fontSize: 28 }}>{h.emoji}</Txt>
                <Txt style={{ marginTop: 6, fontWeight: '600' }}>{h.label}</Txt>
              </Pressable>
            ))}
          </View>
          {p.habit === 'custom' && (
            <TextInput
              value={p.customName}
              onChangeText={(t) => set({ customName: t })}
              placeholder="e.g. Energy drinks"
              placeholderTextColor={colors.muted}
              style={styles.input}
              maxLength={30}
              autoFocus
            />
          )}
        </>
      );
      cta = { title: 'Continue', onPress: next, disabled: p.habit === 'custom' && !p.customName.trim() };
      break;

    case 'frequency':
      body = (
        <>
          <Q title={`How often do you turn to ${name}?`} />
          <Options items={FREQUENCIES.map((f) => ({ key: f.id, label: f.label }))} selected={p.frequency} onSelect={(k) => set({ frequency: k as Frequency })} />
        </>
      );
      break;

    case 'cost':
      body = (
        <>
          <Q title="How much does it cost you per week?" sub="Include everything: purchases, deliveries, subscriptions." />
          <Options
            items={COSTS.map((c) => ({ key: String(c), label: c === 0 ? 'Nothing' : c === 200 ? '$200+' : `$${c}` }))}
            selected={String(p.costPerWeek)}
            onSelect={(k) => set({ costPerWeek: Number(k) })}
          />
        </>
      );
      break;

    case 'time':
      body = (
        <>
          <Q title="How much time does it take each day?" sub="Doing it, thinking about it, recovering from it." />
          <Options
            items={MINUTES.map((m) => ({ key: String(m), label: m < 60 ? `${m} min` : m === 300 ? '5+ hours' : `${m / 60} hour${m > 60 ? 's' : ''}` }))}
            selected={String(p.minutesPerDay)}
            onSelect={(k) => set({ minutesPerDay: Number(k) })}
          />
        </>
      );
      break;

    case 'reasons':
      body = (
        <>
          <Q title="Why do you want to quit?" sub="Pick all that apply. We’ll remind you when it gets hard." />
          <View style={styles.wrap}>
            {REASONS.map((r) => (
              <Chip
                key={r}
                label={r}
                selected={p.reasons.includes(r)}
                onPress={() => set({ reasons: p.reasons.includes(r) ? p.reasons.filter((x) => x !== r) : [...p.reasons, r] })}
              />
            ))}
          </View>
        </>
      );
      cta = { title: 'Continue', onPress: next, disabled: p.reasons.length === 0 };
      break;

    case 'clean':
      body = (
        <>
          <Q title="How long have you already been clean?" sub="Already on a run? We’ll count it." />
          <Options items={CLEAN_FOR.map((c) => ({ key: String(c.days), label: c.label }))} selected={String(cleanDays)} onSelect={(k) => setCleanDays(Number(k))} />
        </>
      );
      break;

    case 'goal':
      body = (
        <>
          <Q title="Pick your first goal" sub="Most people start with 30 days. You can keep going after." />
          <Options
            items={GOALS.map((g) => ({ key: String(g), label: g === 365 ? '1 year' : `${g} days` }))}
            selected={String(p.goalDays)}
            onSelect={(k) => set({ goalDays: Number(k) })}
          />
        </>
      );
      break;

    case 'reminders':
      body = (
        <View style={{ flex: 1, justifyContent: 'center' }}>
          <Txt style={{ fontSize: 56 }}>🔔</Txt>
          <Q title="Stay on track with a daily check-in" sub="One gentle reminder each evening, plus a heads-up when you hit a milestone. No spam." />
        </View>
      );
      cta = {
        title: 'Turn on reminders',
        onPress: async () => {
          const granted = await requestNotificationPermission();
          updateSettings({ remindersOn: granted });
          next();
        },
      };
      break;

    case 'analyzing':
      body = (
        <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
          <ActivityIndicator size="large" color={colors.accent} />
          <Txt variant="h2" style={{ marginTop: 20 }}>
            Building your plan…
          </Txt>
          <Txt variant="muted" style={{ marginTop: 8, textAlign: 'center' }}>
            Mapping your triggers and milestones
          </Txt>
        </View>
      );
      cta = null;
      break;

    case 'plan':
      body = (
        <ScrollView contentContainerStyle={{ paddingBottom: 12 }} showsVerticalScrollIndicator={false}>
          <Txt variant="small" style={{ color: colors.accent, fontWeight: '700', letterSpacing: 1 }}>
            YOUR PLAN IS READY
          </Txt>
          <Txt variant="title" style={{ marginTop: 8 }}>
            {p.goalDays} days free from {name}
          </Txt>
          <View style={{ flexDirection: 'row', gap: 10, marginTop: 20 }}>
            <Card style={{ flex: 1 }}>
              <Txt style={{ fontSize: 26, fontWeight: '800', color: colors.accent }}>{money(plan.saved)}</Txt>
              <Txt variant="small">saved</Txt>
            </Card>
            <Card style={{ flex: 1 }}>
              <Txt style={{ fontSize: 26, fontWeight: '800', color: colors.accent }}>{Math.round(plan.hours)}h</Txt>
              <Txt variant="small">back in your life</Txt>
            </Card>
          </View>
          <Card style={{ marginTop: 10 }}>
            {[
              ['⏱️', 'Live streak counter and milestones'],
              ['🆘', 'Urge SOS: guided breathing in 60 seconds'],
              ['📊', `Your ${name} triggers, mapped over time`],
              ['🔒', 'Face ID lock. Nothing leaves your phone'],
            ].map(([e, t]) => (
              <View key={t} style={{ flexDirection: 'row', gap: 12, paddingVertical: 8, alignItems: 'center' }}>
                <Txt style={{ fontSize: 20 }}>{e}</Txt>
                <Txt style={{ flex: 1 }}>{t}</Txt>
              </View>
            ))}
          </Card>
          <Card style={{ marginTop: 10 }}>
            <Txt variant="small" style={{ marginBottom: 6 }}>
              YOU’RE DOING THIS FOR
            </Txt>
            <Txt style={{ fontWeight: '600' }}>{p.reasons.join(' · ')}</Txt>
          </Card>
        </ScrollView>
      );
      cta = { title: 'Start my plan', onPress: finish };
      break;
  }

  const showBack = step > 0 && current !== 'analyzing' && current !== 'plan';
  const showProgress = step > 0 && step < STEPS.indexOf('analyzing');

  return (
    <KeyboardAvoidingView behavior="padding" style={{ flex: 1, backgroundColor: colors.bg }}>
      <View style={{ flex: 1, paddingTop: insets.top + 8, paddingBottom: insets.bottom + 12, paddingHorizontal: 22 }}>
        <View style={{ height: 36, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          {showBack && (
            <Pressable hitSlop={12} onPress={() => setStep((s) => s - 1)} accessibilityLabel="Back">
              <Txt style={{ fontSize: 26, color: colors.muted }}>‹</Txt>
            </Pressable>
          )}
          {showProgress && (
            <View style={styles.progressTrack}>
              <View style={[styles.progressFill, { width: `${(step / (STEPS.length - 3)) * 100}%` }]} />
            </View>
          )}
        </View>
        <View style={{ flex: 1, marginTop: 12 }}>{body}</View>
        {cta && <Button title={cta.title} onPress={cta.onPress} disabled={cta.disabled} />}
        {current === 'reminders' && <Button title="Not now" kind="ghost" onPress={next} />}
      </View>
    </KeyboardAvoidingView>
  );
}

function Q({ title, sub }: { title: string; sub?: string }) {
  return (
    <View style={{ marginBottom: 22 }}>
      <Txt variant="title" style={{ fontSize: 28 }}>
        {title}
      </Txt>
      {sub && (
        <Txt variant="muted" style={{ marginTop: 8 }}>
          {sub}
        </Txt>
      )}
    </View>
  );
}

function Options({ items, selected, onSelect }: { items: { key: string; label: string }[]; selected: string; onSelect: (k: string) => void }) {
  return (
    <View style={{ gap: 10 }}>
      {items.map((it) => {
        const on = it.key === selected;
        return (
          <Pressable
            key={it.key}
            accessibilityRole="radio"
            accessibilityState={{ checked: on }}
            onPress={() => {
              tap();
              onSelect(it.key);
            }}
            style={[styles.option, on && styles.tileOn]}
          >
            <Txt style={{ fontSize: 17, fontWeight: '600' }}>{it.label}</Txt>
            <View style={[styles.radio, on && { borderColor: colors.accent, backgroundColor: colors.accent }]} />
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  tile: {
    width: '31%',
    flexGrow: 1,
    paddingVertical: 16,
    alignItems: 'center',
    borderRadius: radius.md,
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.border,
  },
  tileOn: { borderColor: colors.accent, backgroundColor: '#12261D' },
  option: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: 18,
    borderRadius: radius.md,
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.border,
  },
  radio: { width: 20, height: 20, borderRadius: 10, borderWidth: 2, borderColor: colors.border },
  input: {
    marginTop: 14,
    height: 54,
    borderRadius: radius.md,
    backgroundColor: colors.card,
    borderWidth: 1,
    borderColor: colors.border,
    color: colors.text,
    paddingHorizontal: 16,
    fontSize: 17,
  },
  progressTrack: { flex: 1, height: 6, borderRadius: 3, backgroundColor: colors.border, overflow: 'hidden' },
  progressFill: { height: 6, backgroundColor: colors.accent, borderRadius: 3 },
});
