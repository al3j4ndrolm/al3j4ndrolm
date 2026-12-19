import { ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Group, Icon, Metrics, Row, Txt } from '../../components/ui';
import { shortDate, shortDuration } from '../../lib/format';
import { MILESTONES } from '../../lib/habits';
import { streakStats, useStore } from '../../lib/store';
import { MARGIN, useTheme } from '../../lib/theme';
import { useNow } from '../../lib/useNow';

const PARTS_OF_DAY = [
  { label: 'Morning', test: (h: number) => h >= 5 && h < 12 },
  { label: 'Afternoon', test: (h: number) => h >= 12 && h < 17 },
  { label: 'Evening', test: (h: number) => h >= 17 && h < 22 },
  { label: 'Night', test: (h: number) => h >= 22 || h < 5 },
];

export default function Progress() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const now = useNow(60_000);
  const profile = useStore((s) => s.profile);
  const startAt = useStore((s) => s.startAt);
  const bestStreakMs = useStore((s) => s.bestStreakMs);
  const urges = useStore((s) => s.urges);
  const relapses = useStore((s) => s.relapses);
  const stats = streakStats({ profile, startAt, bestStreakMs }, now);

  const resisted = urges.filter((u) => u.resisted).length;
  const winRate = urges.length ? `${Math.round((resisted / urges.length) * 100)}%` : '—';

  const counts = new Map<string, number>();
  for (const e of [...urges, ...relapses]) if (e.trigger) counts.set(e.trigger, (counts.get(e.trigger) ?? 0) + 1);
  const triggers = [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4);

  const parts = PARTS_OF_DAY.map((p) => ({ label: p.label, n: urges.filter((u) => p.test(new Date(u.at).getHours())).length }));
  const hardest = parts.reduce((a, b) => (b.n > a.n ? b : a), { label: '', n: 0 });

  const achieved = MILESTONES.filter((m) => m.ms <= stats.elapsed);
  const upcoming = MILESTONES.filter((m) => m.ms > stats.elapsed).slice(0, 2);

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: t.bg }}
      contentContainerStyle={{ paddingTop: insets.top + 16, paddingHorizontal: MARGIN, paddingBottom: insets.bottom + 96 }}
      showsVerticalScrollIndicator={false}
    >
      <Txt variant="display">Progress</Txt>
      <View style={{ marginTop: 24 }}>
        <Metrics
          items={[
            { value: shortDuration(stats.best), label: 'best streak' },
            { value: winRate, label: 'urges beaten' },
            { value: String(relapses.length), label: 'restarts' },
          ]}
        />
      </View>

      <Group title="Milestones">
        {[...achieved, ...upcoming].map((m, i) => {
          const done = m.ms <= stats.elapsed;
          return (
            <Row
              key={m.label}
              first={i === 0}
              label={m.label}
              detail={done ? undefined : `in ${shortDuration(m.ms - stats.elapsed)}`}
              trailing={done ? <Icon name="checkmark" color={t.accent} weight="semibold" /> : undefined}
            />
          );
        })}
      </Group>

      <Group title="Patterns" footer={triggers.length ? undefined : 'Use “I feel an urge” when a craving hits. Your patterns will appear here.'}>
        <Row first label="Hardest time of day" detail={hardest.n ? hardest.label : '—'} />
        {triggers.map(([label, n]) => (
          <Row key={label} label={label} detail={`${n}×`} />
        ))}
      </Group>

      {relapses.length > 0 && (
        <Group title="Past streaks">
          {relapses.slice(0, 12).map((r, i) => (
            <Row key={r.id} first={i === 0} label={shortDuration(r.streakMs)} detail={shortDate(r.at)} />
          ))}
        </Group>
      )}
    </ScrollView>
  );
}
