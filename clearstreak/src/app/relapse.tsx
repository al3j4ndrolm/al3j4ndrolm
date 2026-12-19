import { router } from 'expo-router';
import { useState } from 'react';
import { ScrollView, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Hairline, Row, Txt } from '../components/ui';
import { shortDuration } from '../lib/format';
import { habitById } from '../lib/habits';
import { useStore } from '../lib/store';
import { MARGIN, radius, useTheme } from '../lib/theme';

export default function RelapseSheet() {
  const t = useTheme();
  const insets = useSafeAreaInsets();
  const profile = useStore((s) => s.profile);
  const startAt = useStore((s) => s.startAt);
  const logRelapse = useStore((s) => s.logRelapse);
  const [trigger, setTrigger] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [openedAt] = useState(() => Date.now());
  const streak = openedAt - startAt;

  return (
    <ScrollView
      style={{ flex: 1, backgroundColor: t.bg }}
      contentContainerStyle={{ paddingHorizontal: MARGIN, paddingTop: 36, paddingBottom: insets.bottom + 24 }}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
    >
      <Txt variant="display">A slip isn’t the end.</Txt>
      <Txt tone="secondary" style={{ marginTop: 10 }}>
        Your {shortDuration(streak)} still counts. It stays in your history, and what you notice now makes the next streak longer.
      </Txt>

      <Txt variant="overline" tone="secondary" style={{ marginTop: 32, marginBottom: 4 }}>
        What happened
      </Txt>
      {habitById(profile.habit).triggers.map((tr, i) => (
        <Row key={tr} first={i === 0} label={tr} selected={trigger === tr} onPress={() => setTrigger(trigger === tr ? null : tr)} />
      ))}
      <Hairline />

      <TextInput
        value={note}
        onChangeText={setNote}
        placeholder="A note to your future self (optional)"
        placeholderTextColor={t.tertiary}
        multiline
        maxLength={280}
        style={{
          marginTop: 20,
          minHeight: 96,
          borderRadius: radius.sm,
          borderCurve: 'continuous',
          backgroundColor: t.surface,
          color: t.ink,
          padding: 16,
          fontSize: 17,
          lineHeight: 22,
          textAlignVertical: 'top',
        }}
      />

      <View style={{ marginTop: 28 }}>
        <Button
          title="Begin again"
          onPress={() => {
            logRelapse({ trigger, note: note.trim() });
            router.back();
          }}
        />
        <Button title="Cancel" kind="plain" onPress={() => router.back()} style={{ marginTop: 6 }} />
      </View>
    </ScrollView>
  );
}
