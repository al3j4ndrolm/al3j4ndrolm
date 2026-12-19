import { router } from 'expo-router';
import * as StoreReview from 'expo-store-review';
import { useEffect } from 'react';
import { Platform, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Card, ProgressRing, Stat, Txt } from '../../components/ui';
import { hoursLabel, money, pad, shortDuration, splitDuration } from '../../lib/format';
import { DAY, MILESTONES, habitById, milestoneProgress } from '../../lib/habits';
import { streakStats, useStore } from '../../lib/store';
import { colors } from '../../lib/theme';
import { useNow } from '../../lib/useNow';

export default function Today() {
  const insets = useSafeAreaInsets();
  const now = useNow();
  const profile = useStore((s) => s.profile);
  const startAt = useStore((s) => s.startAt);
  const bestStreakMs = useStore((s) => s.bestStreakMs);
  const urges = useStore((s) => s.urges);
  const reviewPromptedAt = useStore((s) => s.reviewPromptedAt);
  const markReviewPrompted = useStore((s) => s.markReviewPrompted);

  const habit = habitById(profile.habit);
  const name = profile.habit === 'custom' && profile.customName ? profile.customName : habit.label;
  const stats = streakStats({ profile, startAt, bestStreakMs }, now);
  const t = splitDuration(stats.elapsed);
  const ms = milestoneProgress(stats.elapsed);
  const resisted = urges.filter((u) => u.resisted).length;
  const goalMs = profile.goalDays * DAY;

  // Rotates hourly.
  const reason = profile.reasons.length ? profile.reasons[Math.floor(now / 3_600_000) % profile.reasons.length] : null;
  const reachedReviewMoment = stats.elapsed >= 3 * DAY;

  // Ask for a rating at a moment of success (3+ day streak), once. Apple also rate-limits this.
  useEffect(() => {
    if (Platform.OS !== 'ios' || reviewPromptedAt || !reachedReviewMoment) return;
    markReviewPrompted();
    StoreReview.isAvailableAsync().then((ok) => {
      if (ok) StoreReview.requestReview();
    });
  }, [reviewPromptedAt, reachedReviewMoment, markReviewPrompted]);

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.bg }}
      contentContainerStyle={{ paddingTop: insets.top + 12, paddingHorizontal: 20, paddingBottom: insets.bottom + 100 }}
    >
      <Txt variant="small" style={{ letterSpacing: 1, fontWeight: '700' }}>
        {habit.emoji} FREE FROM {name.toUpperCase()}
      </Txt>

      <View style={{ alignItems: 'center', marginTop: 20 }}>
        <ProgressRing size={260} stroke={14} progress={ms.progress}>
          <Txt style={{ fontSize: 72, lineHeight: 80, fontWeight: '800', letterSpacing: -2, fontVariant: ['tabular-nums'] }}>{t.days}</Txt>
          <Txt variant="muted">
            {t.days === 1 ? 'day' : 'days'}
          </Txt>
          <Txt style={{ marginTop: 8, fontSize: 20, fontWeight: '600', fontVariant: ['tabular-nums'] }}>
            {pad(t.hours)}:{pad(t.minutes)}:{pad(t.seconds)}
          </Txt>
        </ProgressRing>
        <Txt variant="small" style={{ marginTop: 12 }}>
          Next: {ms.next.label} · {shortDuration(ms.next.ms - stats.elapsed)} to go
        </Txt>
      </View>

      <View style={{ flexDirection: 'row', gap: 10, marginTop: 24 }}>
        <Stat value={money(stats.saved)} label="saved" />
        <Stat value={hoursLabel(stats.minutesReclaimed)} label="reclaimed" />
        <Stat value={String(resisted)} label="urges beaten" />
      </View>

      <Button title="🆘  I'm having an urge" kind="danger" onPress={() => router.push('/sos')} style={{ marginTop: 16, height: 62 }} />

      {reason && (
        <Card style={{ marginTop: 16 }}>
          <Txt variant="small">REMEMBER WHY</Txt>
          <Txt variant="h2" style={{ marginTop: 6 }}>
            {reason}
          </Txt>
        </Card>
      )}

      <Card style={{ marginTop: 16 }}>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
          <Txt variant="small">GOAL · {profile.goalDays} DAYS</Txt>
          <Txt variant="small">{Math.min(100, Math.floor((stats.elapsed / goalMs) * 100))}%</Txt>
        </View>
        <View style={{ height: 8, borderRadius: 4, backgroundColor: colors.border, marginTop: 10, overflow: 'hidden' }}>
          <View style={{ height: 8, width: `${Math.min(100, (stats.elapsed / goalMs) * 100)}%`, backgroundColor: colors.accent }} />
        </View>
        <Txt variant="small" style={{ marginTop: 10 }}>
          Best streak: {shortDuration(stats.best)}
        </Txt>
      </Card>

      <Txt variant="h2" style={{ marginTop: 24, marginBottom: 10 }}>
        Milestones
      </Txt>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10 }}>
        {MILESTONES.map((m, i) => {
          const done = i < ms.achieved;
          return (
            <View
              key={m.label}
              style={{
                width: 92,
                paddingVertical: 14,
                alignItems: 'center',
                borderRadius: 16,
                backgroundColor: done ? '#12261D' : colors.card,
                borderWidth: 1,
                borderColor: done ? colors.accent : colors.border,
              }}
            >
              <Txt style={{ fontSize: 24, opacity: done ? 1 : 0.35 }}>{done ? '🏅' : '🔒'}</Txt>
              <Txt variant="small" style={{ marginTop: 6, color: done ? colors.text : colors.muted }}>
                {m.label}
              </Txt>
            </View>
          );
        })}
      </ScrollView>

      <Pressable onPress={() => router.push('/relapse')} hitSlop={10} style={{ alignSelf: 'center', marginTop: 28 }}>
        <Txt variant="small" style={{ textDecorationLine: 'underline' }}>
          I slipped up
        </Txt>
      </Pressable>
    </ScrollView>
  );
}
