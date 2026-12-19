import { router } from 'expo-router';
import * as StoreReview from 'expo-store-review';
import { useEffect } from 'react';
import { Platform, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Metrics, ProgressLine, Txt } from '../../components/ui';
import { hoursLabel, money, pad, shortDuration, splitDuration } from '../../lib/format';
import { DAY, habitById, milestoneProgress } from '../../lib/habits';
import { streakStats, useStore } from '../../lib/store';
import { fonts, MARGIN, useTheme } from '../../lib/theme';
import { useNow } from '../../lib/useNow';

export default function Today() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const now = useNow();
  const profile = useStore((s) => s.profile);
  const startAt = useStore((s) => s.startAt);
  const bestStreakMs = useStore((s) => s.bestStreakMs);
  const urges = useStore((s) => s.urges);
  const reviewPromptedAt = useStore((s) => s.reviewPromptedAt);
  const markReviewPrompted = useStore((s) => s.markReviewPrompted);

  const name = profile.habit === 'custom' && profile.customName ? profile.customName : habitById(profile.habit).label;
  const stats = streakStats({ profile, startAt, bestStreakMs }, now);
  const time = splitDuration(stats.elapsed);
  const ms = milestoneProgress(stats.elapsed);
  const resisted = urges.filter((u) => u.resisted).length;
  // One reason at a time, rotating hourly.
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
      style={{ flex: 1, backgroundColor: t.bg }}
      contentContainerStyle={{ flexGrow: 1, paddingTop: insets.top + 16, paddingHorizontal: MARGIN, paddingBottom: insets.bottom + 96 }}
      showsVerticalScrollIndicator={false}
    >
      <Txt variant="overline" tone="secondary">
        Free from {name}
      </Txt>

      {/* Equal flexible space above and below keeps the hero group optically centered on any height. */}
      <View style={{ flex: 1, minHeight: 24 }} />

      <View>
        <View style={{ flexDirection: 'row', alignItems: 'baseline', gap: 12 }}>
          <Txt variant="hero" style={{ fontVariant: ['tabular-nums'] }}>
            {time.days}
          </Txt>
          <Txt variant="title" tone="secondary" style={{ fontFamily: fonts.serifItalic }}>
            {time.days === 1 ? 'day' : 'days'}
          </Txt>
        </View>
        <Txt tone="secondary" style={{ fontVariant: ['tabular-nums'] }}>
          {pad(time.hours)}h {pad(time.minutes)}m {pad(time.seconds)}s
        </Txt>

        <View style={{ marginTop: 28 }}>
          <ProgressLine value={ms.progress} />
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 10 }}>
            <Txt variant="footnote" tone="secondary">
              Next: {ms.next.label}
            </Txt>
            <Txt variant="footnote" tone="secondary">
              {shortDuration(ms.next.ms - stats.elapsed)} to go
            </Txt>
          </View>
        </View>

        <View style={{ marginTop: 40 }}>
          <Metrics
            items={[
              { value: money(stats.saved), label: 'saved' },
              { value: hoursLabel(stats.minutesReclaimed), label: 'reclaimed' },
              { value: String(resisted), label: 'urges beaten' },
            ]}
          />
        </View>

        {reason && (
          <Txt variant="title" tone="secondary" style={{ fontFamily: fonts.serifItalic, fontSize: 24, lineHeight: 30, marginTop: 24, textAlign: 'center' }}>
            For {reason.charAt(0).toLowerCase() + reason.slice(1)}.
          </Txt>
        )}
      </View>

      <View style={{ flex: 1, minHeight: 32 }} />

      <View>
        <Button title="I feel an urge" onPress={() => router.push('/sos')} />
        <Pressable
          onPress={() => router.push('/relapse')}
          hitSlop={8}
          accessibilityRole="button"
          style={{ alignSelf: 'center', minHeight: 44, justifyContent: 'center', marginTop: 4 }}
        >
          <Txt variant="callout" tone="secondary">
            I slipped
          </Txt>
        </Pressable>
      </View>
    </ScrollView>
  );
}
