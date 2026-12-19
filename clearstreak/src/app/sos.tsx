import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { Animated, Easing, Platform, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Chip, Txt } from '../components/ui';
import { habitById } from '../lib/habits';
import { useStore } from '../lib/store';
import { colors } from '../lib/theme';

// Slow exhale breathing (4s in, 4s hold, 6s out) — a common, well-known calming pattern.
const PHASES = [
  { label: 'Breathe in', ms: 4000, to: 1 },
  { label: 'Hold', ms: 4000, to: 1 },
  { label: 'Breathe out', ms: 6000, to: 0.55 },
] as const;
const TOTAL_SECONDS = 56; // 4 cycles

export default function Sos() {
  const insets = useSafeAreaInsets();
  const profile = useStore((s) => s.profile);
  const logUrge = useStore((s) => s.logUrge);
  const habit = habitById(profile.habit);

  const [stage, setStage] = useState<'breathe' | 'log'>('breathe');
  const [phase, setPhase] = useState(0);
  const [left, setLeft] = useState(TOTAL_SECONDS);
  const [intensity, setIntensity] = useState(3);
  const [trigger, setTrigger] = useState<string | null>(null);
  const [scale] = useState(() => new Animated.Value(0.55));

  useEffect(() => {
    if (stage !== 'breathe') return;
    let i = 0;
    let timer: ReturnType<typeof setTimeout>;
    const run = () => {
      const p = PHASES[i % PHASES.length];
      setPhase(i % PHASES.length);
      if (Platform.OS !== 'web') Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
      Animated.timing(scale, { toValue: p.to, duration: p.ms, easing: Easing.inOut(Easing.ease), useNativeDriver: Platform.OS !== 'web' }).start();
      timer = setTimeout(() => {
        i += 1;
        run();
      }, p.ms);
    };
    run();
    const endAt = Date.now() + TOTAL_SECONDS * 1000;
    const countdown = setInterval(() => {
      const remaining = Math.max(0, Math.round((endAt - Date.now()) / 1000));
      setLeft(remaining);
      if (remaining === 0) setStage('log');
    }, 1000);
    return () => {
      clearTimeout(timer);
      clearInterval(countdown);
    };
  }, [stage, scale]);

  const save = (resisted: boolean) => {
    logUrge({ intensity, trigger, resisted });
    if (resisted) router.back();
    else router.replace('/relapse');
  };

  return (
    <View style={{ flex: 1, backgroundColor: colors.bg, paddingTop: insets.top + 16, paddingBottom: insets.bottom + 12, paddingHorizontal: 22 }}>
      {stage === 'breathe' ? (
        <>
          <Txt variant="title" style={{ textAlign: 'center' }}>
            This urge will pass
          </Txt>
          <Txt variant="muted" style={{ textAlign: 'center', marginTop: 8 }}>
            Most cravings peak and fade within minutes. Breathe with the circle.
          </Txt>
          <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
            <Animated.View
              style={{
                width: 260,
                height: 260,
                borderRadius: 130,
                backgroundColor: colors.accentDim,
                borderWidth: 2,
                borderColor: colors.accent,
                transform: [{ scale }],
              }}
            />
            <View style={{ position: 'absolute', alignItems: 'center' }}>
              <Txt variant="h2" style={{ fontSize: 26 }}>
                {PHASES[phase].label}
              </Txt>
              <Txt variant="muted" style={{ marginTop: 4, fontVariant: ['tabular-nums'] }}>
                {left}s
              </Txt>
            </View>
          </View>
          {profile.reasons[0] && (
            <Txt variant="muted" style={{ textAlign: 'center', marginBottom: 16 }}>
              You’re doing this for: <Txt style={{ fontWeight: '700' }}>{profile.reasons.join(', ')}</Txt>
            </Txt>
          )}
          <Button title="I'm OK now" kind="secondary" onPress={() => setStage('log')} />
        </>
      ) : (
        <>
          <Txt variant="title">How strong was it?</Txt>
          <View style={{ flexDirection: 'row', gap: 8, marginTop: 16 }}>
            {[1, 2, 3, 4, 5].map((n) => (
              <Chip key={n} label={String(n)} selected={intensity === n} onPress={() => setIntensity(n)} />
            ))}
          </View>
          <Txt variant="h2" style={{ marginTop: 28 }}>
            What triggered it?
          </Txt>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 12 }}>
            {habit.triggers.map((t) => (
              <Chip key={t} label={t} selected={trigger === t} onPress={() => setTrigger(trigger === t ? null : t)} />
            ))}
          </View>
          <View style={{ flex: 1 }} />
          <Button title="💪  I resisted it" onPress={() => save(true)} />
          <Button title="I gave in" kind="ghost" onPress={() => save(false)} style={{ marginTop: 4 }} />
        </>
      )}
    </View>
  );
}
