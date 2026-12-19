import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, KeyboardAvoidingView, Pressable, ScrollView, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { CountUp, FadeIn } from '../components/motion';
import { Button, Hairline, Icon, Metrics, ProgressLine, Row, Txt } from '../components/ui';
import { money } from '../lib/format';
import { HABITS, REASONS, habitById } from '../lib/habits';
import { requestNotificationPermission } from '../lib/notifications';
import { type Frequency, type Profile, useStore } from '../lib/store';
import { MARGIN, radius, useTheme } from '../lib/theme';

const FREQUENCIES: { key: Frequency; label: string }[] = [
  { key: 'many-daily', label: 'Several times a day' },
  { key: 'daily', label: 'About once a day' },
  { key: 'weekly', label: 'A few times a week' },
  { key: 'sometimes', label: 'Now and then' },
];
const COSTS = [0, 10, 25, 50, 100, 200];
const MINUTES = [15, 30, 60, 120, 180, 300];
const CLEAN_FOR = [
  { days: 0, label: 'Starting today' },
  { days: 1, label: 'Since yesterday' },
  { days: 3, label: 'About 3 days' },
  { days: 7, label: 'About a week' },
];
const GOALS = [7, 30, 90, 365];

const STEPS = ['welcome', 'habit', 'frequency', 'cost', 'time', 'reasons', 'clean', 'goal', 'reminders', 'preparing', 'plan'] as const;
const QUESTION_COUNT = STEPS.indexOf('preparing') - 1;

const costLabel = (c: number) => (c === 0 ? 'Nothing' : c === 200 ? '$200 or more' : `$${c}`);
const minutesLabel = (m: number) => (m < 60 ? `${m} minutes` : m === 300 ? '5 hours or more' : `${m / 60} hour${m > 60 ? 's' : ''}`);
const goalLabel = (g: number) => (g === 365 ? 'One year' : `${g} days`);

