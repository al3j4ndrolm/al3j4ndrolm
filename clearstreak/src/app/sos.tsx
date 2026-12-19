import * as Haptics from 'expo-haptics';
import { router } from 'expo-router';
import { useEffect, useState } from 'react';
import { Animated, Easing, Image, Platform, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { FadeIn } from '../components/motion';
import { Button, Hairline, Row, Txt, useSinglePress } from '../components/ui';
import { habitById } from '../lib/habits';
import { play } from '../lib/sound';
import { useStore } from '../lib/store';
import { fonts, MARGIN, radius, useTheme } from '../lib/theme';
import { photoUri, useWall, type WallEntry } from '../lib/wall';

// Slow-exhale breathing: 4s in, 4s hold, 6s out.
const PHASES = [
  { label: 'Breathe in', ms: 4000, to: 1 },
  { label: 'Hold', ms: 4000, to: 1 },
  { label: 'Breathe out', ms: 6000, to: 0.6 },
] as const;
const TOTAL_SECONDS = 56; // 4 cycles
const LEVELS = ['Mild', 'Moderate', 'Strong'];

export default function Sos() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const profile = useStore((s) => s.profile);
  const logUrge = useStore((s) => s.logUrge);
  const single = useSinglePress();
  const habit = habitById(profile.habit);

  const [stage, setStage] = useState<'breathe' | 'log'>('breathe');
  const [phase, setPhase] = useState(0);
  const [left, setLeft] = useState(TOTAL_SECONDS);
  const [level, setLevel] = useState<number | null>(null);
  const [trigger, setTrigger] = useState<string | null>(null);
  const [won, setWon] = useState(false);
  const [scale] = useState(() => new Animated.Value(0.6));
  // One thing from the "Why" wall, picked once per SOS session.
  const [remember] = useState<WallEntry | null>(() => {
    const all = useWall.getState().entries;
    return all.length ? all[Math.floor(Math.random() * all.length)] : null;
  });

  useEffect(() => {
    if (stage !== 'breathe') return;
    let i = 0;
    let timer: ReturnType<typeof setTimeout>;
    const run = () => {
      const p = PHASES[i % PHASES.length];
      setPhase(i % PHASES.length);
      if (Platform.OS !== 'web') Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Soft);
      if (i % PHASES.length === 0) play('breath');
      Animated.timing(scale, { toValue: p.to, duration: p.ms, easing: Easing.inOut(Easing.sin), useNativeDriver: Platform.OS !== 'web' }).start();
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
      scale.stopAnimation();
    };
  }, [stage, scale]);

  // Shared latch: "I resisted it" and "I gave in" must not both log when tapped together.
  const save = single((resisted: boolean) => {
    logUrge({ intensity: level === null ? 3 : level * 2 + 1, trigger, resisted });
    if (!resisted) return router.replace('/relapse');
    // A small moment of recognition before closing: success haptic, soft chime, one line.
    if (Platform.OS !== 'web') Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    play('resisted');
    setWon(true);
    return new Promise<void>((done) =>
      setTimeout(() => {
        router.back();
        done();
      }, 1100),
    );
  });

  if (won) {
    return (
      <View style={{ flex: 1, backgroundColor: t.bg, alignItems: 'center', justifyContent: 'center', paddingHorizontal: MARGIN }}>
        <FadeIn style={{ alignItems: 'center' }}>
          <Txt variant="display" style={{ textAlign: 'center' }}>
            Well done.
          </Txt>
          <Txt tone="secondary" style={{ marginTop: 10, textAlign: 'center' }}>
            That’s one more beaten.
          </Txt>
        </FadeIn>
      </View>
    );
  }

  if (stage === 'breathe') {
    return (
      <View style={{ flex: 1, backgroundColor: t.bg, paddingTop: insets.top, paddingBottom: insets.bottom + 12, paddingHorizontal: MARGIN }}>
        <View style={{ height: 44, alignItems: 'flex-end', justifyContent: 'center' }}>
          <Pressable
            onPress={single(() => router.back())}
            hitSlop={8}
            accessibilityRole="button"
            style={{ minHeight: 44, minWidth: 44, justifyContent: 'center', alignItems: 'flex-end' }}
          >
            <Txt variant="headline" tone="secondary">
              Close
            </Txt>
          </Pressable>
        </View>
        <Txt variant="display" style={{ marginTop: 8 }}>
          This will pass.
        </Txt>
        <Txt tone="secondary" style={{ marginTop: 10 }}>
          Cravings rise and fall like a wave. Breathe with the circle.
        </Txt>

        <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
          <Animated.View style={{ width: 240, height: 240, borderRadius: 120, backgroundColor: t.accentSoft, transform: [{ scale }] }} />
          <View style={{ position: 'absolute', alignItems: 'center' }}>
            <Txt variant="title" style={{ fontFamily: fonts.serifItalic }}>
              {PHASES[phase].label}
            </Txt>
            <Txt variant="footnote" tone="secondary" style={{ marginTop: 4, fontVariant: ['tabular-nums'] }}>
              {left}s
            </Txt>
          </View>
        </View>

        {remember && <RememberThis entry={remember} />}
        <Button title="I’m okay now" kind="secondary" onPress={() => setStage('log')} />
      </View>
    );
  }

  return (
    <View style={{ flex: 1, backgroundColor: t.bg, paddingTop: insets.top }}>
      <ScrollView contentContainerStyle={{ paddingHorizontal: MARGIN, paddingTop: 52, paddingBottom: 24 }} showsVerticalScrollIndicator={false}>
        <Txt variant="display">Well done for pausing.</Txt>
        <Txt tone="secondary" style={{ marginTop: 10 }}>
          A quick note helps you see your patterns.
        </Txt>

        <Txt variant="overline" tone="secondary" style={{ marginTop: 32, marginBottom: 4 }}>
          How strong was it
        </Txt>
        {LEVELS.map((l, i) => (
          <Row key={l} first={i === 0} label={l} selected={level === i} onPress={() => setLevel(i)} />
        ))}
        <Hairline />

        <Txt variant="overline" tone="secondary" style={{ marginTop: 28, marginBottom: 4 }}>
          What set it off
        </Txt>
        {habit.triggers.map((tr, i) => (
          <Row key={tr} first={i === 0} label={tr} selected={trigger === tr} onPress={() => setTrigger(trigger === tr ? null : tr)} />
        ))}
        <Hairline />
      </ScrollView>
      <View style={{ paddingHorizontal: MARGIN, paddingTop: 8, paddingBottom: insets.bottom + 12 }}>
        <Button title="I resisted it" onPress={() => save(true)} />
        <Button title="I gave in" kind="plain" onPress={() => save(false)} style={{ marginTop: 6 }} />
      </View>
    </View>
  );
}

/** A photo or note from the user's "Why" wall, shown while they breathe. */
function RememberThis({ entry }: { entry: WallEntry }) {
  const t = useTheme();
  const text = entry.kind === 'note' ? entry.text : entry.caption;
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14, marginBottom: 20 }}>
      {entry.kind === 'photo' && (
        <Image
          source={{ uri: photoUri(entry) }}
          style={{ width: 64, height: 64, borderRadius: radius.sm, borderCurve: 'continuous', backgroundColor: t.track }}
          resizeMode="cover"
        />
      )}
      <View style={{ flex: 1 }}>
        <Txt variant="overline" tone="secondary">
          Remember this
        </Txt>
        {!!text && (
          <Txt style={{ fontFamily: fonts.serifItalic, fontSize: 20, lineHeight: 25, marginTop: 4 }} numberOfLines={2}>
            {text}
          </Txt>
        )}
      </View>
    </View>
  );
}
