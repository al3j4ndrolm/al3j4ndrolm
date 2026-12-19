import { ScrollView, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Bar, Card, Stat, Txt } from '../../components/ui';
import { shortDate, shortDuration } from '../../lib/format';
import { streakStats, useStore } from '../../lib/store';
import { colors } from '../../lib/theme';
import { useNow } from '../../lib/useNow';

const BUCKETS = [
  { label: 'Morning (5–12)', test: (h: number) => h >= 5 && h < 12 },
  { label: 'Afternoon (12–17)', test: (h: number) => h >= 12 && h < 17 },
  { label: 'Evening (17–22)', test: (h: number) => h >= 17 && h < 22 },
  { label: 'Night (22–5)', test: (h: number) => h >= 22 || h < 5 },
];

export default function Insights() {
  const insets = useSafeAreaInsets();
  const now = useNow(60_000);
  const profile = useStore((s) => s.profile);
  const startAt = useStore((s) => s.startAt);
  const bestStreakMs = useStore((s) => s.bestStreakMs);
  const urges = useStore((s) => s.urges);
  const relapses = useStore((s) => s.relapses);
  const stats = streakStats({ profile, startAt, bestStreakMs }, now);

  const resisted = urges.filter((u) => u.resisted).length;
  const winRate = urges.length ? Math.round((resisted / urges.length) * 100) : 0;

  const triggerCounts = new Map<string, number>();
  for (const e of [...urges, ...relapses]) if (e.trigger) triggerCounts.set(e.trigger, (triggerCounts.get(e.trigger) ?? 0) + 1);
  const triggers = [...triggerCounts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5);
  const maxTrigger = triggers[0]?.[1] ?? 0;

  const buckets = BUCKETS.map((b) => ({ label: b.label, value: urges.filter((u) => b.test(new Date(u.at).getHours())).length }));
  const maxBucket = Math.max(0, ...buckets.map((b) => b.value));
  const riskiest = maxBucket > 0 ? buckets.find((b) => b.value === maxBucket) : null;

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: colors.bg }}
      contentContainerStyle={{ paddingTop: insets.top + 12, paddingHorizontal: 20, paddingBottom: insets.bottom + 100 }}
    >
      <Txt variant="title">Insights</Txt>

      <View style={{ flexDirection: 'row', gap: 10, marginTop: 18 }}>
        <Stat value={shortDuration(stats.best)} label="best streak" />
        <Stat value={`${winRate}%`} label="urges beaten" />
        <Stat value={String(relapses.length)} label="restarts" />
      </View>

      {riskiest && (
        <Card style={{ marginTop: 16, borderColor: colors.warn }}>
          <Txt variant="small" style={{ color: colors.warn }}>
            HIGH-RISK TIME
          </Txt>
          <Txt variant="h2" style={{ marginTop: 6 }}>
            {riskiest.label.split(' ')[0]}
          </Txt>
          <Txt variant="muted" style={{ marginTop: 4 }}>
            Most of your urges hit then. Plan something for that window.
          </Txt>
        </Card>
      )}

      <Card style={{ marginTop: 16 }}>
        <Txt variant="h2" style={{ marginBottom: 14 }}>
          Top triggers
        </Txt>
        {triggers.length ? (
          triggers.map(([label, value]) => <Bar key={label} label={label} value={value} max={maxTrigger} />)
        ) : (
          <Txt variant="muted">Log urges with the SOS button and your triggers will show up here.</Txt>
        )}
      </Card>

      <Card style={{ marginTop: 16 }}>
        <Txt variant="h2" style={{ marginBottom: 14 }}>
          Urges by time of day
        </Txt>
        {buckets.map((b) => (
          <Bar key={b.label} label={b.label} value={b.value} max={maxBucket} />
        ))}
      </Card>

      <Card style={{ marginTop: 16 }}>
        <Txt variant="h2" style={{ marginBottom: 10 }}>
          History
        </Txt>
        {relapses.length === 0 ? (
          <Txt variant="muted">No restarts yet. Keep it that way.</Txt>
        ) : (
          relapses.slice(0, 20).map((r) => (
            <View key={r.id} style={{ paddingVertical: 10, borderTopWidth: 1, borderTopColor: colors.border }}>
              <Txt style={{ fontWeight: '600' }}>
                {shortDuration(r.streakMs)} streak{r.trigger ? ` · ${r.trigger}` : ''}
              </Txt>
              <Txt variant="small">{shortDate(r.at)}</Txt>
              {!!r.note && (
                <Txt variant="muted" style={{ marginTop: 4, fontSize: 14 }}>
                  “{r.note}”
                </Txt>
              )}
            </View>
          ))
        )}
      </Card>
    </ScrollView>
  );
}
