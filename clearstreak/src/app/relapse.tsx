import { router } from 'expo-router';
import { useState } from 'react';
import { ScrollView, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Chip, Txt } from '../components/ui';
import { shortDuration } from '../lib/format';
import { habitById } from '../lib/habits';
import { useStore } from '../lib/store';
import { colors, radius } from '../lib/theme';

export default function RelapseSheet() {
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
      style={{ flex: 1, backgroundColor: colors.bg }}
      contentContainerStyle={{ padding: 22, paddingBottom: insets.bottom + 22 }}
      keyboardShouldPersistTaps="handled"
    >
      <Txt variant="title">A slip isn’t the end</Txt>
      <Txt variant="muted" style={{ marginTop: 8 }}>
        Your {shortDuration(streak)} still counts. It’s saved in your history, and what you learn now makes the next streak longer.
      </Txt>
      <Txt variant="h2" style={{ marginTop: 24 }}>
        What happened?
      </Txt>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 12 }}>
        {habitById(profile.habit).triggers.map((t) => (
          <Chip key={t} label={t} selected={trigger === t} onPress={() => setTrigger(trigger === t ? null : t)} />
        ))}
      </View>
      <TextInput
        value={note}
        onChangeText={setNote}
        placeholder="Optional note to your future self"
        placeholderTextColor={colors.muted}
        multiline
        maxLength={280}
        style={{
          marginTop: 16,
          minHeight: 90,
          borderRadius: radius.md,
          backgroundColor: colors.card,
          borderWidth: 1,
          borderColor: colors.border,
          color: colors.text,
          padding: 14,
          fontSize: 16,
          textAlignVertical: 'top',
        }}
      />
      <Button
        title="Restart my streak"
        onPress={() => {
          logRelapse({ trigger, note: note.trim() });
          router.back();
        }}
        style={{ marginTop: 20 }}
      />
      <Button title="Cancel" kind="ghost" onPress={() => router.back()} />
    </ScrollView>
  );
}