export default function Onboarding() {
  const t = useTheme();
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
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const advanceTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const current = STEPS[step];
  const name = p.habit === 'custom' ? p.customName.trim() || 'it' : habitById(p.habit).label.toLowerCase();
  const next = () => setStep((s) => Math.min(s + 1, STEPS.length - 1));
  const back = () => {
    // Cancel a pending auto-advance, or it would bounce the user forward again.
    if (advanceTimer.current) clearTimeout(advanceTimer.current);
    setStep((s) => Math.max(0, s - 1));
  };

  /** Select, show the checkmark briefly, then move on: one tap per question. */
  const choose = (apply: () => void) => {
    apply();
    setTouched((x) => ({ ...x, [current]: true }));
    if (advanceTimer.current) clearTimeout(advanceTimer.current);
    const from = step;
    // Advance only from the step where the choice was made (never skip a question).
    advanceTimer.current = setTimeout(() => setStep((s) => (s === from ? Math.min(s + 1, STEPS.length - 1) : s)), 260);
  };

  useEffect(() => () => {
    if (advanceTimer.current) clearTimeout(advanceTimer.current);
  }, []);

  useEffect(() => {
    if (current !== 'preparing') return;
    const timer = setTimeout(next, 2000);
    return () => clearTimeout(timer);
  }, [current]);

  const picked = (k: string) => touched[current] === true && k;

  let content: React.ReactNode = null;
  let footer: React.ReactNode = null;

  switch (current) {
    case 'welcome':
      content = (
        <View style={{ flex: 1, justifyContent: 'flex-end', paddingBottom: 24 }}>
          <Txt variant="display" style={{ fontSize: 52, lineHeight: 65 }}>
            Let go,{'\n'}one day{'\n'}at a time.
          </Txt>
          <Txt tone="secondary" style={{ marginTop: 20, maxWidth: 340 }}>
            A calm, private place to quit the habit that’s holding you back.
          </Txt>
        </View>
      );
      footer = (
        <>
          <Button title="Begin" onPress={next} />
          <Txt variant="footnote" tone="secondary" style={{ textAlign: 'center', marginTop: 14 }}>
            No account. Nothing leaves your iPhone.
          </Txt>
        </>
      );
      break;

    case 'habit':
      content = (
        <>
          <Question title="What would you like to let go of?" />
          {HABITS.map((h, i) => (
            <Row
              key={h.id}
              first={i === 0}
              label={h.label}
              selected={picked(h.id) === p.habit}
              onPress={() =>
                h.id === 'custom'
                  ? (setP({ ...p, habit: 'custom' }), setTouched((x) => ({ ...x, habit: true })))
                  : choose(() => setP({ ...p, habit: h.id }))
              }
            />
          ))}
          <Hairline />
          {p.habit === 'custom' && touched.habit && (
            <TextInput
              value={p.customName}
              onChangeText={(v) => setP({ ...p, customName: v })}
              placeholder="Name it"
              placeholderTextColor={t.tertiary}
              autoFocus
              maxLength={28}
              returnKeyType="done"
              onSubmitEditing={() => p.customName.trim() && next()}
              style={{
                marginTop: 8,
                height: 52,
                borderRadius: radius.sm,
                borderCurve: 'continuous',
                backgroundColor: t.surface,
                paddingHorizontal: 16,
                fontSize: 17,
                color: t.ink,
              }}
            />
          )}
        </>
      );
      if (p.habit === 'custom' && touched.habit) footer = <Button title="Continue" onPress={next} disabled={!p.customName.trim()} />;
      break;

    case 'frequency':
      content = (
        <>
          <Question title={`How often do you reach for ${name}?`} />
          {FREQUENCIES.map((f, i) => (
            <Row key={f.key} first={i === 0} label={f.label} selected={picked(f.key) === p.frequency} onPress={() => choose(() => setP({ ...p, frequency: f.key }))} />
          ))}
          <Hairline />
        </>
      );
      break;

    case 'cost':
      content = (
        <>
          <Question title="What does it cost you each week?" note="A rough guess is fine." />
          {COSTS.map((c, i) => (
            <Row key={c} first={i === 0} label={costLabel(c)} selected={picked(String(c)) === String(p.costPerWeek)} onPress={() => choose(() => setP({ ...p, costPerWeek: c }))} />
          ))}
          <Hairline />
        </>
      );
      break;

    case 'time':
      content = (
        <>
          <Question title="How much of your day does it take?" note="Doing it, thinking about it, recovering from it." />
          {MINUTES.map((m, i) => (
            <Row key={m} first={i === 0} label={minutesLabel(m)} selected={picked(String(m)) === String(p.minutesPerDay)} onPress={() => choose(() => setP({ ...p, minutesPerDay: m }))} />
          ))}
          <Hairline />
        </>
      );
      break;

    case 'reasons':
      content = (
        <>
          <Question title="What matters most to you?" note="Choose any. We’ll hold on to them for the hard moments." />
          {REASONS.map((r, i) => (
            <Row
              key={r}
              first={i === 0}
              label={r}
              selected={p.reasons.includes(r)}
              onPress={() => setP({ ...p, reasons: p.reasons.includes(r) ? p.reasons.filter((x) => x !== r) : [...p.reasons, r] })}
            />
          ))}
          <Hairline />
        </>
      );
      footer = <Button title="Continue" onPress={next} disabled={p.reasons.length === 0} />;
      break;

    case 'clean':
      content = (
        <>
          <Question title="When did you last give in?" note="Already on a streak? It counts." />
          {CLEAN_FOR.map((c, i) => (
            <Row key={c.days} first={i === 0} label={c.label} selected={picked(String(c.days)) === String(cleanDays)} onPress={() => choose(() => setCleanDays(c.days))} />
          ))}
          <Hairline />
        </>
      );
      break;

    case 'goal':
      content = (
        <>
          <Question title="Choose your first goal" note="Most people begin with 30 days." />
          {GOALS.map((g, i) => (
            <Row key={g} first={i === 0} label={goalLabel(g)} selected={picked(String(g)) === String(p.goalDays)} onPress={() => choose(() => setP({ ...p, goalDays: g }))} />
          ))}
          <Hairline />
        </>
      );
      break;

    case 'reminders':
      content = <Question title="A quiet check-in each evening?" note="One gentle reminder a day, and a note when you reach a milestone." />;
      footer = (
        <>
          <Button
            title="Allow reminders"
            onPress={async () => {
              const granted = await requestNotificationPermission();
              updateSettings({ remindersOn: granted });
              next();
            }}
          />
          <Button title="Not now" kind="plain" onPress={next} style={{ marginTop: 6 }} />
        </>
      );
      break;

    case 'preparing':
      content = (
        <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', gap: 20 }}>
          <ActivityIndicator color={t.secondary} />
          <Txt variant="title" style={{ fontFamily: 'InstrumentSerif_400Regular_Italic' }}>
            Preparing your plan
          </Txt>
        </View>
      );
      break;

    case 'plan': {
      const saved = (p.costPerWeek / 7) * p.goalDays;
      const hours = Math.round((p.minutesPerDay * p.goalDays) / 60);
      content = (
        <>
          <Txt variant="overline" tone="accent">
            Your plan
          </Txt>
          <Txt variant="display" style={{ marginTop: 12 }}>
            {goalLabel(p.goalDays)} free from {name}.
          </Txt>
          <Txt tone="secondary" style={{ marginTop: 12 }}>
            Here’s what comes back to you.
          </Txt>
          <View style={{ marginTop: 32 }}>
            {/* The numbers count up once, so the payoff registers. */}
            <CountUp
              value={1}
              duration={1100}
              delay={250}
              render={(k) => (
                <Metrics
                  items={[
                    { value: money(saved * k), label: 'saved' },
                    { value: `${Math.round(hours * k)} hours`, label: 'returned to you' },
                  ]}
                />
              )}
            />
          </View>
          <View style={{ marginTop: 28, gap: 18 }}>
            {['A live streak, counted to the second', 'Urge SOS: breathe through any craving', 'Insight into what triggers you, and when'].map((f, i) => (
              <FadeIn key={f} delay={500 + i * 120}>
                <Feature text={f} />
              </FadeIn>
            ))}
          </View>
        </>
      );
      footer = <Button title="Continue" onPress={() => complete(p, cleanDays)} />;
      break;
    }
  }

  const showHeader = step > 0 && current !== 'preparing' && current !== 'plan';

  return (
    <KeyboardAvoidingView behavior="padding" style={{ flex: 1, backgroundColor: t.bg }}>
      <View style={{ height: 44, marginTop: insets.top, paddingHorizontal: MARGIN - 8, flexDirection: 'row', alignItems: 'center', gap: 8 }}>
        {showHeader && (
          <>
            <Pressable onPress={back} hitSlop={8} accessibilityRole="button" accessibilityLabel="Back" style={{ width: 36, height: 44, alignItems: 'center', justifyContent: 'center' }}>
              <Icon name="chevron.left" size={20} color={t.ink} weight="medium" />
            </Pressable>
            <View style={{ flex: 1, paddingRight: 8 }}>
              <ProgressLine value={step / QUESTION_COUNT} height={2} />
            </View>
          </>
        )}
      </View>
      <ScrollView
        style={{ flex: 1 }}
        contentContainerStyle={{ flexGrow: 1, paddingHorizontal: MARGIN, paddingTop: 16, paddingBottom: 16 }}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <FadeIn key={current} style={{ flexGrow: 1 }}>
          {content}
        </FadeIn>
      </ScrollView>
      {footer && <View style={{ paddingHorizontal: MARGIN, paddingTop: 8, paddingBottom: insets.bottom + 12 }}>{footer}</View>}
    </KeyboardAvoidingView>
  );
}

function Question({ title, note }: { title: string; note?: string }) {
  return (
    <View style={{ marginBottom: 24 }}>
      <Txt variant="display">{title}</Txt>
      {note && (
        <Txt tone="secondary" style={{ marginTop: 10 }}>
          {note}
        </Txt>
      )}
    </View>
  );
}

function Feature({ text }: { text: string }) {
  const t = useTheme();
  return (
    // Top-aligned so the check sits on the first line when the text wraps (24pt line, 15pt glyph).
    <View style={{ flexDirection: 'row', alignItems: 'flex-start', gap: 14 }}>
      <View style={{ height: 24, justifyContent: 'center' }}>
        <Icon name="checkmark" size={15} color={t.accent} weight="semibold" />
      </View>
      <Txt style={{ flex: 1 }}>{text}</Txt>
    </View>
  );
}
