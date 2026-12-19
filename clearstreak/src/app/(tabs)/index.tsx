import { router } from 'expo-router';
import * as StoreReview from 'expo-store-review';
import * as Haptics from 'expo-haptics';
import { useEffect, useState } from 'react';
import { Platform, Pressable, ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Bloom, FadeIn, Rolling } from '../../components/motion';
import { Button, Metrics, ProgressLine, Txt, useSinglePress } from '../../components/ui';
import { hoursLabel, money, pad, shortDuration, splitDuration } from '../../lib/format';
import { DAY, habitById, MILESTONES, milestoneProgress, REASONS } from '../../lib/habits';
import { play } from '../../lib/sound';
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
  const single = useSinglePress();

  const name = profile.habit === 'custom' && profile.customName ? profile.customName : habitById(profile.habit).label;
  const stats = streakStats({ profile, startAt, bestStreakMs }, now);
  const time = splitDuration(stats.elapsed);
  const ms = milestoneProgress(stats.elapsed);
  const resisted = urges.filter((u) => u.resisted).length;
  // One reason at a time, rotating hourly.
  const reason = profile.reasons.length ? profile.reasons[Math.floor(now / 3_600_000) % profile.reasons.length] : null;
  const reachedReviewMoment = stats.elapsed >= 3 * DAY;
  const hour = new Date(now).getHours();
  const greeting = hour < 5 ? 'Still up' : hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';

  // Milestone moment: when a new milestone is crossed while the app is open (or on the next open),
  // play one quiet bloom + chime + success haptic, and say which milestone it was. Once per milestone.
  const celebrated = useStore((s) => s.celebratedMilestones);
  const setCelebrated = useStore((s) => s.setCelebratedMilestones);
  const [bloom, setBloom] = useState<{ at: number; label: string } | null>(null);
  useEffect(() => {
    // First run (or a restored older streak): adopt the current count silently.
    if (celebrated === null || ms.achieved < celebrated) {
      // Not `return setCelebrated(...)`: persist's setter returns a Promise, which React would call as a cleanup.
      setCelebrated(ms.achieved);
      return;
    }
    if (ms.achieved === celebrated) return;
    setCelebrated(ms.achieved);
    const label = MILESTONES[Math.min(ms.achieved, MILESTONES.length) - 1].label;
    if (Platform.OS !== 'web') Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
    play('milestone');
    // Not cancelled on re-run: storing the new count re-runs this effect immediately.
    requestAnimationFrame(() => setBloom({ at: Date.now(), label }));
    setTimeout(() => setBloom((b) => (b ? { ...b, label: '' } : b)), 4500);
  }, [ms.achieved, celebrated, setCelebrated]);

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
      <Txt variant="callout" tone="secondary">
        {greeting}.
      </Txt>
      <Txt variant="overline" tone="secondary" style={{ marginTop: 2 }}>
        Free from {name}
      </Txt>

      {/* Equal flexible space above and below keeps the hero group optically centered on any height. */}
      <View style={{ flex: 1, minHeight: 24 }} />

      <View>
        <View style={{ justifyContent: 'center' }}>
          <Bloom play={bloom?.at ?? null} color={t.accent} size={200} />
          <Rolling value={time.days} height={144}>
            <View style={{ flexDirection: 'row', alignItems: 'baseline', gap: 12 }}>
              <Txt variant="hero" style={{ fontVariant: ['tabular-nums'] }}>
                {time.days}
              </Txt>
              <Txt variant="title" tone="secondary" style={{ fontFamily: fonts.serifItalic }}>
                {time.days === 1 ? 'day' : 'days'}
              </Txt>
            </View>
          </Rolling>
        </View>
        <Txt tone="secondary" style={{ fontVariant: ['tabular-nums'] }}>
          {pad(time.hours)}h {pad(time.minutes)}m {pad(time.seconds)}s
        </Txt>

        <View style={{ marginTop: 28 }}>
          <ProgressLine value={ms.progress} />
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 10 }}>
            {bloom?.label ? (
              <FadeIn rise={4}>
                <Txt variant="footnote" tone="accent" style={{ fontWeight: '600' }}>
                  {bloom.label} reached
                </Txt>
              </FadeIn>
            ) : (
              <Txt variant="footnote" tone="secondary">
                Next: {ms.next.label}
              </Txt>
            )}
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
          <Txt variant="title" tone="secondary" style={{ fontFamily: fonts.serifItalic, fontSize: 24, lineHeight: 30, marginTop: 24 }}>
            {REASONS.includes(reason) ? `For ${reason.charAt(0).toLowerCase()}${reason.slice(1)}.` : `“${reason}”`}
          </Txt>
        )}
      </View>

      <View style={{ flex: 1, minHeight: 32 }} />

      <View>
        <Button title="I feel an urge" onPress={() => router.push('/sos')} />
        <Pressable
          onPress={single(() => router.push('/relapse'))}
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
